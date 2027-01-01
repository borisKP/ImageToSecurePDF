# ImageToSecurePDF 1.0.3 状态

这是 1.0.3 稳定版的公开状态页。版本号唯一来源是根目录 `VERSION`。

## 已完成

- 共享 Go 引擎统一负责归档读取、图片处理、PDF 生成、压缩和 AES-256 加密
- 支持 ZIP、AES ZIP、7z、RAR 和 RAR5 图片来源
- 支持图片文件、文件夹和压缩包
- 支持图片清单勾选、拖拽排序、置顶、上移、下移、置底、倒序和移除
- 支持预览、旋转、水平镜像、垂直镜像、复制路径和打开所在目录
- 默认按原图像素长宽比生成页面，A4 等固定纸张需要主动选择
- 支持目标体积、长边、质量、手机阅读尺寸和压缩尺寸预设
- 支持 PDF 打开密码、所有者密码和打印、复制、编辑、注释权限
- macOS 原生 AppKit 界面、中文 Finder 名称、英文 Finder 名称和应用图标
- Windows 10/11 64 位 PySide6 界面与 PyInstaller 构建脚本，包含同等的预览变换、原图比例、密码确认、权限档位、诊断报告和结果操作
- Linux amd64 和 arm64 PySide6 便携包脚本
- 中文、English、系统浅色和深色主题
- GitHub Actions 覆盖引擎测试、Windows EXE、Linux 便携包和 macOS DMG
- README 截图、贡献指南、安全策略、行为准则和 Issue 模板

## 平台交付

| 平台 | 当前交付方式 | 架构 |
| --- | --- | --- |
| macOS | arm64、x86_64、Universal 2 DMG | Apple Silicon、Intel |
| Windows | PyInstaller 生成的原生 EXE | amd64 |
| Linux | tar.gz 便携包或源码运行 | amd64、arm64 |

## 已知边界

- Windows 和 Linux 1.0.3 提供统一的单任务界面和任务队列入口。macOS 继续提供原生 AppKit 队列窗口
- Windows EXE 需要在 Windows runner 或 Windows 主机上构建
- Linux 图形界面依赖系统可用的 PySide6 运行环境
- 分卷 RAR 是否可完整读取取决于归档格式和测试文件

## 发布前验证

```bash
cd engine && go test ./...
cd ..
PYTHONPYCACHEPREFIX=/tmp/imagetosecurepdf-pycache python3 -m compileall -q windows run_desktop.py
bash -n scripts/package-linux.sh
```

macOS 构建会执行 Swift 类型检查、编译 AppKit 前端和 Go helper，并同步 `VERSION`、本地化 Finder 名称与应用图标。
