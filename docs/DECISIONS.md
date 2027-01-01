# 决策记录

本页记录 ImageToSecurePDF 1.0.4 的公开技术决策。

## 产品名和版本

产品名为 `ImageToSecurePDF`。仓库、应用、helper 和发布文件统一使用此名称。根目录 `VERSION` 是唯一版本来源，当前值为 `1.0.4`。

## 共享引擎使用 Go

共享转换引擎使用 Go，负责归档读取、图片处理、压缩、PDF 生成和 AES-256 加密。这样可以让 macOS、Windows 和 Linux 共用相同的文件处理逻辑，减少行为差异和重复依赖。

## 桌面界面按平台实现

macOS 使用 AppKit 原生界面。Windows 和 Linux 使用 PySide6 界面。两类前端通过 JSON Lines 协议调用同一个 Go helper。

## 默认页面模式使用原图比例

1.0.0 默认使用 `image` 页面模式。每页沿用原图像素长宽比，DPI 仅用于物理尺寸计算。A4、A5、Letter 和 Legal 作为主动选择的固定纸张模式提供，普通图片不会被强制裁切到 A4。

## 安全默认值

默认使用 AES-256。密码只在当前进程内使用，不写入日志、错误报告或配置文件。选择“完全允许”且没有设置 PDF 打开密码时，输出为普通 PDF。默认“仅允许阅读”会生成受权限限制的加密 PDF。

## 发行内容保持轻量

公共仓库保留源代码、构建脚本、测试代码和文档。DMG、EXE、Linux tar.gz 和临时测试文件通过 GitHub Releases 或 CI Artifacts 交付，不把重复二进制写入 Git 历史。
