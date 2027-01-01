package main

import (
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

// writeErrorReport writes a diagnostic report next to the output PDF.
// Passwords are deliberately never written to disk. A user-owned existing file
// is preserved and the report is written to a unique sibling instead.
func writeErrorReport(path string, o Options, warnings []Msg, repaired int, fatal error) error {
	_, err := writeErrorReportSafe(path, o, warnings, repaired, fatal)
	return err
}

func writeErrorReportSafe(path string, o Options, warnings []Msg, repaired int, fatal error) (string, error) {
	path = nextErrorReportPath(path)
	if path == "" {
		return "", nil
	}
	if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil {
		return path, err
	}
	en := o.Lang != "zh"
	tr := func(zh, e string) string {
		if en {
			return e
		}
		return zh
	}
	var b strings.Builder
	b.WriteString(tr(ProductName+" — 错误报告", ProductName+" — Error report") + "\n")
	b.WriteString("============================================================\n")
	fmt.Fprintf(&b, "%-18s: %s\n", tr("版本", "Version"), AppVersion)
	fmt.Fprintf(&b, "%-18s: %s\n", tr("时间", "Time"), time.Now().Format("2006-01-02 15:04:05 -0700"))
	fmt.Fprintf(&b, "%-18s: %s / %s\n", tr("系统", "Platform"), runtime.GOOS, runtime.GOARCH)
	fmt.Fprintf(&b, "%-18s: %s\n", tr("运行时", "Runtime"), runtime.Version())
	b.WriteString("\n--- " + tr("任务参数（不含密码）", "Job parameters (passwords excluded)") + " ---\n")
	fmt.Fprintf(&b, "%-18s: %s\n", tr("输入", "Source"), o.Source)
	fmt.Fprintf(&b, "%-18s: %s\n", tr("输出", "Output"), o.OutPath)
	fmt.Fprintf(&b, "%-18s: %s\n", tr("压缩模式", "Compression"), o.CompressionMode)
	fmt.Fprintf(&b, "%-18s: %d MB\n", tr("目标体积", "Target size"), o.TargetMB)
	fmt.Fprintf(&b, "%-18s: %d px\n", tr("长边", "Max edge"), o.MaxEdge)
	fmt.Fprintf(&b, "%-18s: %s\n", tr("页面模式", "Page mode"), o.PageMode)
	fmt.Fprintf(&b, "%-18s: %d\n", tr("并发", "Workers"), o.Workers)
	fmt.Fprintf(&b, "%-18s: %s\n", tr("压缩包密码", "Archive password"), yesNo(o.ArchivePass != "", en))
	fmt.Fprintf(&b, "%-18s: %s\n", tr("PDF 密码", "PDF password"), yesNo(o.PDFPass != "", en))
	fmt.Fprintf(&b, "%-18s: %d\n", tr("自定义页序", "Custom order"), len(o.Order))
	b.WriteString("\n--- " + tr("问题明细", "Issues") + " ---\n")
	if fatal != nil {
		if m, ok := asMsg(fatal); ok {
			fmt.Fprintf(&b, "[%s] %s\n", tr("致命错误", "Fatal"), reportMessage(m, en))
		} else {
			fmt.Fprintf(&b, "[%s] %v\n", tr("致命错误", "Fatal"), fatal)
		}
	}
	if repaired > 0 {
		fmt.Fprintf(&b, "[%s] %d %s\n", tr("已自动补齐", "Repaired"), repaired,
			tr("张 JPEG 尾部数据不完整，已补齐并保留", "truncated JPEG file(s) repaired and kept"))
	}
	if len(warnings) == 0 && fatal == nil {
		b.WriteString(tr("（无）", "(none)") + "\n")
	}
	for i, w := range warnings {
		fmt.Fprintf(&b, "%3d. %s\n", i+1, reportMessage(w, en))
	}
	return path, os.WriteFile(path, []byte(b.String()), 0644)
}

func yesNo(v bool, en bool) string {
	switch {
	case v && en:
		return "set"
	case v:
		return "已设置"
	case en:
		return "not set"
	default:
		return "未设置"
	}
}

// removeStaleReport removes a previous report only when the file contains the
// marker written by this application. A caller may deliberately point
// --error-log at an existing file, so an unconditional os.Remove would be a
// data-loss bug.
func removeStaleReport(path string) {
	if path == "" {
		return
	}
	if !ownedReportPath(path) {
		return
	}
	_ = os.Remove(path)
}

func isOwnedReport(data []byte) bool {
	text := string(data)
	return strings.Contains(text, ProductName+" — Error report") ||
		strings.Contains(text, ProductName+" — 错误报告")
}

func nextErrorReportPath(path string) string {
	if path == "" {
		return ""
	}
	if !fileExists(path) || ownedReportPath(path) {
		return path
	}
	for i := 1; i < 10000; i++ {
		candidate := fmt.Sprintf("%s.%d", path, i)
		if _, err := os.Stat(candidate); os.IsNotExist(err) {
			return candidate
		}
	}
	return path
}

func fileExists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

func ownedReportPath(path string) bool {
	f, err := os.Open(path)
	if err != nil {
		return false
	}
	defer f.Close()
	data, err := io.ReadAll(io.LimitReader(f, 4096))
	return err == nil && isOwnedReport(data)
}

func isCancellationError(err error) bool {
	if m, ok := asMsg(err); ok {
		return m.Key == "err.cancelled"
	}
	return false
}

// localizedErrorText keeps nested diagnostics in the language selected for the
// current job. The outer event remains structured so each desktop UI can
// re-render it after a language switch.
func localizedErrorText(err error, lang string) string {
	if m, ok := asMsg(err); ok {
		return reportMessage(m, lang != "zh")
	}
	return err.Error()
}

func reportMessage(m Msg, en bool) string {
	text := m.localize()
	if !en {
		zh := map[string]string{
			"engine.skipped":    "第 {0} 张「{1}」已跳过：{2}",
			"engine.repaired":   "已自动补齐并保留 {0} 张尾部数据不完整的 JPEG",
			"err.noImages":      "没有找到支持的图片",
			"err.allFailed":     "所有图片均处理失败，未生成 PDF",
			"err.writeOut":      "无法写入输出文件",
			"err.outRequired":   "请指定输出文件路径",
			"err.outIsDir":      "输出路径是文件夹，请选择一个 PDF 文件名",
			"err.orderInvalid":  "自定义图片顺序无效：没有可用图片",
			"err.imageTooLarge": "图片超过安全限制，已跳过：{0}",
			"err.encrypt":       "无法创建 PDF 加密凭据",
			"err.readImage":     "读取「{0}」失败",
			"err.readImageBody": "读取「{0}」内容失败",
			"err.inputPath":     "找不到输入路径",
			"err.format":        "不支持的压缩格式 {0}",
			"err.zipOpen":       "无法打开 ZIP",
			"err.zipEncrypted":  "压缩包已加密，请输入密码",
			"err.extract":       "解压失败（压缩包密码可能不正确）",
			"err.7zOpen":        "无法打开 7z（密码可能不正确）",
			"err.rarPass":       "RAR 压缩包密码不正确",
			"err.rarOpen":       "无法打开 RAR",
			"err.listImages":    "无法读取压缩包内的图片",
			"err.pageRange":     "图片序号超出范围",
			"err.preview":       "无法预览此图片",
			"err.heic":          "不支持 HEIC/HEIF，请先转换为 JPG 或 PNG",
			"err.avif":          "不支持 AVIF，请先转换为 JPG 或 PNG",
			"err.jpegTruncated": "JPEG 数据不完整，尾部修复失败",
			"err.jpegBroken":    "JPEG 文件损坏或编码不受支持",
			"err.webpBroken":    "WebP 文件损坏或编码不受支持",
			"err.pngBroken":     "PNG 文件损坏或编码不受支持",
			"err.unknownImage":  "无法识别的图片格式或文件已损坏",
			"err.imageDims":     "图片尺寸异常",
			"err.encode":        "图片压缩失败",
			"err.cancelled":     "任务已取消",
			"err.method":        "目前仅支持 AES-256 加密",
		}
		if translated, ok := zh[m.Key]; ok {
			text = translated
			for i, a := range m.Args {
				text = strings.ReplaceAll(text, fmt.Sprintf("{%d}", i), a)
			}
		}
	}
	return text
}
