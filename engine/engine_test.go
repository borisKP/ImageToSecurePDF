package main

import (
	"bytes"
	"encoding/binary"
	"fmt"
	"image"
	"image/color"
	"image/jpeg"
	"io"
	"math"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func testJPEG(t *testing.T, w, h int) []byte {
	t.Helper()
	img := image.NewRGBA(image.Rect(0, 0, w, h))
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			img.Set(x, y, color.RGBA{
				R: uint8(x * 255 / w), G: uint8(y * 255 / h),
				B: uint8((x + y) * 255 / (w + h)), A: 255,
			})
		}
	}
	var b bytes.Buffer
	if err := jpeg.Encode(&b, img, &jpeg.Options{Quality: 80}); err != nil {
		t.Fatal(err)
	}
	return b.Bytes()
}

func TestNaturalLessOrder(t *testing.T) {
	got := []string{"photo10.jpg", "photo2.jpg", "photo1.jpg", "Photo3.JPG"}
	for i := 1; i < len(got); i++ {
		for j := i; j > 0 && naturalLess(got[j], got[j-1]); j-- {
			got[j], got[j-1] = got[j-1], got[j]
		}
	}
	want := []string{"photo1.jpg", "photo2.jpg", "Photo3.JPG", "photo10.jpg"}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("natural order: got %v, want %v", got, want)
		}
	}
}

func TestNaturalLessUnicodeAndLargeNumbers(t *testing.T) {
	got := []string{"图10.jpg", "图2.jpg", "图1.jpg", "图0000000000000000000000000000000000000001.jpg"}
	for i := 1; i < len(got); i++ {
		for j := i; j > 0 && naturalLess(got[j], got[j-1]); j-- {
			got[j], got[j-1] = got[j-1], got[j]
		}
	}
	if got[0] != "图1.jpg" || got[1] != "图0000000000000000000000000000000000000001.jpg" || got[2] != "图2.jpg" || got[3] != "图10.jpg" {
		t.Fatalf("unicode natural order: got %v", got)
	}
}

func TestApplyOrientationSevenNonSquare(t *testing.T) {
	src := image.NewRGBA(image.Rect(0, 0, 2, 3))
	for y := 0; y < 3; y++ {
		for x := 0; x < 2; x++ {
			src.SetRGBA(x, y, color.RGBA{R: uint8(x + 1), G: uint8(y + 1), A: 255})
		}
	}
	got := applyOrientation(src, 7)
	if got.Bounds().Dx() != 3 || got.Bounds().Dy() != 2 {
		t.Fatalf("orientation 7 bounds = %v", got.Bounds())
	}
	if c := got.At(0, 0); c != (color.RGBA{R: 2, G: 3, A: 255}) {
		t.Fatalf("orientation 7 top-left = %#v", c)
	}
}

func TestPDFStringUsesUTF16ForUnicode(t *testing.T) {
	s := pdfString("测试合集")
	if !strings.HasPrefix(s, "<feff") {
		t.Fatalf("unicode PDF string = %q", s)
	}
	if strings.Contains(s, "测试合集") {
		t.Fatal("unicode PDF string was emitted as raw UTF-8")
	}
}

func TestEncryptStringsEncryptsDictionaryValues(t *testing.T) {
	e := &pdfEncryption{key: bytes.Repeat([]byte{0x42}, 32)}
	plainHex := pdfString("测试标题")
	input := "<< /Title " + plainHex + " /Name (a\\(b\\\\c) /Type /Catalog >>"
	got := e.encryptStrings(input)
	if !strings.Contains(got, "<<") || !strings.Contains(got, ">>") {
		t.Fatalf("dictionary delimiters changed: %q", got)
	}
	if strings.Contains(got, plainHex) || strings.Contains(got, "a\\(b") || strings.Contains(got, "测试标题") {
		t.Fatalf("dictionary string leaked in encrypted output: %q", got)
	}
}

