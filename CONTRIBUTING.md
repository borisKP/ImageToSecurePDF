# 贡献指南

感谢你参与 ImageToSecurePDF。项目以跨平台、离线处理、可复现构建和清晰的用户体验为优先目标。

## 开发环境

- Go 1.22 或更高版本，用于共享转换引擎
- macOS 13 或更高版本，用于 AppKit 桌面应用
- Python 3.10 或更高版本，用于 Windows 和 Linux 桌面应用
- PySide6、PyInstaller 以及 7-Zip 命令行工具，用于对应平台构建

## 代码结构

- `engine/` 负责归档读取、图片处理、PDF 生成和加密
- `macos/` 提供原生 AppKit 界面与 DMG 打包脚本
- `windows/` 提供 PySide6 界面、PyInstaller 配置和 Windows 构建脚本
- `scripts/` 提供共享引擎、Linux 便携包和辅助构建脚本
- `shared/` 保存跨平台消息结构和任务协议
- `tests/` 保存测试素材与测试辅助程序

## 本地验证

```bash
cd engine
go test ./...
cd ..
python3 -m compileall -q windows run_desktop.py
bash -n scripts/package-linux.sh
```

macOS 构建可以使用以下命令

```bash
MACOS_ARCH=arm64 ./macos/build.sh
MACOS_ARCH=arm64 ./macos/build_dmg.sh
```

Windows 构建请在 Windows PowerShell 中运行 `windows/build.ps1`。Linux 便携包可以在 Linux 主机上运行 `scripts/package-linux.sh amd64 arm64`。

## 提交规范

1. 为功能或修复建立独立分支
2. 保持跨平台逻辑集中在 `engine/` 或共享协议中
3. 新增界面文案时同时补齐中文和英文
4. 不提交个人图片、压缩包、密码、构建产物或签名证书
5. 运行与改动相关的测试，并在拉取请求中说明结果
6. 提交信息建议使用简短的动词开头，例如 `fix: preserve original image ratio`

## 拉取请求检查清单

- [ ] 说明改动目的和用户可见变化
- [ ] 说明影响的平台
- [ ] 已运行相关测试或解释无法运行的原因
- [ ] 已更新 README、CHANGELOG 或界面截图
- [ ] 未包含敏感信息和大体积构建产物
- [ ] 新增功能保留原图比例和离线处理原则

## 问题反馈

请先搜索已有 Issue，再使用对应的 Issue 模板。安全漏洞请参阅 [SECURITY.md](SECURITY.md)，不要在公开 Issue 中披露可利用细节。
