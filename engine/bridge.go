package main

import (
	"bufio"
	"encoding/json"
	"flag"
	"fmt"
	"image"
	"image/color"
	"image/jpeg"
	"io"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"

	"golang.org/x/image/draw"
)

var emitMu sync.Mutex
var stdinScan = func() *bufio.Scanner {
	s := bufio.NewScanner(os.Stdin)
	s.Buffer(make([]byte, 1024), 1024*1024)
	return s
}()
var stdinScanMu sync.Mutex

type secretPayload struct {
	ArchivePass string `json:"archivePass"`
	PDFPass     string `json:"pdfPass"`
	OwnerPass   string `json:"ownerPass"`
}

func readSecretPayload() (secretPayload, error) {
	var payload secretPayload
	stdinScanMu.Lock()
	ok := stdinScan.Scan()
	line := append([]byte(nil), stdinScan.Bytes()...)
	scanErr := stdinScan.Err()
	stdinScanMu.Unlock()
	if !ok {
		if scanErr != nil {
			return payload, scanErr
		}
		return payload, fmt.Errorf("secret input ended before credentials were received")
	}
	if err := json.Unmarshal(line, &payload); err != nil {
		return payload, fmt.Errorf("invalid secret input: %w", err)
	}
	return payload, nil
}

func emit(v any) {
	b, err := json.Marshal(v)
	if err != nil {
		return
	}
	emitMu.Lock()
	defer emitMu.Unlock()
	_, _ = os.Stdout.Write(append(b, '\n'))
}

func emitError(err error) {
	if m, ok := asMsg(err); ok {
		emit(map[string]any{"type": "error", "key": m.Key, "args": m.Args})
		return
	}
	emit(map[string]any{"type": "error", "message": err.Error()})
}

func humanSize(n int64) string {
	f := float64(n)
	switch {
	case f >= 1024*1024*1024:
		return fmt.Sprintf("%.2f GB", f/1024/1024/1024)
	case f >= 1024*1024:
		return fmt.Sprintf("%.1f MB", f/1024/1024)
	case f >= 1024:
		return fmt.Sprintf("%.0f KB", f/1024)
	default:
		return fmt.Sprintf("%d B", n)
	}
}

func sourceKind(src string) string {
	if st, err := os.Stat(src); err == nil {
		if st.IsDir() {
			return "kind.folder"
		}
		if st.Mode().IsRegular() && isImageName(st.Name()) {
			return "kind.image"
		}
	}
	switch strings.ToLower(filepath.Ext(src)) {
	case ".zip":
		return "kind.zip"
	case ".7z":
		return "kind.7z"
	case ".rar":
		return "kind.rar"
	default:
		return "kind.unknown"
	}
}

type listItem struct {
	Index    int    `json:"index"`
	Name     string `json:"name"`
	Path     string `json:"path"`
	Size     int64  `json:"size"`
	SizeText string `json:"sizeText"`
}

