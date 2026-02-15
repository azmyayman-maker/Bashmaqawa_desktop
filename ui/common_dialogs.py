
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QDateEdit, 
                               QPushButton, QMessageBox, QComboBox, QFormLayout)
from PySide6.QtCore import Qt, QDate
from utils.translation import tr


class DateRangeDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("تحديد الفترة الزمنية للتقرير")
        self.resize(300, 200)
        self.setLayoutDirection(Qt.RightToLeft)
        
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        layout.addWidget(QLabel("من تاريخ:"))
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate().addMonths(-1))
        layout.addWidget(self.start_date)
        
        layout.addWidget(QLabel("إلى تاريخ:"))
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate())
        layout.addWidget(self.end_date)
        
        btn = QPushButton("تصدير PDF")
        btn.setStyleSheet("background-color: #3B82F6; color: white; padding: 8px; border-radius: 6px; font-weight: bold;")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)
        
    def get_dates(self):
        return self.start_date.date().toString("yyyy-MM-dd"), self.end_date.date().toString("yyyy-MM-dd")


class DailyLogsDialog(QDialog):
    """Dialog for quick daily attendance/logs recording with duplicate detection."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("daily_logs_title"))
        self.resize(500, 350)
        self.setLayoutDirection(Qt.RightToLeft)
        
        # Import here to avoid circular imports
        from database.manager import DatabaseManager
        self.db = DatabaseManager()
        
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # Header
        header = QLabel(tr("daily_logs_title"))
        header.setObjectName("SectionTitle")
        header.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(header)
        
        # Form
        form = QFormLayout()
        form.setSpacing(12)
        
        # Date selection (with validation - no future dates)
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setMaximumDate(QDate.currentDate())  # Prevent future dates
        self.date_edit.dateChanged.connect(self.check_existing_record)
        
        # Worker selection
        self.worker_combo = QComboBox()
        workers = self.db.get_all_workers()
        for w in workers:
            role_map = {'Sanay3y': 'صنايعي', 'Ommal': 'عمال'}
            role_ar = role_map.get(w[2], w[2])
            self.worker_combo.addItem(f"{w[1]} ({role_ar})", w[0])
        self.worker_combo.currentIndexChanged.connect(self.check_existing_record)
        
        # Project selection
        self.project_combo = QComboBox()
        for pid, name in self.db.get_active_projects():
            self.project_combo.addItem(name, pid)
        
        # Status selection
        self.status_combo = QComboBox()
        self.status_combo.addItem("✅ حاضر", "Present")
        self.status_combo.addItem("❌ غائب", "Absent")
        self.status_combo.addItem("⏰ نصف يوم", "HalfDay")
        self.status_combo.addItem("💪 بدل إضافي (Overtime)", "Overtime")
        
        form.addRow(f"{tr('date')}:", self.date_edit)
        form.addRow(f"{tr('worker')}:", self.worker_combo)
        form.addRow(f"{tr('project')}:", self.project_combo)
        form.addRow(f"{tr('status')}:", self.status_combo)
        
        layout.addLayout(form)
        
        # Warning label for duplicates
        self.warning_label = QLabel()
        self.warning_label.setStyleSheet("color: #F59E0B; font-weight: bold; padding: 8px; background-color: rgba(245, 158, 11, 0.1); border-radius: 4px;")
        self.warning_label.setWordWrap(True)
        self.warning_label.setVisible(False)
        layout.addWidget(self.warning_label)
        
        layout.addStretch()
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_cancel = QPushButton(tr("close"))
        btn_cancel.setObjectName("BtnSecondary")
        btn_cancel.clicked.connect(self.reject)
        
        self.btn_save = QPushButton(tr("save"))
        self.btn_save.setObjectName("BtnSuccess")
        self.btn_save.clicked.connect(self.save_log)
        
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(self.btn_save)
        layout.addLayout(btn_layout)
        
        # Initial check
        self.check_existing_record()
    
    def check_existing_record(self):
        """Check if attendance record already exists for selected worker/date."""
        worker_id = self.worker_combo.currentData()
        log_date = self.date_edit.date().toString("yyyy-MM-dd")
        
        if not worker_id:
            return
        
        existing = self.db.check_attendance_exists(worker_id, log_date)
        
        if existing:
            status_map = {'Present': 'حاضر', 'Absent': 'غائب', 'HalfDay': 'نصف يوم', 'Overtime': 'بدل إضافي'}
            current_status = status_map.get(existing[1], existing[1])
            self.warning_label.setText(f"⚠️ {tr('duplicate_record_warning')}: {current_status}")
            self.warning_label.setVisible(True)
            self.btn_save.setText(tr("update_record"))
        else:
            self.warning_label.setVisible(False)
            self.btn_save.setText(tr("save"))
    
    def save_log(self):
        """Save the daily log entry with error handling."""
        worker_id = self.worker_combo.currentData()
        project_id = self.project_combo.currentData()
        log_date = self.date_edit.date().toString("yyyy-MM-dd")
        status = self.status_combo.currentData()
        
        if not worker_id or not project_id:
            QMessageBox.warning(self, tr("warning"), tr("select_worker_project"))
            return
        
        try:
            self.db.record_attendance(worker_id, project_id, log_date, status)
            QMessageBox.information(self, tr("success"), tr("attendance_recorded"))
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), f"{tr('error')}: {e}")
