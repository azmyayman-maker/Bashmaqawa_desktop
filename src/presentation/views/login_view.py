from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, 
                               QFrame, QGraphicsDropShadowEffect)
from PySide6.QtCore import Qt, Signal

class LoginView(QWidget):
    login_successful = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        # Glass Card
        card = QFrame()
        card.setProperty("class", "card")
        card.setFixedSize(400, 500)
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(20)
        card_layout.setContentsMargins(40, 40, 40, 40)
        
        # Shadow
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setColor(Qt.black)
        shadow.setOffset(0, 10)
        card.setGraphicsEffect(shadow)
        
        # Logo/Title
        title = QLabel("بشمقاول")
        title.setStyleSheet("font-size: 36px; font-weight: bold; color: #3b82f6; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)
        
        subtitle = QLabel("نظتك المستقبلية لإدارة المقاولات")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 14px; margin-bottom: 20px;")
        subtitle.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(subtitle)
        
        # Inputs
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("اسم المستخدم")
        self.user_input.setMinimumHeight(45)
        card_layout.addWidget(self.user_input)
        
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("كلمة المرور")
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setMinimumHeight(45)
        card_layout.addWidget(self.pass_input)
        
        card_layout.addStretch()
        
        # Button
        login_btn = QPushButton("تسجيل الدخول")
        login_btn.setProperty("class", "primary-btn")
        login_btn.setMinimumHeight(50)
        login_btn.setCursor(Qt.PointingHandCursor)
        login_btn.clicked.connect(self.handle_login)
        card_layout.addWidget(login_btn)
        
        layout.addWidget(card)

    def handle_login(self):
        # Mock login logic
        if self.user_input.text() and self.pass_input.text():
            self.login_successful.emit()