func runList(args []string) int {
	fs := flag.NewFlagSet("list", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	src := fs.String("src", "", "")
	pass := fs.String("archive-pass", "", "")
	passStdin := fs.Bool("archive-pass-stdin", false, "")
	if err := fs.Parse(args); err != nil {
		emitError(err)
		return 2
	}
	if *passStdin {
		payload, err := readSecretPayload()
		if err != nil {
			emitError(err)
			return 2
		}
		*pass = payload.ArchivePass
	}
	entries, cleanup, err := collectSources(*src, *pass)
	if err != nil {
		emitError(err)
		return 1
	}
	defer cleanup()
	if len(entries) == 0 {
		emitError(E("err.noImages", "No supported images found"))
		return 1
	}
	if rc, e := entries[0].open(); e == nil {
		buf := make([]byte, 32)
		_, _ = rc.Read(buf)
		_ = rc.Close()
	} else {
		emitError(EW("err.listImages", "Could not read images from the archive: {0}", e, A(e)...))
		return 1
	}
	items := make([]listItem, 0, len(entries))
	for i, e := range entries {
		items = append(items, listItem{Index: i, Name: e.name, Path: e.path,
			Size: e.size, SizeText: humanSize(e.size)})
	}
	emit(map[string]any{"type": "list", "source": *src, "kind": sourceKind(*src),
		"count": len(items), "items": items})
	return 0
}

func runThumb(args []string) int {
	fs := flag.NewFlagSet("thumb", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	src := fs.String("src", "", "")
	pass := fs.String("archive-pass", "", "")
	passStdin := fs.Bool("archive-pass-stdin", false, "")
	index := fs.Int("index", 0, "")
	out := fs.String("out", "", "")
	maxEdge := fs.Int("max-edge", 1200, "")
	rotate := fs.Int("rotate", 0, "")
	mirror := fs.Int("mirror", 0, "")
	if err := fs.Parse(args); err != nil {
		emitError(err)
		return 2
	}
	if *passStdin {
		payload, err := readSecretPayload()
		if err != nil {
			emitError(err)
			return 2
		}
		*pass = payload.ArchivePass
	}
	entries, cleanup, err := collectSources(*src, *pass)
	if err != nil {
		emitError(err)
		return 1
	}
	defer cleanup()
	if *index < 0 || *index >= len(entries) {
		emitError(E("err.pageRange", "Image index out of range"))
		return 1
	}
	if *maxEdge <= 0 {
		*maxEdge = 1200
	}
	raw, err := readEntryBytes(entries[*index])
	if err != nil {
		emitError(err)
		return 1
	}
	img, repaired, err := decodeImage(raw)
	if err != nil {
		emitError(EW("err.preview", "Could not preview this image: {0}", err, A(err)...))
		return 1
	}
	img = applyOrientation(img, exifOrientation(raw))
	img = applyManualRotation(img, *rotate)
	img = applyManualMirror(img, *mirror)
	b := img.Bounds()
	ow, oh := b.Dx(), b.Dy()
	base := image.NewRGBA(image.Rect(0, 0, ow, oh))
	draw.Draw(base, base.Bounds(), &image.Uniform{C: color.White}, image.Point{}, draw.Src)
	draw.Draw(base, base.Bounds(), img, b.Min, draw.Over)
	img = base
	long := ow
	if oh > long {
		long = oh
	}
	w, h := ow, oh
	if long > *maxEdge {
		s := float64(*maxEdge) / float64(long)
		w, h = int(float64(ow)*s+0.5), int(float64(oh)*s+0.5)
		dst := image.NewRGBA(image.Rect(0, 0, w, h))
		draw.CatmullRom.Scale(dst, dst.Bounds(), img, img.Bounds(), draw.Src, nil)
		img = dst
	}
	if err := os.MkdirAll(filepath.Dir(*out), 0755); err != nil {
		emitError(err)
		return 1
	}
	f, err := os.Create(*out)
	if err != nil {
		emitError(err)
		return 1
	}
	err = jpeg.Encode(f, img, &jpeg.Options{Quality: 86})
	_ = f.Close()
	if err != nil {
		emitError(err)
		return 1
	}
	if repaired {
		emit(map[string]any{"type": "log", "key": "msg.thumbRepaired"})
	}
	emit(map[string]any{"type": "thumb", "file": *out, "width": ow,
		"height": oh, "rotation": exifOrientation(raw), "bytes": len(raw)})
	return 0
}

func runBuild(args []string) int {
	fs := flag.NewFlagSet("build", flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	src := fs.String("src", "", "")
	ap := fs.String("archive-pass", "", "")
	pp := fs.String("pdf-pass", "", "")
	op := fs.String("owner-pass", "", "")
	secretsStdin := fs.Bool("secrets-stdin", false, "")
	out := fs.String("out", "", "")
	edge := fs.Int("max-edge", 1600, "")
	mb := fs.Int("target-mb", 20, "")
	q := fs.Int("quality", 82, "")
	cmode := fs.String("compression-mode", "target-mb", "target-mb | preset | lossless")
	preset := fs.String("preset", "balanced", "screen | balanced | print | small")
	page := fs.String("page", "image", "image | fit | paper")
	paper := fs.String("paper", "A4", "")
	dpiSource := fs.String("dpi-source", "auto", "auto | fixed")
	defaultDpi := fs.Float64("default-dpi", 96, "")
	fixedDpi := fs.Float64("fixed-dpi", 150, "")
	maxLongEdgeMm := fs.Float64("max-long-edge-mm", 0, "")
	marginMm := fs.Float64("margin-mm", 0, "")
	method := fs.String("security-method", "aes256", "")
	allowPrint := fs.Bool("allow-print", true, "")
	allowCopy := fs.Bool("allow-copy", true, "")
	allowModify := fs.Bool("allow-modify", true, "")
	allowAnnotate := fs.Bool("allow-annotate", true, "")
	bookmarks := fs.Bool("bookmarks", true, "")
	title := fs.String("title", "图片合集", "")
	workers := fs.Int("workers", 0, "")
	elog := fs.String("error-log", "", "")
	lang := fs.String("lang", "zh", "")
	order := fs.String("order", "", "")
	rotations := fs.String("rotations", "", "")
	mirrors := fs.String("mirrors", "", "")
	if err := fs.Parse(args); err != nil {
		emitError(err)
		return 2
	}
	if *secretsStdin {
		payload, err := readSecretPayload()
		if err != nil {
			emitError(err)
			return 2
		}
		*ap, *pp, *op = payload.ArchivePass, payload.PDFPass, payload.OwnerPass
	}
	o := Options{
		Source: *src, ArchivePass: *ap, PDFPass: *pp, OwnerPass: *op, OutPath: *out,
		MaxEdge: *edge, TargetMB: *mb, Quality: *q,
		CompressionMode: *cmode, Preset: *preset, PageMode: *page, Paper: *paper,
		DpiSource: *dpiSource, DefaultDpi: *defaultDpi, FixedDpi: *fixedDpi,
		MaxLongEdgeMm: *maxLongEdgeMm, MarginMm: *marginMm,
		SecurityMethod: *method, AllowPrint: *allowPrint, AllowCopy: *allowCopy,
		AllowModify: *allowModify, AllowAnnotate: *allowAnnotate,
		Bookmarks: *bookmarks, Title: *title, Workers: *workers,
		ErrorLogPath: *elog, Lang: *lang,
	}
	if *order != "" {
		for _, part := range strings.Split(*order, ",") {
			part = strings.TrimSpace(part)
			if part == "" {
				continue
			}
			if v, e := strconv.Atoi(part); e == nil && v >= 0 {
				o.Order = append(o.Order, v)
			}
		}
	}
	if *rotations != "" {
		for _, part := range strings.Split(*rotations, ",") {
			v, e := strconv.Atoi(strings.TrimSpace(part))
			if e != nil {
				v = 0
			}
			v %= 360
			if v < 0 {
				v += 360
			}
			o.Rotations = append(o.Rotations, v)
		}
	}
	if *mirrors != "" {
		for _, part := range strings.Split(*mirrors, ",") {
			v, e := strconv.Atoi(strings.TrimSpace(part))
			if e != nil {
				v = 0
			}
			o.Mirrors = append(o.Mirrors, v&3)
		}
	}
	startCancelWatcher()
	j := newJob()
	j.setEmitter(emit)
	path, size, pages, rounds, err := runJob(o, j)
	warnings, repaired := j.getWarnings(), j.getRepaired()

	reportPath := ""
	if *elog != "" {
		if (err != nil && !isCancellationError(err)) || len(warnings) > 0 {
			if actual, e := writeErrorReportSafe(*elog, o, warnings, repaired, err); e == nil {
				reportPath = actual
			} else {
				emit(map[string]any{"type": "log", "key": "msg.reportWriteFailed", "args": A(e)})
			}
		} else {
			if filepath.Clean(*elog) != filepath.Clean(o.OutPath) {
				removeStaleReport(*elog)
			}
		}
	}
	if reportPath != "" {
		emit(map[string]any{"type": "report", "path": reportPath})
	}
	if err != nil {
		emitError(err)
		return 1
	}
	emit(map[string]any{
		"type": "result", "path": path, "size": size, "sizeText": humanSize(size),
		"pages": pages, "rounds": rounds, "elapsed": j.status().Elapsed,
		"warnings": warnings, "repaired": repaired, "errorLog": reportPath,
		"product": ProductName, "appVersion": AppVersion,
	})
	return 0
}
