# Cadence 17.4 中文助手

这是 Cadence 17.4 中文适配项目的源码和翻译资源，包含菜单、表单、右侧选项和 Capture 相关适配。

## 目录

- `core/` 核心适配脚本和翻译配置
- `capture/` Capture 资源扫描、适配和校验脚本
- `forms/` 17.4 表单翻译资源及生成脚本
- `menus/17.4/` Allegro 17.4 中英文菜单和 Skill 菜单
- `options2/site174/` 17.4 右侧选项和表单资源
- `resources/174/` 17.4 翻译词库、菜单资源和字典
- `resources/fonts/` 中文界面字体
- `gui/` 助手界面源码和构建脚本

## 使用说明

1. 在本机安装 Cadence 17.4，并确认安装目录和许可证配置正常。
2. 先备份 Cadence 的原始资源文件。
3. 使用根目录的管理脚本执行检查和适配操作。
4. 适配完成后重新启动 Cadence，按需检查菜单、表单、右侧选项和 Capture 界面。

本仓库只保存源码和适配资源，不包含 Cadence 安装包、Cadence 原始二进制文件、用户工程文件、本机恢复包或测试运行产物。

## 验证

```powershell
python manage.py check
```

具体安装路径和版本参数以本机实际 Cadence 安装为准。
