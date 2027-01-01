# Changelog

## [1.0.3] - 2027-01-01

本版本根据 Windows 实机审计和 Windows/macOS 功能差异报告逐项复核，修复确认的问题并统一 Windows/Linux PySide6 工作流。

### Windows / Linux front-end

- 重做为可调三栏工作区，来源、图片清单、预览、PDF 安全、压缩策略和输出文件均可独立调整尺寸，布局会保存并可重置。
- 增加图片表格、勾选、可靠倒序、恢复默认、拖入来源、批量选择、左转/右转、水平/垂直镜像、预览开关、多图预览、复制路径、显示文件和完成后打开结果。
- 页面默认使用原图比例。统一纸张模式才显示纸张选择。手机阅读尺寸和压缩尺寸预设与 macOS 对齐。
- 增加 PDF 密码确认、密码显示切换、权限档位、诊断报告路径反馈、页边距参数接线和任务队列入口。
- 修复语言切换残留中文、内部枚举直接显示、后台缩略图串台、进度条不重置、取消显示为失败和错误原因被覆盖。
- PyInstaller 包含 `VERSION`、图标和共享消息表，冻结后的标题和关于窗口不再显示 `vdev`。

### Engine security and reliability

- 输出路径如果是已有文件夹会直接拒绝，原目录内容保持不变。
- 未填写所有者密码时不再使用 `打开密码 + "-owner"` 的可预测规则，改用随机内存凭据保护权限位。
- Windows 文件替换在备份清理失败时尝试回滚，不把隐藏的旧文件误报为成功。
- 图片读取增加 256 MB 单文件和 1 亿像素上限，压缩包成员与预览共用有界读取，降低异常图片和解压炸弹造成内存耗尽的风险。
- 预览缩略图会在窗口尺寸变化后重新采样，关闭窗口时等待 helper 结束再清理临时文件。
- 增加输出目录和随机所有者凭据回归测试，发布 CI 增加 PySide6 离屏冒烟测试、tag 与 `VERSION` 一致性检查和 `SHA256SUMS`。

## [1.0.1] - 2027-01-01

本版本针对 1.0.0 质检报告逐项复核并修复确认的问题。

### Security and correctness

- 修复 PDF 字典中的字符串未加密问题。书签标题、文档标题和其他 PDF 字符串现在会与内容流一起使用 AES-256 加密，并补充了回归测试。
- 将 `/Info` 文档信息引用放回 PDF trailer，pypdf 和 pikepdf 均可读取标题与书签。
- 只设置所有者密码或限制打印、复制、编辑、注释时也会生成受保护 PDF，不再静默输出明文文件。
- Windows、Linux 和 macOS 前端通过标准输入传递压缩包密码、打开密码和所有者密码，避免密码出现在进程参数中。
- Windows 前端加载共享消息表，错误和进度事件不再显示原始 `err.*` 或 `engine.*` 键。

### Reliability and packaging

- macOS 任务队列使用 UUID 关联回调，清理已完成任务不会错写正在运行的任务。
- 停止 macOS 生成任务改用引擎取消协议，减少中断时的临时文件残留。
- 压缩包清单阶段会实际读取首个图片，错误密码更早返回明确的解压错误。
- 目标体积预算改为按比例预留 PDF 开销，避免小目标固定扣除 1 MB 后过度压缩。
- Windows 覆盖输出使用临时备份替换，替换失败时保留原文件。
- 版本号从 App bundle 的 `Info.plist` 读取，删除未使用的 Swift 草稿备份，补齐共享消息表和任务契约。
- “无损模式”改名为“JPEG 直通”，准确说明其适用条件。
- 公开 macOS DMG 仍为 ad-hoc 签名，README 增加了未公证说明和 Gatekeeper 操作步骤。

### Verification

- Go `vet`、普通测试和 race 测试通过。
- 使用 pypdf 6.21.4 与 pikepdf 9.11.0 独立回读加密 PDF，正确密码可读出中文标题、文件名书签和页数，错误密码被拒，权限位按设置写入。
- Swift AppKit 类型检查和优化构建通过，Windows/Linux Python 源码编译检查通过。

## [1.0.0] - 2027-01-01

ImageToSecurePDF 1.0.0 是合并版的首个稳定发布版本，统一了 ImageToPDF_Studio 与 image-to-encrypted-pdf 的核心能力。

