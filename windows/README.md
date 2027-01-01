# Windows / Linux 前端（ImageToSecurePDF 1.0.1）

`app.py` 是共享 Go 引擎的 PySide6 前端。它也能在 Linux 运行，macOS 用户可以选择仓库里的原生 AppKit 前端。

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
