package main

import (
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

// writeErrorReport writes a diagnostic report next to the output PDF.
// Passwords are deliberately never written to disk.
func writeErrorReport(path string, o Options, warnings []Msg, repaired int, fatal error) error {
	if path == "" {
		return nil
	}
	if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil {
		return err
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
	return os.WriteFile(path, []byte(b.String()), 0644)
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

func removeStaleReport(path string) {
	if path == "" {
		return
	}
	// The user may supply a custom report path. Remove exactly that path when
	// a later run succeeds instead of relying on a few conventional suffixes.
	_ = os.Remove(path)
}

func reportMessage(m Msg, en bool) string {
	text := m.localize()
	if !en {
		zh := map[string]string{
			"engine.skipped":    "第 {0} 张「{1}」已跳过：{2}",
			"engine.repaired":   "已自动补齐并保留 {0} 张尾部数据不完整的 JPEG",
			"err.noImages":      "没有找到支持的图片",
			"err.readImage":     "读取「{0}」失败：{1}",
			"err.readImageBody": "读取「{0}」内容失败：{1}",
			"err.extract":       "解压失败（压缩包密码可能不正确）：{0}",
			"err.preview":       "无法预览此图片：{0}",
			"err.writeOut":      "无法写入输出文件：{0}",
			"err.outIsDir":      "输出路径是文件夹，请选择一个 PDF 文件名",
			"err.imageTooLarge": "图片「{0}」超过 256 MB 或 1 亿像素安全限制",
			"err.cancelled":     "任务已取消",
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
