from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QPushButton, QTextEdit, QLineEdit, QSplitter, 
                               QListWidget, QFrame, QTabWidget, QScrollArea)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from src.presentation.viewmodels.ai_viewmodel import AIViewModel

class AIView(QWidget):
    def __init__(self):
        super().__init__()
        self.view_model = AIViewModel()
        self.setup_ui()
        self.setup_connections()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header = QLabel("مركز الذكاء الاصطناعي")
        header.setStyleSheet("font-size: 24px; font-weight: bold; color: white; margin-bottom: 20px;")
        layout.addWidget(header)
        
        # Tabs
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_chat_tab(), "🤖 المساعد الذكي")
        self.tabs.addTab(self.create_vision_tab(), "👁️ مراقبة السلامة")
        layout.addWidget(self.tabs)

    def create_chat_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Chat History
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setStyleSheet("background-color: rgba(30, 41, 59, 0.5); color: white; border-radius: 8px; padding: 10px;")
        layout.addWidget(self.chat_history)
        
        # Input Area
        input_layout = QHBoxLayout()
        self.msg_input = QLineEdit()
        self.msg_input.setPlaceholderText("اكتب سؤالك هنا... (مثال: ما هي شروط العقد؟)")
        self.msg_input.returnPressed.connect(self.handle_send)
        input_layout.addWidget(self.msg_input)
        
        send_btn = QPushButton("إرسال")
        send_btn.setProperty("class", "primary-btn")
        send_btn.clicked.connect(self.handle_send)
        input_layout.addWidget(send_btn)
        
        layout.addLayout(input_layout)
        return tab

    def create_vision_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Controls
        controls = QHBoxLayout()
        self.toggle_cam_btn = QPushButton("تشغيل الكاميرا")
        self.toggle_cam_btn.setCheckable(True)
        self.toggle_cam_btn.setProperty("class", "primary-btn")
        self.toggle_cam_btn.clicked.connect(self.view_model.toggle_camera)
        controls.addWidget(self.toggle_cam_btn)
        controls.addStretch()
        layout.addLayout(controls)
        
        # Video Feed
        self.video_label = QLabel("Camera Feed Offline")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet("background-color: black; color: gray; border-radius: 8px;")
        self.video_label.setMinimumHeight(400)
        layout.addWidget(self.video_label)
        
        # Alerts Log
        self.alerts_log = QListWidget()
        self.alerts_log.setStyleSheet("background-color: rgba(30, 41, 59, 0.5); color: #ef4444; max-height: 150px;")
        layout.addWidget(self.alerts_log)
        
        return tab

    def setup_connections(self):
        # Chat
        self.view_model.message_received.connect(self.append_message)
        self.view_model.state_changed.connect(self.on_state_changed)
        
        # Vision
        self.view_model.frame_updated.connect(self.update_video_feed)
        self.view_model.violation_alert.connect(self.log_alert)

    def handle_send(self):
        text = self.msg_input.text()
        if text:
            self.view_model.send_message(text)
            self.msg_input.clear()

    def append_message(self, sender, text):
        color = "#3b82f6" if sender == "Me" else "#10b981"
        align = "right" if sender == "Me" else "left"
        html = f'<div style="color:{color}; font-weight:bold;">{sender}:</div><div style="margin-bottom:10px;">{text}</div>'
        self.chat_history.append(html)

    def update_video_feed(self, pixmap):
        self.video_label.setPixmap(pixmap.scaled(self.video_label.size(), Qt.KeepAspectRatio))

    def log_alert(self, msg):
        self.alerts_log.addItem(msg)
        self.alerts_log.scrollToBottom()
        
    def on_state_changed(self, prop, value):
        if prop == "is_busy":
            self.msg_input.setEnabled(not value)
        elif prop == "is_vision_active":
            self.toggle_cam_btn.setText("إيقاف الكاميرا" if value else "تشغيل الكاميرا")