func TestPDFInfoIsTrailerReference(t *testing.T) {
	pages := []processedPage{{name: "photo.jpg", w: 2, h: 2, origW: 2, origH: 2, dpiX: 96, dpiY: 96, jpeg: testJPEG(t, 2, 2)}}
	objs, infoNum := buildPDF(pages, Options{PageMode: "image", DefaultDpi: 96, Title: "测试标题"})
	data, err := renderPDF(objs, nil, 0, infoNum)
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Contains(data, []byte(fmt.Sprintf("/Info %d 0 R", infoNum))) {
		t.Fatal("trailer does not reference the Info object")
	}
	catalogEnd := bytes.Index(data, []byte("1 0 obj"))
	if catalogEnd < 0 {
		t.Fatal("catalog object missing")
	}
	catalogEnd += len("1 0 obj")
	end := bytes.Index(data[catalogEnd:], []byte("endobj"))
	if end < 0 || bytes.Contains(data[catalogEnd:catalogEnd+end], []byte("/Info")) {
		t.Fatal("Info reference still appears in the Catalog dictionary")
	}
}

func TestOwnerOnlyPasswordEnablesEncryption(t *testing.T) {
	enc, dict, err := newPDFEncryption("", "owner-secret", permissionValue(Options{}))
	if err != nil {
		t.Fatal(err)
	}
	if enc == nil || dict == nil {
		t.Fatal("owner-only encryption was not created")
	}
	if !permissionsAreRestricted(Options{AllowCopy: false}) {
		t.Fatal("restricted permissions were not detected")
	}
}

func TestGeneratedOwnerPasswordIsRandomAndNotDerived(t *testing.T) {
	a, err := generatedOwnerPassword()
	if err != nil {
		t.Fatal(err)
	}
	b, err := generatedOwnerPassword()
	if err != nil {
		t.Fatal(err)
	}
	if len(a) != 64 || len(b) != 64 || a == b || a == "OpenSesame-owner" {
		t.Fatalf("unexpected generated owner credentials: %q / %q", a, b)
	}
}

func TestAtomicReplaceRejectsDirectory(t *testing.T) {
	dir := t.TempDir()
	out := filepath.Join(dir, "existing")
	if err := os.Mkdir(out, 0755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(out, "keep.txt"), []byte("keep"), 0644); err != nil {
		t.Fatal(err)
	}
	tmp := filepath.Join(dir, "new.tmp")
	if err := os.WriteFile(tmp, []byte("new"), 0644); err != nil {
		t.Fatal(err)
	}
	if err := atomicReplaceFile(tmp, out); err == nil {
		t.Fatal("directory output was accepted")
	}
	if _, err := os.Stat(filepath.Join(out, "keep.txt")); err != nil {
		t.Fatalf("existing directory changed: %v", err)
	}
}

func TestReadEntryBytesRejectsDeclaredOversize(t *testing.T) {
	opened := false
	entry := srcEntry{
		name: "too-large.jpg",
		size: maxImageInputBytes + 1,
		open: func() (io.ReadCloser, error) {
			opened = true
			return io.NopCloser(strings.NewReader("unexpected")), nil
		},
	}
	if _, err := readEntryBytes(entry); err == nil {
		t.Fatal("oversize entry was accepted")
	}
	if opened {
		t.Fatal("oversize entry was opened before the size check")
	}
}

func TestPadJPEGTail(t *testing.T) {
	raw := testJPEG(t, 32, 32)
	patched := padJPEGTail(raw, 64)
	if patched == nil || len(patched) != len(raw)+64 {
		t.Fatal("padJPEGTail failed")
	}
	if !bytes.HasSuffix(patched, []byte{0xFF, 0xD9}) {
		t.Fatal("EOI marker lost")
	}
}

func brokenHeightJPEG(t *testing.T, w, h int) []byte {
	t.Helper()
	raw := testJPEG(t, w, h)
	for i := 0; i+9 < len(raw); i++ {
		if raw[i] != 0xFF || (raw[i+1] != 0xC0 && raw[i+1] != 0xC2) {
			continue
		}
		old := binary.BigEndian.Uint16(raw[i+5 : i+7])
		binary.BigEndian.PutUint16(raw[i+5:i+7], old+8)
		return raw
	}
	t.Fatal("SOF marker not found")
	return nil
}

