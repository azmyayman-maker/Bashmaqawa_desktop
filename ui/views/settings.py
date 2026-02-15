import sys
import shutil
import os
from datetime import datetime
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox,
                               QMessageBox, QFrame, QHBoxLayout, QLineEdit, QFileDialog, 
                               QCheckBox, QApplication, QTabWidget, QFormLayout, QSpinBox,
                               QScrollArea)
from PySide6.QtCore import Qt
from database.schema import init_db, DB_NAME
from config import load_config, save_config
from ui.theme import get_qss, LIGHT_THEME, DARK_THEME
from auth import update_credentials
from utils.translation import tr


class SettingsView(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        
        # --- Header ---
        header = QHBoxLayout()
        title = QLabel(tr("settings_title"))
        title.setObjectName("PageTitle")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)
        
        # --- Tab Widget ---
        self.tabs = QTabWidget()
        
        # Tab 1: General (عام)
        general_tab = self.create_general_tab()
        self.tabs.addTab(general_tab, tr("tab_general"))
        
        # Tab 2: Database (قاعدة البيانات)
        database_tab = self.create_database_tab()
        self.tabs.addTab(database_tab, tr("tab_database"))
        
        # Tab 3: Appearance (المظهر)
        appearance_tab = self.create_appearance_tab()
        self.tabs.addTab(appearance_tab, tr("tab_appearance"))
        
        # Tab 4: Account (الحساب)
        account_tab = self.create_account_tab()
        self.tabs.addTab(account_tab, tr("tab_account"))
        
        layout.addWidget(self.tabs)
        
        # --- Save Button (Fixed at Bottom Right) ---
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_save = QPushButton(tr("save_settings"))
        self.btn_save.setObjectName("BtnSuccess")
        self.btn_save.setMinimumWidth(180)
        self.btn_save.clicked.connect(self.save_all_settings)
        btn_layout.addWidget(self.btn_save)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)
    
    def create_general_tab(self):
        """General settings tab: Company info, defaults."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Section: Company Info
        section_title = QLabel(tr("company_info"))
        section_title.setObjectName("SectionTitle")
        layout.addWidget(section_title)
        
        form = QFormLayout()
        form.setSpacing(12)
        
        self.txt_company_name = QLineEdit()
        self.txt_company_name.setText(self.cfg.get("company_name", "بشمقاول للمقاولات"))
        
        self.txt_owner_name = QLineEdit()
        self.txt_owner_name.setText(self.cfg.get("owner_name", ""))
        
        form.addRow(f"{tr('company_name')}:", self.txt_company_name)
        form.addRow(f"{tr('owner_name')}:", self.txt_owner_name)
        
        layout.addLayout(form)
        
        # Section: Defaults
        layout.addSpacing(20)
        defaults_title = QLabel(tr("default_settings"))
        defaults_title.setObjectName("SectionTitle")
        layout.addWidget(defaults_title)
        
        defaults_form = QFormLayout()
        defaults_form.setSpacing(12)
        
        self.spin_default_rate = QSpinBox()
        self.spin_default_rate.setRange(0, 10000)
        self.spin_default_rate.setValue(self.cfg.get("default_daily_rate", 500))
        self.spin_default_rate.setSuffix(" ج.م")
        
        defaults_form.addRow(f"{tr('default_daily_rate')}:", self.spin_default_rate)
        
        layout.addLayout(defaults_form)
        layout.addStretch()
        
        return widget
    
    def create_database_tab(self):
        """Database management tab: Backup, restore, reset."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Section: Backup & Restore
        section_title = QLabel(tr("backup_restore"))
        section_title.setObjectName("SectionTitle")
        layout.addWidget(section_title)
        
        hint = QLabel(tr("backup_hint"))
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)
        
        btn_backup = QPushButton(f"💾 {tr('backup_now')}")
        btn_backup.setObjectName("BtnSuccess")
        btn_backup.clicked.connect(self.backup_db)
        
        btn_restore = QPushButton(f"📥 {tr('restore_backup')}")
        btn_restore.setObjectName("BtnWarning")
        btn_restore.clicked.connect(self.restore_db)
        
        btn_layout.addWidget(btn_backup)
        btn_layout.addWidget(btn_restore)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        # Separator
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("Separator")
        layout.addSpacing(20)
        layout.addWidget(line)
        layout.addSpacing(20)
        
        # Section: Danger Zone
        danger_title = QLabel(tr("danger_zone"))
        danger_title.setStyleSheet("color: #DC2626; font-weight: bold; font-size: 16px;")
        layout.addWidget(danger_title)
        
        danger_hint = QLabel(tr("reset_warning"))
        danger_hint.setStyleSheet("color: #DC2626;")
        danger_hint.setWordWrap(True)
        layout.addWidget(danger_hint)
        
        btn_reset = QPushButton(f"⚠️ {tr('factory_reset')}")
        btn_reset.setObjectName("BtnDanger")
        btn_reset.clicked.connect(self.reset_db)
        layout.addWidget(btn_reset)
        
        layout.addStretch()
        return widget
    
    def create_appearance_tab(self):
        """Appearance tab: Theme, font size."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Section: Theme
        section_title = QLabel(tr("theme_settings"))
        section_title.setObjectName("SectionTitle")
        layout.addWidget(section_title)
        
        self.chk_dark = QCheckBox(tr("enable_dark_mode"))
        self.chk_dark.setChecked(self.cfg.get("theme") == "dark")
        self.chk_dark.toggled.connect(self.toggle_theme)
        layout.addWidget(self.chk_dark)
        
        layout.addSpacing(20)
        
        # Section: Language
        lang_title = QLabel(tr("language_settings"))
        lang_title.setObjectName("SectionTitle")
        layout.addWidget(lang_title)
        
        form = QFormLayout()
        
        self.cmb_lang = QComboBox()
        self.cmb_lang.addItem("العربية", "ar")
        self.cmb_lang.addItem("English", "en")
        
        curr_lang = self.cfg.get("language", "ar")
        self.cmb_lang.setCurrentIndex(1 if curr_lang == "en" else 0)
        self.cmb_lang.currentIndexChanged.connect(self.change_language)
        
        form.addRow(f"{tr('select_language')}:", self.cmb_lang)
        layout.addLayout(form)
        
        # Restart Notice
        notice = QLabel(tr("restart_hint"))
        notice.setObjectName("Hint")
        notice.setStyleSheet("margin-top: 10px; color: #F59E0B;")
        layout.addWidget(notice)
        
        layout.addStretch()
        return widget
    
    def create_account_tab(self):
        """Account tab: Password change, user management."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Section: Credentials
        section_title = QLabel(tr("login_credentials"))
        section_title.setObjectName("SectionTitle")
        layout.addWidget(section_title)
        
        form = QFormLayout()
        form.setSpacing(12)
        
        self.txt_user = QLineEdit()
        self.txt_user.setText(self.cfg.get("username", ""))
        
        self.txt_pass = QLineEdit()
        self.txt_pass.setEchoMode(QLineEdit.Password)
        self.txt_pass.setText(self.cfg.get("password", ""))
        
        self.txt_pass_confirm = QLineEdit()
        self.txt_pass_confirm.setEchoMode(QLineEdit.Password)
        self.txt_pass_confirm.setPlaceholderText(tr("confirm_password_hint"))
        
        form.addRow(f"{tr('username')}:", self.txt_user)
        form.addRow(f"{tr('password')}:", self.txt_pass)
        form.addRow(f"{tr('confirm_password')}:", self.txt_pass_confirm)
        
        layout.addLayout(form)
        
        btn_update = QPushButton(tr("update_credentials"))
        btn_update.setObjectName("BtnPrimary")
        btn_update.clicked.connect(self.save_credentials)
        layout.addWidget(btn_update)
        
        layout.addStretch()
        return widget
    
    # --- Actions ---
    
    def save_all_settings(self):
        """Save all general settings."""
        self.cfg["company_name"] = self.txt_company_name.text()
        self.cfg["owner_name"] = self.txt_owner_name.text()
        self.cfg["default_daily_rate"] = self.spin_default_rate.value()
        
        save_config(self.cfg)
        QMessageBox.information(self, tr("success"), tr("settings_saved"))
    
    def toggle_theme(self, checked):
        theme_val = "dark" if checked else "light"
        
        self.cfg["theme"] = theme_val
        save_config(self.cfg)
        
        app = QApplication.instance()
        if app:
            app.setStyleSheet(get_qss(checked))
    
    def change_language(self, index):
        code = self.cmb_lang.itemData(index)
        if self.cfg.get("language") == code:
            return
            
        self.cfg["language"] = code
        save_config(self.cfg)
        
        # Ask user if they want to restart now
        reply = QMessageBox.question(
            self, 
            tr("restart_required"), 
            tr("restart_required") + "\n\n" + "هل تريد إعادة تشغيل البرنامج الآن؟",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.restart_application()
    
    def save_credentials(self):
        user = self.txt_user.text()
        pwd = self.txt_pass.text()
        pwd_confirm = self.txt_pass_confirm.text()
        
        if not user or not pwd:
            QMessageBox.warning(self, tr("error"), tr("fields_required"))
            return
        
        if pwd != pwd_confirm:
            QMessageBox.warning(self, tr("error"), tr("password_mismatch"))
            return
            
        update_credentials(user, pwd)
        QMessageBox.information(self, tr("success"), tr("credentials_updated"))
    
    def backup_db(self):
        if not os.path.exists(DB_NAME):
            QMessageBox.warning(self, tr("warning"), tr("no_database"))
            return

        date_str = datetime.now().strftime("%Y-%m-%d_%H-%M")
        default_name = f"bashmaqawal_backup_{date_str}.db"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, tr("save_backup"), default_name, "SQLite Database (*.db)"
        )
        
        if file_path:
            try:
                shutil.copy2(DB_NAME, file_path)
                QMessageBox.information(self, tr("success"), f"{tr('backup_success')}\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, tr("error"), f"{tr('backup_failed')}: {e}")

    def restore_db(self):
        reply = QMessageBox.question(
            self, tr("confirm"), tr("restore_confirm"),
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            file_path, _ = QFileDialog.getOpenFileName(
                self, tr("select_backup"), "", "SQLite Database (*.db)"
            )
            if file_path:
                try:
                    if os.path.getsize(file_path) == 0:
                        raise Exception(tr("empty_file"))
                        
                    shutil.copy2(file_path, DB_NAME)
                    QMessageBox.information(self, tr("success"), tr("restore_success"))
                except Exception as e:
                    QMessageBox.critical(self, tr("error"), f"{tr('restore_failed')}: {e}")
    
    def reset_db(self):
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Warning)
        msg.setText(tr("reset_confirm_title"))
        msg.setInformativeText(tr("reset_confirm_text"))
        msg.setWindowTitle(tr("danger_zone"))
        msg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        
        if msg.exec() == QMessageBox.Yes:
            try:
                if os.path.exists(DB_NAME):
                    os.remove(DB_NAME)
                init_db()
                QMessageBox.information(self, tr("success"), tr("reset_success"))
            except Exception as e:
                QMessageBox.critical(self, tr("error"), f"{tr('reset_failed')}: {e}")
    
    def restart_application(self):
        """Restart the application to apply language changes."""
        import subprocess
        
        # Get the current Python executable and script
        python_exe = sys.executable
        script_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "main.py")
        
        # Start a new instance of the application
        subprocess.Popen([python_exe, script_path])
        
        # Quit the current application
        QApplication.instance().quit()
