# 代码审查与回归记录

版本：`1.0.4`

## 已检查内容

- EXIF 方向处理覆盖非正方形图片
- 透明 PNG 合成保持正确的颜色和 alpha
- PDF 标题、文件名书签和元数据使用 Unicode 编码
- AES-256 PDF 的字符串和流均按密码保护，pypdf 与 pikepdf 独立回读通过
- 输出采用临时文件写入，完成后原子替换，避免留下半成品
- 权限选项保持用户选择，不会被默认值覆盖
- Windows 前端的倒序按当前图片清单反转
- 切换来源时清空旧清单、预览和详情
- 缩略图长边参数异常时回退到安全默认值
- 文件名排序按 Unicode 自然顺序处理
- 默认页面模式使用原图比例，固定纸张需要主动选择
- 中文和英文界面文案同步，长文件名在可用宽度内截断
- Windows/Linux 前端离屏冒烟测试覆盖倒序、页面模式、旋转/镜像参数、页边距、密码确认、语言切换和版本标题
- Windows 输出路径为目录时拒绝写入，避免替换用户目录
- 未填写所有者密码时使用随机内存凭据，不能由打开密码推导出所有者密码

## 已执行验证

- `cd engine && go vet ./... && go test -race ./...`
- `PYTHONPYCACHEPREFIX=/tmp/imagetosecurepdf-pycache python3 -m compileall -q windows run_desktop.py`
- `bash -n scripts/package-linux.sh`
- 生成密码归档并执行 `list`、`thumb` 和 `build` 端到端流程
- 验证生成 PDF 的页数、PDF 版本、AES-256 加密和书签
- 错误密码不会新建输出文件，也不会覆盖已有有效 PDF
- 检查失败报告不包含归档密码和 PDF 密码
- macOS AppKit 前端通过 Swift 类型检查，并生成 arm64、x86_64、Universal 2 构建
- DMG 通过磁盘映像校验和严格代码签名校验

## 建议的后续回归

- 在 Windows 真机验证拖拽、预览、停止和 PyInstaller 安装流程
- 在 macOS Preview、Adobe Acrobat 和微信内置预览中打开加密 PDF
- 使用分卷 RAR、超大图片、损坏 PNG 和重复文件名目录做压力测试