### Added

- macOS 图片列表支持勾选多张图片、批量旋转和水平/垂直镜像。
- 预览区支持单图大预览和多图预览，并按图片比例自适应排版。
- 页面模式默认按原图像素长宽比输出，统一纸张仅在主动选择后显示，纸张选择器支持 A4、A5、Letter 和 Legal。
- macOS 主界面按已确认的深色/浅色概念图重排为三栏工作区，统一顶部步骤导航、卡片图标和底部操作区。

### Fixed

- 变换图片后保留原有选择状态，并立即刷新预览。
- 旋转和镜像参数会传递到 Go 引擎并应用到最终 PDF。
- 多图预览不再强制使用僵硬的方格布局。
- 修复主界面分隔条拖动无效、图标超出按钮、右侧卡片在窗口缩小时重叠的问题。
- 恢复手机阅读尺寸、压缩尺寸、PDF 密码确认和权限限制设置。
- 英文界面重新调整按钮、密码字段、压缩预设和底部操作区宽度，避免英文文本被截断。
- 原图模式使用统一缩放基准，避免异常 DPI 元数据改变页面长宽比。
- 增加 Linux amd64/arm64 便携包脚本和 CI 构建任务，Windows amd64 继续使用原生 PyInstaller 构建任务。

### Verification

- `go test ./...` 通过。
- macOS arm64、x86_64 和 universal DMG 均生成并通过 `hdiutil verify`。
- 通用 DMG 挂载后通过严格代码签名校验。

## [3.0.0-alpha.2] - 2026-12-31

### Fixed

- 修复 EXIF 方向 7 在非正方形图片上坐标错误并可能崩溃的问题。
- 修复透明 PNG 合成时颜色被重复乘 alpha 的问题，统一以白底输出。
- 修复 Windows 前端倒序实际按文本排序、切换来源后仍显示旧清单的问题。
- 修复缩略图收到非正长边参数时的异常路径。
- PDF 改为 PDF 2.0，中文标题和文件名书签使用 UTF-16BE，密码保护时元数据与书签也会加密。
- 输出文件改为临时文件写完后原子替换，避免失败任务留下半个 PDF。
- 权限复选框全部关闭时不再被引擎强制恢复为全部允许。

### Verification

- `go test ./...` 全部通过。
- 端到端验证加密 ZIP → AES-256 PDF，`pdfinfo` 可用正确密码打开并识别 6 页、PDF 2.0 和 AES-256，错误密码被拒绝。

## [3.0.0-alpha.1] - 2026-11-21

### Added

- 新项目骨架：共享 Go 引擎、macOS SwiftUI 原型、Windows PySide6 前端骨架、统一配置契约与消息表。
- 引擎合入 DPI/纸张页面模式、文件名书签、PDF 元数据、所有者密码与权限位、无损嵌入模式、取消协议。
- 统一 JSON 行协议新增 `cancel` 与 `version`。
- macOS 原型可直接打开加密 ZIP / 7z / RAR，设置目标体积与 PDF 密码并生成 PDF。

### First usable desktop revision

- Windows/Linux PySide6 前端升级为可用界面，支持来源选择、预览、拖拽排序、页面/压缩/权限设置、诊断报告、明暗主题和中英切换。
- `engine_client.py` 支持内置 helper、`IMGTOPDF_HELPER` 和 PATH 查找，取消与 JSON 行协议保持和 macOS 一致。
- 增加 Windows PyInstaller spec、PowerShell/BAT 打包脚本、跨平台 helper 构建脚本和 GitHub Actions 基础工作流。
- 引擎支持单张图片作为输入，不再要求先建立临时文件夹。

### Visual and packaging polish

- 修正 macOS 顶部版本徽章的自适应宽度，`v3.0.0-alpha.2` 不再溢出或与边框错位。
- 加入图片加锁 AppIcon、中文/英文 Finder 名称本地化和 `CFBundleIcon` 配置。
- Go helper 使用 `-trimpath -s -w`，Swift 前端使用 `-Osize`，测试 App 压缩包从约 5.6 MB 降到约 3.1 MB。

### Notes

- 第一版仅支持 AES-256；RC4/AES-128 暂不提供。
- Windows 前端尚未打包 EXE。
- 加密 PDF 在微信内置预览中的兼容性仍需真实场景回归。
