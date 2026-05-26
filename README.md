# CyberClipboard 极简剪贴板

一个基于 Qt GUI 的跨平台剪贴板历史记录管理器，使用 Python 开发。

实时追踪剪贴板变化，维护可搜索的历史记录（含使用频次），并支持代码片段库以便快速访问常用文本片段。

## 功能特性

- **实时监听** — 后台线程每 500ms 轮询剪贴板，自动记录复制内容
- **历史记录** — 可视化列表展示所有复制历史，点击即可回贴
- **使用频次统计** — 自动统计每条内容的粘贴次数
- **双模式排序** — 支持按时间（最新优先）和按使用频次排序
- **文本搜索** — 实时过滤历史内容
- **代码片段库** — 命名、分类管理常用文本片段（`Ctrl+S` 快捷键）
- **窗口置顶** — 一键开启/关闭置顶模式，随时可用
- **数据持久化** — 历史记录、片段库自动保存至 `clipboard_data.json`
- **右键菜单** — 单条删除、快速复制

## 环境要求

- Python 3.8+
- Windows（主要支持）

## 安装

```bash
pip install -r requirements.txt
```

依赖：

| 依赖 | 用途 |
|------|------|
| PySide6 | Qt6 GUI 框架 |
| pywin32 | Windows API 访问 |
| pyinstaller | 打包为独立可执行文件 |

## 运行

```bash
python main.py
```

## 打包为可执行文件

需要 conda 环境：

```bash
build.bat
# 输出：dist\CyberClipboard.exe
```

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+S` | 打开片段库 |

## 项目结构

```
.
├── main.py              # 主程序（单文件应用）
├── requirements.txt     # Python 依赖
├── build.bat            # Windows 打包脚本
├── CyberClipboard.spec  # PyInstaller 打包配置
├── CLAUDE.md            # 开发指南
└── .gitignore
```

## 数据格式

`clipboard_data.json` 存储三个键：

- `history` — 字符串列表（历史记录）
- `text_count` — 文本 → 使用次数的字典
- `snippets` — `{name, content, category}` 列表（片段库）