func TestDecodeImageRepairsTruncatedJPEG(t *testing.T) {
	raw := brokenHeightJPEG(t, 64, 64)
	img, repaired, err := decodeImage(raw)
	if err != nil || !repaired || img.Bounds().Dy() != 72 {
		t.Fatalf("repair failed: repaired=%v err=%v", repaired, err)
	}
}

func TestProcessImageRespectsMaxEdge(t *testing.T) {
	p, err := processImage(testJPEG(t, 400, 200), 200, 200*1024, 82)
	if err != nil {
		t.Fatal(err)
	}
	if p.w != 200 || p.h != 100 {
		t.Fatalf("scaled to %dx%d, want 200x100", p.w, p.h)
	}
	if len(p.jpeg) == 0 || len(p.jpeg) > 200*1024 {
		t.Fatalf("unexpected jpeg size %d", len(p.jpeg))
	}
}

func TestManualRotationChangesPageDimensions(t *testing.T) {
	p, err := processImageExWithRotation(testJPEG(t, 320, 160), "rotated.jpg", 1600, 2*1024*1024, 82,
		false, "auto", 96, 150, 0, 90)
	if err != nil {
		t.Fatal(err)
	}
	if p.w != 160 || p.h != 320 || p.origW != 160 || p.origH != 320 {
		t.Fatalf("manual rotation dimensions = %dx%d (orig %dx%d)", p.w, p.h, p.origW, p.origH)
	}
}

func TestReadDPI(t *testing.T) {
	x, y := readDPI(testJPEG(t, 16, 16))
	if x != 96 || y != 96 {
		t.Fatalf("default DPI = %v/%v, want 96/96", x, y)
	}
}

func TestImagePageKeepsOriginalAspectRatio(t *testing.T) {
	p := processedPage{origW: 1200, origH: 800, w: 600, h: 400, dpiX: 300, dpiY: 72}
	w, h, _, _, _, _ := pageBox(p, Options{PageMode: "image", DefaultDpi: 96})
	if got, want := w/h, float64(p.origW)/float64(p.origH); math.Abs(got-want) > 1e-9 {
		t.Fatalf("image page ratio = %.8f, want %.8f", got, want)
	}
}

func TestCollectSingleImage(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "one.jpg")
	if err := os.WriteFile(path, testJPEG(t, 24, 12), 0644); err != nil {
		t.Fatal(err)
	}
	entries, cleanup, err := collectSources(path, "")
	if err != nil {
		t.Fatal(err)
	}
	defer cleanup()
	if len(entries) != 1 || entries[0].name != "one.jpg" {
		t.Fatalf("single image input returned %#v", entries)
	}
}

func TestWriteErrorReportNeverWritesPasswords(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "out_error_report.log")
	o := Options{Source: "/private/photos.rar", ArchivePass: "ARCHIVE-SECRET",
		PDFPass: "PDF-SECRET", OutPath: "/private/out.pdf", TargetMB: 20,
		MaxEdge: 1600, Quality: 82, PageMode: "fit", Workers: 4, Lang: "en"}
	if err := writeErrorReport(path, o, []Msg{M("engine.skipped", "Image skipped")}, 1, fmt.Errorf("fatal")); err != nil {
		t.Fatal(err)
	}
	data, _ := os.ReadFile(path)
	for _, secret := range []string{o.ArchivePass, o.PDFPass} {
		if strings.Contains(string(data), secret) {
			t.Fatalf("password leaked: %s", secret)
		}
	}
	removeStaleReport(path)
	if _, err := os.Stat(path); !os.IsNotExist(err) {
		t.Fatal("stale report not removed")
	}
}

func TestRemoveStaleReportKeepsUserFile(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "precious.log")
	if err := os.WriteFile(path, []byte("user data\n"), 0644); err != nil {
		t.Fatal(err)
	}
	removeStaleReport(path)
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	if string(data) != "user data\n" {
		t.Fatalf("user file changed: %q", string(data))
	}
}

