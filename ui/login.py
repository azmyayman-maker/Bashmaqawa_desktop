
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFrame, QMessageBox)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from auth import verify_credentials
from utils.translation import tr

class LoginWindow(QWidget):
    login_successful = Signal() # Signal to notify Main to start

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{tr('login_title') if tr('login_title') != 'login_title' else 'Login'} - {tr('app_name')}")
        self.resize(400, 500)
        # self.setLayoutDirection(Qt.RightToLeft)
        
        # Center the window (logic handled better in main but simple center here)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # Logo / Title
        title_lbl = QLabel(f"{tr('app_name')} 🏗️")
        title_lbl.setAlignment(Qt.AlignCenter)
        title_lbl.setStyleSheet("font-size: 32px; font-weight: bold; color: #0F2C59; margin-bottom: 20px;")
        layout.addWidget(title_lbl)
        
        container = QFrame()
        container.setObjectName("Card") # Will use theme style
        c_layout = QVBoxLayout(container)
        c_layout.setContentsMargins(20, 30, 20, 30)
        c_layout.setSpacing(15)
        
        lbl_inst = QLabel(tr("welcome_login_msg") if tr("welcome_login_msg")!= "welcome_login_msg" else "Welcome, please login")
        lbl_inst.setAlignment(Qt.AlignCenter)
        lbl_inst.setStyleSheet("color: #64748B; font-size: 14px;")
        c_layout.addWidget(lbl_inst)
        
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText(tr("username") if tr("username")!="username" else "Username")
        c_layout.addWidget(self.user_input)
        
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText(tr("password") if tr("password")!="password" else "Password")
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.returnPressed.connect(self.check_login)
        c_layout.addWidget(self.pass_input)
        
        layout.addWidget(container)
        
        btn_login = QPushButton(tr("login_btn") if tr("login_btn")!="login_btn" else "Login")
        btn_login.setObjectName("BtnPrimary") # Use Theme Style
        # btn_login.setStyleSheet("background-color: #3B82F6; color: white; padding: 12px; border-radius: 8px; font-weight: bold; font-size: 16px;")
        btn_login.clicked.connect(self.check_login)
        layout.addWidget(btn_login)
        
        # Mock Creds Hint
        hint = QLabel("hint: admin / 1234")
        hint.setStyleSheet("color: #CBD5E1; font-size: 10px;")
        hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint)
        
        layout.addStretch()
        self.setLayout(layout)
        
    def check_login(self):
        u = self.user_input.text()
        p = self.pass_input.text()
        
        if verify_credentials(u, p):
            self.login_successful.emit()
            self.close()
        else:
            QMessageBox.critical(self, tr("error"), tr("login_error") if tr("login_error")!="login_error" else "Invalid username or password")
            self.pass_input.clear()
