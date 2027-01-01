# ImageToSecurePDF

[![Release](https://img.shields.io/github/v/release/borisKP/ImageToSecurePDF?display_name=tag&sort=semver)](https://github.com/borisKP/ImageToSecurePDF/releases)
[![CI](https://github.com/borisKP/ImageToSecurePDF/actions/workflows/ci.yml/badge.svg)](https://github.com/borisKP/ImageToSecurePDF/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/borisKP/ImageToSecurePDF)](LICENSE)
[![Platforms](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-2563eb)](#平台支持)

ImageToSecurePDF 是一个离线运行的图片合集转加密 PDF 工具。它把图片文件、文件夹或加密压缩包中的图片合成为一个 PDF，并提供顺序调整、压缩、预览、密码保护和权限限制。

项目合并了 [`ImageToPDF_Studio`](https://github.com/borisKP/ImageToPDF_Studio) 与 [`image-to-encrypted-pdf`](https://github.com/borisKP/image-to-encrypted-pdf) 的核心能力。转换逻辑由一份共享 Go 引擎负责，桌面界面按平台使用原生入口。

> 当前稳定版本为 **1.0.4**。软件默认按原图像素长宽比生成页面，不强制套用 A4。

> 1.0.4 继续统一 Windows、Linux 和 macOS 的压缩模式、取消流程、预览生命周期、诊断报告、英文界面和队列状态。使用旧版本生成过受权限限制的 PDF 时，建议用 1.0.4 重新生成。

## 界面预览

### macOS 中文界面

![ImageToSecurePDF macOS 中文界面](docs/screenshots/macos-zh.png)

### macOS English interface

![ImageToSecurePDF macOS English interface](docs/screenshots/macos-en.png)

截图使用当前 AppKit 界面和本地生成的合成测试图片制作，不包含真实用户资料。真实转换过程中，预览区域会显示用户选择的图片。

## 主要功能

### 来源与图片队列

- 直接选择单张图片、图片文件夹或压缩包
- 支持 ZIP、AES ZIP、7z、RAR 和 RAR5
- 加密压缩包密码和 PDF 密码通过子进程标准输入传递，不进入命令行参数，不保存到磁盘
- 读取清单后显示文件名、包内路径、磁盘路径和原图信息
- 支持勾选多张图片
- 支持拖拽调整顺序
- 支持置顶、上移、下移、置底、倒序和移除
- PDF 页序严格跟随当前图片清单

### 预览与图像处理

- 单张图片预览
- 多选图片预览
- 预览开关可关闭，关闭后不解码图片，也不生成临时预览文件
- macOS、Windows 和 Linux 预览区均提供左转 90°、右转 90°、水平镜像和垂直镜像
- 自动修正 EXIF 方向
- 预览失败时保留路径信息，便于定位问题文件
- 支持复制路径和在 Finder、资源管理器或 Linux 文件管理器中显示

### 压缩与页面

- 目标体积控制，单位为 MB
- 长边限制，单位为像素
- JPEG 画质滑块
- 手机阅读尺寸预设，10 MB、1200 px、质量 70
- 压缩尺寸预设，5 MB、1000 px、质量 58
- 默认页面模式为 **原图比例**
- 原图模式使用原始像素长宽比，DPI 只用于物理尺寸缩放
- 可选按原图比例适配
- 可主动切换到统一纸张模式，再选择 A4、A5、Letter 或 Legal
- 支持屏幕、均衡、印刷、极限压缩和 JPEG 直通模式。JPEG 直通只在不需要缩放、旋转或重新编码且满足限制时保留原 JPEG，PNG 等格式仍会按 JPEG 输出
- Windows、Linux 和 macOS 会向同一 Go 引擎传递上述压缩模式与预设参数，桌面端行为保持一致
- 处理过程中会按目标体积自动再压缩，尽量保留可用画质
- 为避免异常文件耗尽内存，单张输入限制为 256 MB，解码像素限制为 1 亿像素，超限文件会被跳过并记录到诊断报告

### PDF 安全

- AES-256 PDF 打开密码
- 密码确认，避免输入错误
- 所有者密码。打开密码留空时，只要设置了所有者密码或权限限制仍会生成受保护的 PDF
- 未填写所有者密码时，软件在内存中生成随机所有者凭据，不使用可预测的密码派生规则
- 打印、复制、编辑和注释权限控制
- PDF 元数据和文件名书签支持 Unicode
- 密码不会写入日志或错误报告
- 选择“完全允许”且不填写 PDF 打开密码时输出普通 PDF
- 默认“仅允许阅读”即使不填写打开密码也会生成受权限限制的加密 PDF，这是为了避免误输出可打印、可复制的文件

### 输出与任务

- 输出路径可自定义
- 输出文件名跟随当前界面语言生成
- 失败时可自动写出诊断报告
- 支持停止当前生成任务
- Windows/Linux 提供同一套单任务界面、可调三栏布局、任务队列入口、预览开关和结果操作
- macOS 使用原生 AppKit，Windows/Linux 使用 PySide6，三端共用参数和 Go 引擎
- 生成完成后可直接打开 PDF 或在文件管理器中显示
- 进度、耗时、跳过文件和自动修复信息会持续反馈

### 多语言与外观

- 中文和 English 界面
- 系统、浅色、深色三种外观模式
- macOS 界面按窗口宽度自适应，三栏不会超出窗口
- 中文/英文应用名称、应用图标和版本号随安装包提供

## 平台支持

| 平台 | 界面 | 架构 | 交付方式 |
| --- | --- | --- | --- |
| macOS | AppKit 原生界面 | Apple Silicon、Intel、Universal 2 | DMG 安装包 |
| Windows 10/11 | PySide6 | amd64 | Windows 原生构建 EXE |
| Linux | PySide6 | amd64、arm64 | 便携 tar.gz 或源码运行 |

所有平台共用 `engine/` 下的 Go 引擎。压缩包读取、图片处理、PDF 生成和加密逻辑不会因为平台不同而分叉。

## 下载与发布

稳定版本的安装包放在 [GitHub Releases](https://github.com/borisKP/ImageToSecurePDF/releases)。源码仓库只保留可审查的源代码、构建脚本和文档，避免把本地签名、临时目录或重复二进制提交到 Git 历史。
每个自动发布版本同时提供 `SHA256SUMS`。公开 Windows EXE 未使用 Authenticode 签名，macOS DMG 使用 ad-hoc 签名且未公证，首次运行时请按系统提示确认来源，并在下载后先校验哈希。

macOS 构建会生成以下三种包：

- `ImageToSecurePDF-1.0.4-macOS-arm64.dmg`
- `ImageToSecurePDF-1.0.4-macOS-x86_64.dmg`
- `ImageToSecurePDF-1.0.4-macOS-universal.dmg`

Apple Silicon Mac 推荐 Universal 或 arm64。Intel Mac 使用 x86_64 或 Universal。

Windows 64 位 GUI EXE 由 Windows runner 执行 `windows/build.ps1` 生成。EXE 内含 `VERSION`、图标和共享消息表，标题栏与关于窗口会显示发布版本。Linux 便携包由 `scripts/package-linux.sh` 生成。

## 从源码构建

### 环境要求

- Go 1.27 或更高版本
- macOS 构建需要 Xcode Command Line Tools
- Windows/Linux 图形界面需要 Python 3.10 或更高版本和 PySide6
- Windows 打包 EXE 需要 PyInstaller

### 运行引擎测试

```bash
cd engine
go test ./...
```

### 构建 macOS DMG

```bash
export PATH=/tmp/gotoolchain/bin:$PATH
MACOS_ARCH=universal ./macos/build_dmg.sh
```

支持的 `MACOS_ARCH` 值为 `arm64`、`x86_64` 和 `universal`。构建脚本会同步根目录 `VERSION`，复制应用图标和本地化 Finder 名称，并对 DMG 内的 App 做严格签名校验。公开构建使用 ad-hoc 签名，不包含 Developer ID 公证。首次打开时如果 Gatekeeper 拦截，请在 Finder 中对 App 使用“打开”，或在确认来源可信后执行 `xattr -dr com.apple.quarantine "/Applications/图片合集转加密 PDF.app"`。

### 构建 Windows EXE

在 Windows PowerShell 中运行：

```powershell
.\windows\build.ps1
```

也可以双击或在命令提示符中运行：

```bat
windows\build.bat
```

输出文件为 `dist\ImageToSecurePDF.exe`。Go 引擎会以内置二进制方式打入 EXE，用户不需要单独安装 Go。

### 构建 Linux 便携包

```bash
./scripts/package-linux.sh amd64
./scripts/package-linux.sh arm64
```

生成的 tar.gz 包含启动器、PySide6 前端、对应架构的 Go 引擎和运行说明。安装 PySide6 后即可运行包内的 `ImageToSecurePDF` 启动器。

Linux 也可以直接从源码运行：

```bash
python3 -m pip install -r windows/requirements.txt
python3 run_desktop.py
```

### 直接运行共享引擎

```bash
cd engine
go build -trimpath -ldflags="-s -w" -o ../imgtopdf-helper .

printf '%s\n' '{"archivePass":"压缩包密码","pdfPass":"PDF打开密码","ownerPass":""}' | ./imgtopdf-helper build \
  --src ./photos.zip \
  --secrets-stdin \
  --out ./photos.pdf \
  --target-mb 20 \
  --max-edge 1600 \
  --page image
```

`--page image` 表示按原图像素长宽比生成页面。也可以使用 `--page fit` 或 `--page paper`。当使用 `paper` 时，再通过 `--paper A4`、`A5`、`Letter` 或 `Legal` 指定固定纸张。

## 架构

```text
macOS AppKit ───────┐
                    ├── JSON Lines ── shared Go engine
Windows PySide6 ────┤                  list / thumb / build / cancel / version
Linux PySide6 ──────┘
```

目录说明：

```text
engine/                 共享 Go 引擎和单元测试
macos/                  macOS AppKit 前端、图标和 DMG 脚本
windows/                Windows/Linux PySide6 前端和 EXE 脚本
scripts/                Linux 便携包和跨平台辅助脚本
shared/                 配置契约与消息表
tests/                  测试数据生成脚本
docs/screenshots/       README 使用的界面截图
docs/                   方案、决策、审查和回归记录
```

## 数据安全与隐私

- 默认不联网
- 不包含遥测、广告或统计服务
- 压缩包密码和 PDF 密码通过标准输入传递，只存在于当前进程内
- 日志和错误报告会主动排除密码内容
- 输出失败时使用临时文件，完成后再原子替换目标文件
- 生成失败不会覆盖已有的有效 PDF
- 单张图片读取和解码有大小上限，压缩包成员也会在进入解码前检查上限
- 开源许可证为 MIT

## 测试与质量检查

每次发布前至少执行：

```bash
cd engine && go vet ./... && go test -race ./...
PYTHONPYCACHEPREFIX=/tmp/imagetosecurepdf-pycache python3 -m compileall -q windows run_desktop.py
python3 -m json.tool shared/messages.json >/dev/null
python3 -m json.tool shared/job.schema.json >/dev/null
bash -n scripts/package-linux.sh
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s windows/tests -v
```

GitHub Actions 会在 Linux、Windows 和 macOS runner 上测试共享引擎，并构建 Windows EXE、Linux 便携包和 macOS DMG。

## 贡献

请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。功能改动应同时补充测试或说明无法自动化测试的原因。界面改动建议附上中英文截图，并说明测试平台和架构。

安全问题请阅读 [SECURITY.md](SECURITY.md)，不要直接在公开 Issue 中发布密码、样例文件或可利用漏洞细节。

## 许可

MIT License。Copyright © 2026 borisKP。