func TestRemoveStaleReportRemovesOwnedReport(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "owned.log")
	o := Options{OutPath: filepath.Join(dir, "out.pdf"), Lang: "en"}
	if err := writeErrorReport(path, o, nil, 0, fmt.Errorf("failure")); err != nil {
		t.Fatal(err)
	}
	removeStaleReport(path)
	if _, err := os.Stat(path); !os.IsNotExist(err) {
		t.Fatalf("owned report still exists, err=%v", err)
	}
}

func TestWriteErrorReportPreservesUserFile(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "notes.log")
	if err := os.WriteFile(path, []byte("user notes\n"), 0644); err != nil {
		t.Fatal(err)
	}
	o := Options{OutPath: filepath.Join(dir, "out.pdf"), Lang: "zh"}
	if err := writeErrorReport(path, o, nil, 0, fmt.Errorf("failure")); err != nil {
		t.Fatal(err)
	}
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	if string(data) != "user notes\n" {
		t.Fatalf("user file changed: %q", string(data))
	}
	if _, err := os.Stat(path + ".1"); err != nil {
		t.Fatalf("unique report was not written: %v", err)
	}
}

func TestChineseDiagnosticMessagesDoNotLeakEnglishTemplates(t *testing.T) {
	checks := []struct {
		key  string
		args []string
		want string
	}{
		{"err.allFailed", nil, "所有图片均处理失败，未生成 PDF"},
		{"err.readImageBody", []string{"bad.jpg", "image: unknown format"}, "读取「bad.jpg」内容失败"},
		{"err.jpegBroken", []string{"image: unknown format"}, "JPEG 文件损坏或编码不受支持"},
	}
	for _, tc := range checks {
		got := reportMessage(M(tc.key, "English fallback", tc.args...), false)
		if got != tc.want {
			t.Fatalf("%s: got %q, want %q", tc.key, got, tc.want)
		}
	}
}

func TestRunJobEndToEndWithBookmarksAndPaper(t *testing.T) {
	dir := t.TempDir()
	src := filepath.Join(dir, "images")
	if err := os.MkdirAll(src, 0755); err != nil {
		t.Fatal(err)
	}
	for i, size := range []struct{ w, h int }{{320, 160}, {160, 320}, {200, 200}} {
		name := fmt.Sprintf("photo%d.jpg", i+1)
		if err := os.WriteFile(filepath.Join(src, name), testJPEG(t, size.w, size.h), 0644); err != nil {
			t.Fatal(err)
		}
	}
	if err := os.WriteFile(filepath.Join(src, "bad.jpg"), []byte("not an image"), 0644); err != nil {
		t.Fatal(err)
	}
	out := filepath.Join(dir, "result.pdf")
	o := Options{
		Source: src, PDFPass: "OpenSesame", OutPath: out,
		MaxEdge: 200, TargetMB: 5, Quality: 82,
		CompressionMode: "target-mb", PageMode: "paper", Paper: "A4",
		Bookmarks: true, Title: "测试合集", Workers: 2, Lang: "en",
	}
	j := newJob()
	path, size, pages, _, err := runJob(o, j)
	if err != nil || pages != 3 {
		t.Fatalf("runJob: pages=%d err=%v", pages, err)
	}
	if path != out || size <= 0 || size > int64(o.TargetMB)*1024*1024 {
		t.Fatalf("unexpected output %s (%d bytes)", path, size)
	}
	if len(j.getWarnings()) != 1 {
		t.Fatalf("expected exactly one skipped image, got %d", len(j.getWarnings()))
	}
	data, _ := os.ReadFile(out)
	for _, want := range []string{"%PDF-2.0", "/Encrypt", "/DCTDecode", "/MediaBox", "/Outlines"} {
		if !bytes.Contains(data, []byte(want)) {
			t.Fatalf("PDF missing %q", want)
		}
	}
	if bytes.Contains(data, []byte("测试合集")) {
		t.Fatal("encrypted PDF leaked raw Unicode metadata")
	}
}
