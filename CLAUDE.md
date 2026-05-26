# CLAUDE.md

本文档为 Claude Code (claude.ai/code) 提供本仓库的开发指南。

## 项目概述

**Cyber Clipboard**（极简剪贴板）— 一个基于 Qt GUI 的跨平台剪贴板历史记录管理器，使用 Python 开发。实时追踪剪贴板变化，维护可搜索的历史记录（含使用频次），并支持代码片段库以便快速访问常用文本片段。

## 架构

单文件应用（`main.py`），包含两个主要类：

- **`ClipboardApp`**（QWidget）— 主窗口。核心流程：
  1. 启动一个守护线程（`listen_clipboard`），每 500ms 轮询 `pyperclip`
  2. 使用 `SignalBus`（Qt 信号/槽机制）实现跨线程 UI 更新
  3. 历史记录存储在 `QListWidget` 中，行内显示使用次数（`"文本  (已使用 N 次)"`）
  4. 支持两种排序模式：按时间（最新优先）或按使用频次
  5. 数据持久化到 `clipboard_data.json`（history、text_count、snippets）
  6. 支持功能：置顶窗口、文本搜索过滤、单条删除、清空全部

- **`SnippetDialog`**（QDialog）— 代码片段库管理器。对命名、分类的文本片段进行增删改查。

### 核心依赖
- `PySide6` — Qt6 GUI 框架
- `pywin32` — Windows API 访问
- `pyperclip` — 跨平台剪贴板访问

## 开发命令

```bash
# 安装依赖
pip install -r requirements.txt

# 运行应用（在项目根目录）
python main.py

# 打包为独立可执行文件（仅 Windows，需要 conda）
build.bat
# 输出：dist\CyberClipboard.exe
```

注意：本项目未配置测试和代码检查工具。

## 重要细节

- **线程安全**：剪贴板监控运行在后台守护线程中。所有 UI 更新均通过 `SignalBus.new_clipboard_content` 信号发送到 Qt 主线程。
- **数据格式**：`clipboard_data.json` 存储三个键：`history`（字符串列表）、`text_count`（文本→使用次数的字典）、`snippets`（{name, content, category} 列表）。
- **中文界面**：整个界面均为中文。快捷键：Ctrl+S 打开代码片段对话框。
- **平台**：面向 Windows 设计（使用 `pyperclip` 处理平台差异，`build.bat` 采用 conda + Windows 批处理语法）。
