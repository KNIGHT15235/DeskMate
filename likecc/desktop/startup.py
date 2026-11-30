"""A frozen app never derives its workspace from a shortcut's current folder."""
from pathlib import Path
import logging

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLineEdit,
                              QPushButton, QFileDialog)

from .controller import DesktopOptions
from .paths import workspace_path
from .theme import apply_theme
from .widgets import text_label


class WorkspaceDialog(QDialog):
    def __init__(self, preferences, parent=None):
        super().__init__(parent)
        self.preferences = preferences
        self.choice = None
        self.setWindowTitle("DeskMate（桌伴）· 选择工作区")
        self.resize(620, 300)
        apply_theme(self)
        layout = QVBoxLayout(self)
        layout.addWidget(text_label("欢迎使用 DeskMate", "heading"))
        layout.addWidget(text_label("选择一个文件夹，保存你的对话、任务、记忆和成果。程序文件与个人资料分开存放。"))
        recent = preferences.recent()
        documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        suggested = Path(documents or Path.home()) / "DeskMate Workspace"
        self.path = QLineEdit(recent or str(suggested))
        self.path.setPlaceholderText("工作区完整路径")
        layout.addWidget(text_label("最近使用的工作区" if recent else "建议的新工作区"))
        layout.addWidget(self.path)
        row = QHBoxLayout()
        self.browse = QPushButton("选择已有文件夹…")
        self.create = QPushButton("创建并打开")
        self.open = QPushButton("打开工作区")
        self.open.setProperty("primary", True)
        for button in (self.browse, self.create, self.open):
            row.addWidget(button)
        layout.addLayout(row)
        self.notice = text_label("尚未配置模型也可以打开设置查看引导，或先试用离线演示。")
        layout.addWidget(self.notice)
        self.demo = QPushButton("离线演示（不连接模型）")
        layout.addWidget(self.demo)
        self.browse.clicked.connect(self.choose_directory)
        self.open.clicked.connect(lambda: self.select(False))
        self.create.clicked.connect(lambda: self.select(True))
        self.demo.clicked.connect(self.select_demo)

    def choose_directory(self):
        selected = QFileDialog.getExistingDirectory(self, "选择 DeskMate 工作区", self.path.text())
        if selected:
            self.path.setText(selected)

    def select(self, create):
        try:
            path = workspace_path(self.path.text().strip(), must_exist=not create)
            if create:
                path.mkdir(parents=True, exist_ok=True)
        except (OSError, ValueError, RuntimeError):
            self.notice.setText("无法打开该位置。请选择可写的个人文件夹，避免系统和程序目录。")
            return
        try:
            self.preferences.remember(str(path))
        except (OSError, ValueError, RuntimeError):
            logging.getLogger(__name__).warning("Recent workspace preference could not be saved")
        self.choice = DesktopOptions(work_dir=str(path))
        self.accept()

    def select_demo(self):
        self.choice = DesktopOptions(demo=True)
        self.accept()


def choose_workspace(preferences):
    dialog = WorkspaceDialog(preferences)
    dialog.exec()
    return dialog.choice
