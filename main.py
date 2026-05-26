import sys
import threading
import time
import json
import os
import pyperclip
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QListWidget,
                               QPushButton, QLabel, QListWidgetItem, QHBoxLayout,
                               QMessageBox, QMenu, QLineEdit, QTextEdit, QDialog)
from PySide6.QtCore import Qt, Signal, QObject, QSize
from PySide6.QtGui import QAction, QIcon

# 信号类，用于线程间通信
class SignalBus(QObject):
    new_clipboard_content = Signal(str)

class ClipboardApp(QWidget):
    def __init__(self):
        super().__init__()
        self.current_clipboard_text = ""
        self.clipboard_history = []
        self.text_count = {}  # 文本 -> 被复制次数
        self.snippets = []   # 片段库
        self.sort_mode = "time"  # "time" or "count"
        self.signal_bus = SignalBus()
        self.signal_bus.new_clipboard_content.connect(self.add_to_list)
        self.init_ui()

        # 加载保存的历史记录
        self.load_data()

        # 启动后台监听线程
        threading.Thread(target=self.listen_clipboard, daemon=True).start()

    def init_ui(self):
        # 窗口基础设置
        self.setWindowTitle('极简剪贴板')
        self.setGeometry(300, 300, 400, 600)

        # 布局
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 1. 置顶开关
        self.top_toggle = QPushButton("📌 窗口置顶")
        self.top_toggle.setCheckable(True)
        self.top_toggle.setFixedHeight(35)
        self.top_toggle.clicked.connect(self.toggle_always_on_top)
        # 设置初始样式
        self.top_toggle.setStyleSheet("background-color: #4a90d9; color: white;")
        layout.addWidget(self.top_toggle)

        # 2. 标题/说明
        label = QLabel("📋 复制历史记录")
        label.setStyleSheet("font-size: 14px; font-weight: bold; color: #333;")
        layout.addWidget(label)

        # 3. 搜索框
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("🔍 搜索历史...")
        self.search_box.setFixedHeight(35)
        self.search_box.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 5px; padding: 0 10px; font-size: 13px;")
        self.search_box.textChanged.connect(self.search_text)
        layout.addWidget(self.search_box)

        # 4. 列表展示区域
        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.copy_back)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self.show_context_menu)
        layout.addWidget(self.list_widget)

        # 5. 底部按钮区域
        button_layout = QHBoxLayout()

        self.clear_btn = QPushButton("🗑️ 清空")
        self.clear_btn.setFixedHeight(35)
        self.clear_btn.clicked.connect(self.clear_all)
        button_layout.addWidget(self.clear_btn)

        self.sort_btn = QPushButton("📊 按时间")
        self.sort_btn.setFixedHeight(35)
        self.sort_btn.clicked.connect(self.toggle_sort)
        button_layout.addWidget(self.sort_btn)

        self.snippet_btn = QPushButton("📝 片段库")
        self.snippet_btn.setFixedHeight(35)
        self.snippet_btn.clicked.connect(self.open_snippet_dialog)
        button_layout.addWidget(self.snippet_btn)

        layout.addLayout(button_layout)

        self.setLayout(layout)

        # 应用样式表
        self.apply_styles()

    def get_data_file(self):
        """获取数据文件路径"""
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clipboard_data.json')

    def load_data(self):
        """从文件加载历史记录"""
        data_file = self.get_data_file()
        if os.path.exists(data_file):
            try:
                with open(data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.clipboard_history = data.get('history', [])
                    self.text_count = data.get('text_count', {})
                    self.snippets = data.get('snippets', [])

                    # 重新加载列表
                    for text in self.clipboard_history:
                        item = QListWidgetItem(text)
                        self.list_widget.addItem(item)
                        count = self.text_count.get(text, 0)
                        if count > 0:
                            item.setText(f"{text}  (已使用 {count} 次)")
                        # 防止重复添加时计数为0
                        if count == 0 and text not in self.text_count:
                            self.text_count[text] = 0

            except Exception:
                pass

    def save_data(self):
        """保存历史记录到文件"""
        data_file = self.get_data_file()
        try:
            data = {
                'history': [self.list_widget.item(i).text().split('  (已使用')[0]
                            for i in range(self.list_widget.count())],
                'text_count': self.text_count,
                'snippets': self.snippets,
            }
            with open(data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def apply_styles(self):
        """应用美化样式"""
        self.setStyleSheet("""
            QWidget {
                background-color: #f5f5f5;
                font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
            }
            QPushButton {
                background-color: #4a90d9;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
            QPushButton#clear_btn {
                background-color: #e74c3c;
            }
            QPushButton#clear_btn:hover {
                background-color: #c0392b;
            }
            QLabel {
                color: #555;
            }
        """)

        # 列表项样式
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 8px;
                outline: none;
                padding: 5px;
            }
            QListWidget::item {
                padding: 12px 15px;
                margin: 8px 5px;
                border-radius: 6px;
                border: 1px solid #eee;
                background-color: #fafafa;
                font-size: 13px;
                line-height: 1.5;
            }
            QListWidget::item:hover {
                background-color: #e8f4fd;
                border-color: #4a90d9;
            }
            QListWidget::item:selected {
                background-color: #b3d9ff;
                color: #333;
            }
            QListWidget::item::marker {
                color: #4a90d9;
            }
        """)

    def toggle_always_on_top(self, checked):
        # 设置窗口置顶属性
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, checked)
        self.show()
        # 更新按钮样式，让用户能分辨当前状态
        if checked:
            self.top_toggle.setStyleSheet("background-color: #27ae60; color: white;")
            self.top_toggle.setText("📌 窗口置顶（已开启）")
        else:
            self.top_toggle.setStyleSheet("background-color: #4a90d9; color: white;")
            self.top_toggle.setText("📌 窗口置顶")

    def listen_clipboard(self):
        # 后台循环监听剪贴板
        while True:
            try:
                text = pyperclip.paste()
                if text and text != self.current_clipboard_text:
                    self.current_clipboard_text = text
                    # 通过信号发送数据到主线程更新UI
                    self.signal_bus.new_clipboard_content.emit(text)
            except Exception:
                pass
            time.sleep(0.5)

    def search_text(self, text):
        """实时搜索过滤列表（只搜索原文，不搜索使用次数）"""
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            raw_text = item.text().split('  (已使用')[0]
            if not text or text.lower() in raw_text.lower():
                item.setHidden(False)
            else:
                item.setHidden(True)

    def add_to_list(self, text):
        # 防止重复添加
        for i in range(self.list_widget.count()):
            if self.list_widget.item(i).text().split('  (已使用')[0] == text:
                # 重复项，移到最前面
                self.list_widget.takeItem(i)
                item = QListWidgetItem(f"{text}  (已使用 {self.text_count.get(text, 0)} 次)")
                self.list_widget.insertItem(0, item)
                item.setSizeHint(QSize(0, 50))
                return

        count = self.text_count.get(text, 0)
        item = QListWidgetItem(f"{text}  (已使用 {count} 次)")
        self.list_widget.insertItem(0, item)
        if text not in self.text_count:
            self.text_count[text] = 0

        # 保存数据
        self.save_data()

        # 设置列表项的文本对齐和大小提示
        item.setSizeHint(QSize(0, 50))

    def copy_back(self, item):
        # 点击列表项，复制回剪贴板
        text = item.text().split('  (已使用')[0]
        pyperclip.copy(text)
        self.text_count[text] = self.text_count.get(text, 0) + 1

        # 更新显示
        item.setText(f"{text}  (已使用 {self.text_count[text]} 次)")

        # 按频率排序时重新排列
        if self.sort_mode == "count":
            self.reorder_by_count()

    def clear_all(self):
        """清空所有历史记录"""
        reply = QMessageBox.question(
            self,
            '确认清空',
            '确定要清空所有历史记录吗？此操作不可恢复。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.list_widget.clear()
            self.clipboard_history = []
            self.text_count.clear()
            self.save_data()

    def toggle_sort(self):
        """切换排序模式：按时间 <-> 按频率"""
        if self.sort_mode == "time":
            self.sort_mode = "count"
            self.sort_btn.setText("📊 按频率")
            self.reorder_by_count()
        else:
            self.sort_mode = "time"
            self.sort_btn.setText("📊 按时间")
            self.reorder_by_time()

    def reorder_by_count(self):
        """按使用频率降序排列"""
        items = [self.list_widget.takeItem(0) for _ in range(self.list_widget.count())]

        def count_key(it):
            if not it.text():
                return 0
            text = it.text().split('  (已使用')[0]
            return self.text_count.get(text, 0)

        items.sort(key=count_key, reverse=True)
        for item in items:
            self.list_widget.addItem(item)

    def reorder_by_time(self):
        """按时间倒序排列（最新的在前）"""
        items = [self.list_widget.takeItem(0) for _ in range(self.list_widget.count())]
        items.reverse()
        for item in items:
            self.list_widget.addItem(item)

    def show_context_menu(self, pos):
        """显示右键菜单"""
        item = self.list_widget.itemAt(pos)
        if not item:
            return

        menu = QMenu(self)
        copy_action = QAction("📋 复制", self)
        copy_action.triggered.connect(lambda: self.copy_back(item))
        menu.addAction(copy_action)
        menu.addSeparator()
        delete_action = QAction("🗑️ 删除", self)
        delete_action.triggered.connect(lambda: self.delete_item(item))
        menu.addAction(delete_action)
        menu.exec(self.list_widget.mapToGlobal(pos))

    def delete_item(self, item):
        """删除指定项"""
        text = item.text().split('  (已使用')[0]
        preview = text[:50] + ("..." if len(text) > 50 else "")
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除以下内容吗？\n\n"{preview}"',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            row = self.list_widget.row(item)
            self.list_widget.takeItem(row)
            if text in self.text_count:
                del self.text_count[text]
            self.save_data()

    def closeEvent(self, event):
        """窗口关闭事件，保存数据"""
        self.save_data()
        event.accept()

    def open_snippet_dialog(self):
        """打开片段库对话框"""
        dialog = SnippetDialog(self.snippets, self)
        if dialog.exec():
            self.snippets = dialog.get_snippets()
            self.save_data()

    def keyPressEvent(self, event):
        """捕获快捷键"""
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_S:
            self.open_snippet_dialog()
        else:
            super().keyPressEvent(event)


class SnippetDialog(QDialog):
    """片段库管理对话框"""

    def __init__(self, snippets, parent=None):
        super().__init__(parent)
        self.snippets = [dict(s) for s in snippets]
        self.current_index = -1
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("📝 片段库")
        self.setMinimumSize(600, 450)

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 上部分：片段列表
        list_label = QLabel("已保存的片段")
        list_label.setStyleSheet("font-weight: bold; color: #333;")
        layout.addWidget(list_label)

        self.snippet_list = QListWidget()
        self.snippet_list.currentRowChanged.connect(self.on_snippet_selected)
        for sn in self.snippets:
            cat = sn.get("category", "默认")
            self.snippet_list.addItem(f"[{cat}] {sn['name']}")
        layout.addWidget(self.snippet_list)

        # 下部分：编辑区
        edit_layout = QHBoxLayout()

        left = QVBoxLayout()
        # 名称
        name_label = QLabel("名称:")
        name_label.setStyleSheet("color: #555;")
        left.addWidget(name_label)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("片段名称")
        self.name_input.setFixedHeight(35)
        left.addWidget(self.name_input)

        # 分类
        cat_label = QLabel("分类:")
        cat_label.setStyleSheet("color: #555;")
        left.addWidget(cat_label)
        self.cat_input = QLineEdit()
        self.cat_input.setPlaceholderText("如：调试、通用")
        self.cat_input.setFixedHeight(35)
        left.addWidget(self.cat_input)

        edit_layout.addLayout(left)

        right = QVBoxLayout()
        # 内容
        content_label = QLabel("内容:")
        content_label.setStyleSheet("color: #555;")
        right.addWidget(content_label)
        self.content_input = QTextEdit()
        self.content_input.setMinimumHeight(150)
        right.addWidget(self.content_input)

        edit_layout.addLayout(right)
        layout.addLayout(edit_layout)

        # 操作按钮
        btn_layout = QHBoxLayout()
        self.use_btn = QPushButton("✅ 使用")
        self.use_btn.setFixedHeight(35)
        self.use_btn.clicked.connect(self.use_snippet)
        self.use_btn.setStyleSheet("background-color: #27ae60; color: white;")
        btn_layout.addWidget(self.use_btn)

        self.add_btn = QPushButton("➕ 新增")
        self.add_btn.setFixedHeight(35)
        self.add_btn.clicked.connect(self.add_snippet)
        btn_layout.addWidget(self.add_btn)

        self.edit_btn = QPushButton("✏️ 编辑")
        self.edit_btn.setFixedHeight(35)
        self.edit_btn.clicked.connect(self.edit_snippet)
        btn_layout.addWidget(self.edit_btn)

        self.del_btn = QPushButton("🗑️ 删除")
        self.del_btn.setFixedHeight(35)
        self.del_btn.clicked.connect(self.delete_snippet)
        btn_layout.addWidget(self.del_btn)

        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.apply_styles()

    def apply_styles(self):
        self.setStyleSheet("""
            QWidget { background-color: #f5f5f5; font-family: "Segoe UI", "Microsoft YaHei", sans-serif; }
            QPushButton { background-color: #4a90d9; color: white; border: none; border-radius: 5px; padding: 8px 16px; font-size: 13px; }
            QPushButton:hover { background-color: #357abd; }
            QLineEdit { background-color: white; border: 1px solid #ddd; border-radius: 5px; padding: 5px; font-size: 13px; }
            QTextEdit { background-color: white; border: 1px solid #ddd; border-radius: 5px; padding: 5px; font-size: 13px; }
            QListWidget { background-color: white; border: 1px solid #ddd; border-radius: 8px; outline: none; }
            QListWidget::item { padding: 8px; border-radius: 4px; }
            QListWidget::item:hover { background-color: #e8f4fd; }
            QListWidget::item:selected { background-color: #b3d9ff; }
            QLabel { color: #555; }
        """)

    def on_snippet_selected(self, row):
        if row < 0 or row >= len(self.snippets):
            return
        sn = self.snippets[row]
        self.name_input.setText(sn['name'])
        self.cat_input.setText(sn.get('category', '默认'))
        self.content_input.setText(sn['content'])
        self.current_index = row

    def add_snippet(self):
        name = self.name_input.text().strip()
        content = self.content_input.toPlainText().strip()
        category = self.cat_input.text().strip() or "默认"
        if not name or not content:
            QMessageBox.warning(self, "提示", "名称和内容不能为空")
            return
        self.snippets.append({"name": name, "content": content, "category": category})
        self.snippet_list.addItem(f"[{category}] {name}")
        self.snippet_list.setCurrentRow(len(self.snippets) - 1)
        self.clear_form()
        QMessageBox.information(self, "成功", "片段已添加")

    def edit_snippet(self):
        if self.current_index < 0:
            QMessageBox.warning(self, "提示", "请先选择一个片段")
            return
        name = self.name_input.text().strip()
        content = self.content_input.toPlainText().strip()
        category = self.cat_input.text().strip() or "默认"
        if not name or not content:
            QMessageBox.warning(self, "提示", "名称和内容不能为空")
            return
        old_text = self.snippet_list.item(self.current_index).text()
        self.snippets[self.current_index] = {"name": name, "content": content, "category": category}
        self.snippet_list.takeItem(self.current_index)
        self.snippet_list.insertItem(self.current_index, f"[{category}] {name}")
        self.snippet_list.setCurrentRow(self.current_index)
        QMessageBox.information(self, "成功", "片段已更新")

    def delete_snippet(self):
        if self.current_index < 0:
            QMessageBox.warning(self, "提示", "请先选择一个片段")
            return
        row = self.current_index
        sn_name = self.snippets[row]["name"]
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除片段 \'{sn_name}\' 吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.snippet_list.takeItem(row)
            self.snippets.pop(row)
            self.current_index = -1
            self.clear_form()

    def use_snippet(self):
        if self.current_index < 0:
            QMessageBox.warning(self, "提示", "请先选择一个片段")
            return
        content = self.snippets[self.current_index]['content']
        pyperclip.copy(content)
        self.accept()

    def clear_form(self):
        self.name_input.clear()
        self.cat_input.clear()
        self.content_input.clear()
        self.current_index = -1

    def get_snippets(self):
        return self.snippets


if __name__ == '__main__':
    app = QApplication(sys.argv)
    # 设置全局样式
    app.setStyle("Fusion")
    ex = ClipboardApp()
    ex.show()
    sys.exit(app.exec())
