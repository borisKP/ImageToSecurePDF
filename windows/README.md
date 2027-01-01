# Windows / Linux 前端（ImageToSecurePDF 1.0.4）

`app.py` 是共享 Go 引擎的 PySide6 前端。Windows 和 Linux 使用同一套三栏工作区、预览变换、权限、诊断报告和结果操作，macOS 用户可以选择仓库里的原生 AppKit 前端。

## 源码运行

```bash
cd engine
go build -trimpath -ldflags="-s -w" -o ../windows/imgtopdf-helper.exe  # Windows
# Linux: go build -trimpath -ldflags="-s -w" -o ../windows/imgtopdf-helper .
cd ..
python -m pip install -r windows/requirements.txt
python run_desktop.py
```

Windows 下输出文件名为 `imgtopdf-helper.exe`。如果 helper 在其他目录，设置 `IMGTOPDF_HELPER` 环境变量即可。

## 打包 Windows EXE

```bat
windows\build.bat
```

脚本会先编译无 CGO 的 Go helper，再由 PyInstaller 生成 `dist\ImageToSecurePDF.exe`。
转换核心不重复放进 Python，因此体积和行为在两端保持一致。

前端通过 helper 的标准输入传递压缩包密码和 PDF 密码，不把密码拼入命令行参数。公开构建包含共享的 `shared/messages.json`，所以引擎事件会按当前界面语言显示。

界面支持中文和 English、浅色/深色/跟随系统主题、拖入来源、图片清单倒序和页序调整、左转/右转/水平镜像/垂直镜像、原图比例页面、目标体积、屏幕/均衡/印刷/极限压缩/JPEG 直通模式、手机阅读尺寸和压缩尺寸预设、密码确认、权限档位、诊断报告、输出预览和任务队列入口。窗口中的列、三栏边界和日志区域可以拖动，尺寸会保存到当前用户设置。

共享引擎会限制单张输入为 256 MB、解码像素为 1 亿像素。超限图片会跳过并在诊断报告中说明，预览和正式生成使用相同的有界读取规则。
