"""
Interactive Calendar View for Bashmaqawal ERP.
Displays attendance logs with a beautifully styled QCalendarWidget, editable details,
Hijri calendar support, and PDF export functionality.
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QPushButton, QCalendarWidget, QDialog,
                               QTableWidget, QTableWidgetItem, QHeaderView,
                               QScrollArea, QAbstractItemView, QComboBox, QMessageBox,
                               QCheckBox, QListWidget, QListWidgetItem, QFileDialog,
                               QGridLayout, QSizePolicy)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QTextCharFormat, QColor, QBrush, QFont
from database.manager import DatabaseManager
from database.schema import get_connection
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from utils.translation import tr
from utils.pdf_generator import PDFReportGenerator
from PySide6.QtCore import QLocale

# Hijri calendar support - DISABLED (Gregorian only per user request)
# try:
#     from hijri_converter import Gregorian
#     HIJRI_AVAILABLE = True
# except ImportError:
#     HIJRI_AVAILABLE = False
HIJRI_AVAILABLE = False


class AddAttendanceDialog(QDialog):
    """Dialog for adding attendance records for multiple workers."""
    
    def __init__(self, date: QDate, parent=None):
        super().__init__(parent)
        self.date = date
        self.date_str = date.toString("yyyy-MM-dd")
        self.parent_view = parent
        
        self.setWindowTitle(f"{tr('add_attendance')} - {date.toString('yyyy/MM/dd')}")
        self.resize(600, 500)
        self.setLayoutDirection(Qt.RightToLeft)
        
        # Get theme
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.t = DARK_THEME if self.is_dark else LIGHT_THEME
        
        self.db = DatabaseManager()
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Header
        header = QLabel(f"📅 {tr('add_attendance')} - {self.date.toString('yyyy/MM/dd')}")
        header.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {self.t['PRIMARY']};")
        layout.addWidget(header)
        
        # Project Selection
        project_frame = QFrame()
        project_layout = QHBoxLayout(project_frame)
        project_layout.setContentsMargins(0, 0, 0, 0)
        
        project_label = QLabel(f"{tr('project')}:")
        project_label.setStyleSheet(f"font-weight: bold; color: {self.t['TEXT_PRIMARY']};")
        self.project_combo = QComboBox()
        self.project_combo.setStyleSheet(f"background-color: {self.t['BG_CARD']}; color: {self.t['TEXT_PRIMARY']}; padding: 8px; border-radius: 6px;")
        
        project_layout.addWidget(project_label)
        project_layout.addWidget(self.project_combo, 1)
        layout.addWidget(project_frame)
        
        # Status Selection
        status_frame = QFrame()
        status_layout = QHBoxLayout(status_frame)
        status_layout.setContentsMargins(0, 0, 0, 0)
        
        status_label = QLabel(f"{tr('status')}:")
        status_label.setStyleSheet(f"font-weight: bold; color: {self.t['TEXT_PRIMARY']};")
        self.status_combo = QComboBox()
        self.status_combo.setStyleSheet(f"background-color: {self.t['BG_CARD']}; color: {self.t['TEXT_PRIMARY']}; padding: 8px; border-radius: 6px;")
        
        self.status_options = [
            ("Present", "✅ حاضر"),
            ("Absent", "❌ غائب"),
            ("HalfDay", "⏰ نصف يوم"),
            ("Overtime", "💪 إضافي")
        ]
        for key, display in self.status_options:
            self.status_combo.addItem(display, key)
        
        status_layout.addWidget(status_label)
        status_layout.addWidget(self.status_combo, 1)
        layout.addWidget(status_frame)
        
        # Quick Actions
        quick_frame = QFrame()
        quick_layout = QHBoxLayout(quick_frame)
        quick_layout.setContentsMargins(0, 0, 0, 0)
        
        btn_select_all = QPushButton(tr("select_all"))
        btn_select_all.setStyleSheet(f"background-color: {self.t['SUCCESS']}; color: white; border-radius: 6px; padding: 6px 12px;")
        btn_select_all.clicked.connect(self.select_all_workers)
        
        btn_deselect_all = QPushButton(tr("deselect_all"))
        btn_deselect_all.setStyleSheet(f"background-color: {self.t['DANGER']}; color: white; border-radius: 6px; padding: 6px 12px;")
        btn_deselect_all.clicked.connect(self.deselect_all_workers)
        
        quick_layout.addWidget(btn_select_all)
        quick_layout.addWidget(btn_deselect_all)
        quick_layout.addStretch()
        layout.addWidget(quick_frame)
        
        # Workers List
        workers_label = QLabel(f"{tr('select_workers')}:")
        workers_label.setStyleSheet(f"font-weight: bold; color: {self.t['TEXT_PRIMARY']};")
        layout.addWidget(workers_label)
        
        self.workers_list = QListWidget()
        self.workers_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {self.t['BG_CARD']};
                color: {self.t['TEXT_PRIMARY']};
                border: 1px solid {self.t['BORDER']};
                border-radius: 8px;
                padding: 8px;
            }}
            QListWidget::item {{
                padding: 8px;
                border-radius: 4px;
            }}
            QListWidget::item:selected {{
                background-color: {self.t['PRIMARY']};
                color: white;
            }}
        """)
        layout.addWidget(self.workers_list)
        
        # Buttons
        btn_frame = QFrame()
        btn_layout = QHBoxLayout(btn_frame)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        
        btn_save = QPushButton(f"✅ {tr('save')}")
        btn_save.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.t['PRIMARY']};
                color: white;
                border-radius: 6px;
                padding: 10px 24px;
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {self.t['PRIMARY_HOVER']};
            }}
        """)
        btn_save.clicked.connect(self.save_attendance)
        
        btn_close = QPushButton(tr("close"))
        btn_close.clicked.connect(self.reject)
        
        btn_layout.addWidget(btn_close)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        layout.addWidget(btn_frame)
    
    def load_data(self):
        # Load projects
        projects = self.db.get_active_projects()
        for p_id, p_name in projects:
            self.project_combo.addItem(p_name, p_id)
        
        # Load workers
        workers = self.db.get_all_workers()
        # Check who already has attendance
        existing = {r[1] for r in self.db.get_attendance_by_date(self.date_str)}  # worker_ids
        
        for worker in workers:
            w_id, name = worker[0], worker[1]
            item = QListWidgetItem(f"👤 {name}")
            item.setData(Qt.UserRole, w_id)
            item.setCheckState(Qt.Unchecked)
            
            # Mark if already has attendance
            if w_id in existing:
                item.setText(f"✓ {name} (مسجل)")
                item.setForeground(QColor(self.t['SUCCESS']))
            
            self.workers_list.addItem(item)
    
    def select_all_workers(self):
        for i in range(self.workers_list.count()):
            self.workers_list.item(i).setCheckState(Qt.Checked)
    
    def deselect_all_workers(self):
        for i in range(self.workers_list.count()):
            self.workers_list.item(i).setCheckState(Qt.Unchecked)
    
    def save_attendance(self):
        # Get selected workers
        selected_workers = []
        for i in range(self.workers_list.count()):
            item = self.workers_list.item(i)
            if item.checkState() == Qt.Checked:
                selected_workers.append(item.data(Qt.UserRole))
        
        if not selected_workers:
            QMessageBox.warning(self, tr("warning"), tr("select_workers"))
            return
        
        project_id = self.project_combo.currentData()
        status = self.status_combo.currentData()
        
        if not project_id:
            QMessageBox.warning(self, tr("warning"), tr("err_no_active_projects"))
            return
        
        # Build records
        records = [(w_id, project_id, self.date_str, status) for w_id in selected_workers]
        
        try:
            self.db.batch_record_attendance(records)
            QMessageBox.information(self, tr("success"), tr("batch_attendance_success"))
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), str(e))


class DayDetailsDialog(QDialog):
    """Dialog showing editable attendance details for a specific day."""
    
    def __init__(self, date: QDate, parent=None):
        super().__init__(parent)
        self.date = date
        self.date_str = date.toString("yyyy-MM-dd")
        self.parent_view = parent
        
        self.setWindowTitle(f"{tr('day_details')} - {date.toString('yyyy/MM/dd')}")
        self.resize(800, 600)
        self.setLayoutDirection(Qt.RightToLeft)
        
        # Get theme
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.t = DARK_THEME if self.is_dark else LIGHT_THEME
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Header with date (Gregorian + Hijri)
        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 {self.t.get('PRIMARY', '#3B82F6')}, 
                    stop:1 {self.t.get('SUCCESS', '#10B981')});
                border-radius: 12px;
                padding: 16px;
            }}
        """)
        header_layout = QVBoxLayout(header)
        
        # Gregorian Date
        gregorian_text = f"📅 {self.get_arabic_date()}"
        date_label = QLabel(gregorian_text)
        date_label.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")
        header_layout.addWidget(date_label)
        
        # Hijri Date
        if HIJRI_AVAILABLE:
            try:
                hijri = Gregorian(self.date.year(), self.date.month(), self.date.day()).to_hijri()
                hijri_months = {
                    1: 'محرم', 2: 'صفر', 3: 'ربيع الأول', 4: 'ربيع الآخر',
                    5: 'جمادى الأولى', 6: 'جمادى الآخرة', 7: 'رجب', 8: 'شعبان',
                    9: 'رمضان', 10: 'شوال', 11: 'ذو القعدة', 12: 'ذو الحجة'
                }
                hijri_text = f"🌙 {hijri.day} {hijri_months.get(hijri.month, '')} {hijri.year} هـ"
                hijri_label = QLabel(hijri_text)
                hijri_label.setStyleSheet("color: rgba(255,255,255,0.9); font-size: 16px;")
                header_layout.addWidget(hijri_label)
            except:
                pass
        
        # Day name
        day_name = self.get_arabic_day_name()
        day_label = QLabel(day_name)
        day_label.setStyleSheet("color: rgba(255,255,255,0.8); font-size: 14px;")
        header_layout.addWidget(day_label)
        
        layout.addWidget(header)
        
        # Action Buttons Row
        action_frame = QFrame()
        action_layout = QHBoxLayout(action_frame)
        action_layout.setContentsMargins(0, 0, 0, 0)
        
        btn_add = QPushButton(f"➕ {tr('add_attendance')}")
        btn_add.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.t['SUCCESS']};
                color: white;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #059669;
            }}
        """)
        btn_add.clicked.connect(self.open_add_dialog)
        action_layout.addWidget(btn_add)
        action_layout.addStretch()
        
        layout.addWidget(action_frame)
        
        # Attendance table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            tr("worker"), tr("status"), tr("project"), tr("seq")
        ])
        
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {self.t['BG_MAIN']};
                gridline-color: {self.t['BORDER']};
                border: 1px solid {self.t['BORDER']};
                border-radius: 8px;
            }}
            QHeaderView::section {{
                background-color: {self.t['BG_CARD']};
                color: {self.t['TEXT_PRIMARY']};
                padding: 10px;
                border: none;
                font-weight: bold;
            }}
            QTableWidget::item {{
                padding: 5px;
            }}
        """)
        
        self.table.verticalHeader().setDefaultSectionSize(45)
        layout.addWidget(self.table)
        
        # Summary row
        self.summary_label = QLabel()
        self.summary_label.setStyleSheet(f"color: {self.t.get('TEXT_SECONDARY', '#64748B')}; font-size: 13px;")
        layout.addWidget(self.summary_label)
        
        # Buttons Frame
        btn_frame = QFrame()
        btn_layout = QHBoxLayout(btn_frame)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        
        btn_save = QPushButton(f"💾 {tr('save_changes')}")
        btn_save.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.t['PRIMARY']};
                color: white;
                border-radius: 6px;
                padding: 10px 24px;
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {self.t['PRIMARY_HOVER']};
            }}
        """)
        btn_save.clicked.connect(self.save_changes)
        
        btn_close = QPushButton(tr("close"))
        btn_close.clicked.connect(self.accept)
        
        btn_layout.addWidget(btn_close)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        
        layout.addWidget(btn_frame)
        
        # Load data
        self.load_reference_data()
        self.load_data()
    
    def get_arabic_date(self):
        """Get formatted Arabic date."""
        months = {
            1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل',
            5: 'مايو', 6: 'يونيو', 7: 'يوليو', 8: 'أغسطس',
            9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'
        }
        return f"{self.date.day()} {months.get(self.date.month(), '')} {self.date.year()}"
    
    def get_arabic_day_name(self):
        """Get Arabic day name."""
        days = {
            1: 'الاثنين', 2: 'الثلاثاء', 3: 'الأربعاء', 4: 'الخميس',
            5: 'الجمعة', 6: 'السبت', 7: 'الأحد'
        }
        return days.get(self.date.dayOfWeek(), '')
    
    def load_reference_data(self):
        """Load projects and statuses for ComboBoxes."""
        db = DatabaseManager()
        self.projects = db.get_active_projects()
        
        self.status_options = [
            ("Present", "✅ حاضر"),
            ("Absent", "❌ غائب"),
            ("HalfDay", "⏰ نصف يوم"),
            ("Overtime", "💪 إضافي")
        ]

    def load_data(self):
        """Load attendance data for the selected date."""
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT a.id, w.name, a.status, a.project_id
            FROM attendance a
            JOIN workers w ON a.worker_id = w.id
            WHERE a.date = ?
            ORDER BY w.name
        """, (self.date_str,))
        
        records = cursor.fetchall()
        conn.close()
        
        # Populate table
        self.table.setRowCount(len(records))
        present_count = 0
        absent_count = 0
        halfday_count = 0
        overtime_count = 0
        
        for row_idx, record in enumerate(records):
            log_id, worker_name, current_status, current_project_id = record
            
            # --- Col 0: Worker Name (Read Only with Hidden ID) ---
            name_item = QTableWidgetItem(worker_name)
            name_item.setData(Qt.UserRole, log_id)
            name_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row_idx, 0, name_item)
            
            # --- Col 1: Status ComboBox ---
            status_combo = QComboBox()
            status_combo.setStyleSheet(f"background-color: {self.t['BG_CARD']}; color: {self.t['TEXT_PRIMARY']}; border: none; padding: 4px;")
            for s_key, s_display in self.status_options:
                status_combo.addItem(s_display, s_key)
            
            index = status_combo.findData(current_status)
            if index >= 0:
                status_combo.setCurrentIndex(index)
            self.table.setCellWidget(row_idx, 1, status_combo)
            
            # --- Col 2: Project ComboBox ---
            project_combo = QComboBox()
            project_combo.setStyleSheet(f"background-color: {self.t['BG_CARD']}; color: {self.t['TEXT_PRIMARY']}; border: none; padding: 4px;")
            
            for p_id, p_name in self.projects:
                project_combo.addItem(p_name, p_id)
                
            if current_project_id:
                idx = -1
                for i in range(project_combo.count()):
                    if project_combo.itemData(i) == current_project_id:
                        idx = i
                        break
                if idx >= 0:
                    project_combo.setCurrentIndex(idx)
            
            self.table.setCellWidget(row_idx, 2, project_combo)
            
            # --- Col 3: Seq ---
            seq_item = QTableWidgetItem(str(row_idx + 1))
            seq_item.setTextAlignment(Qt.AlignCenter)
            seq_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row_idx, 3, seq_item)
            
            # Count for summary
            if current_status == 'Present':
                present_count += 1
            elif current_status == 'Absent':
                absent_count += 1
            elif current_status == 'HalfDay':
                halfday_count += 1
            elif current_status == 'Overtime':
                overtime_count += 1
        
        # Summary
        if records:
            self.summary_label.setText(
                f"📊 إجمالي: {len(records)} | ✅ حضور: {present_count} | ❌ غياب: {absent_count} | ⏰ نصف يوم: {halfday_count} | 💪 إضافي: {overtime_count}"
            )
        else:
            self.summary_label.setText("📋 لا توجد سجلات حضور مسجلة لهذا اليوم")

    def open_add_dialog(self):
        """Open dialog to add new attendance records."""
        dialog = AddAttendanceDialog(self.date, self)
        if dialog.exec() == QDialog.Accepted:
            self.load_data()
            if hasattr(self.parent_view, 'refresh_data'):
                self.parent_view.refresh_data()

    def save_changes(self):
        """Iterate rows and save updates."""
        db = DatabaseManager()
        updated_count = 0
        
        try:
            for row in range(self.table.rowCount()):
                log_id = self.table.item(row, 0).data(Qt.UserRole)
                
                status_widget = self.table.cellWidget(row, 1)
                new_status = status_widget.currentData()
                
                project_widget = self.table.cellWidget(row, 2)
                new_project_id = project_widget.currentData()
                
                if log_id:
                    db.update_attendance_log(log_id, new_status, new_project_id)
                    updated_count += 1
            
            QMessageBox.information(self, tr("success"), tr("save_success"))
            
            self.load_data()
            
            if hasattr(self.parent_view, 'refresh_data'):
                self.parent_view.refresh_data()
                
        except Exception as e:
            QMessageBox.critical(self, tr("error"), f"Failed to save: {str(e)}")


class CalendarView(QWidget):
    """Main calendar view with styled QCalendarWidget."""
    
    def __init__(self):
        super().__init__()
        self.db = DatabaseManager()
        self.init_ui()
        self.load_attendance_highlights()
    
    def init_ui(self):
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.t = DARK_THEME if self.is_dark else LIGHT_THEME
        
        # Main scrollable layout
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        
        # --- Header with Actions ---
        header_layout = QHBoxLayout()
        header_lbl = QLabel(tr("calendar_title"))
        header_lbl.setObjectName("PageTitle")
        header_layout.addWidget(header_lbl)
        header_layout.addStretch()
        
        # Export PDF Button
        btn_export = QPushButton(tr("export_monthly_report"))
        btn_export.setObjectName("BtnPrimary")
        btn_export.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.t['PRIMARY']};
                color: white;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {self.t['PRIMARY_HOVER']};
            }}
        """)
        btn_export.clicked.connect(self.export_monthly_pdf)
        header_layout.addWidget(btn_export)
        
        layout.addLayout(header_layout)
        
        # Hint
        hint = QLabel(tr("calendar_hint"))
        hint.setObjectName("Hint")
        layout.addWidget(hint)
        
        # --- Hijri Date Display ---
        if HIJRI_AVAILABLE:
            self.hijri_label = QLabel()
            self.hijri_label.setStyleSheet(f"""
                font-size: 16px; 
                color: {self.t['SUCCESS']}; 
                padding: 8px 16px;
                background-color: {self.t['BG_CARD']};
                border-radius: 8px;
            """)
            self.update_hijri_display(QDate.currentDate())
            layout.addWidget(self.hijri_label)
        
        # --- Calendar Widget ---
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setFirstDayOfWeek(Qt.Saturday)
        self.calendar.clicked.connect(self.open_day_details)
        self.calendar.currentPageChanged.connect(self.on_page_changed)
        
        # Apply Arabic Locale
        self.calendar.setLocale(QLocale(QLocale.Arabic, QLocale.Egypt))
        
        # Apply dark theme QSS to calendar
        calendar_qss = self.get_calendar_qss(self.is_dark, self.t)
        self.calendar.setStyleSheet(calendar_qss)
        
        # Set header format
        header_format = QTextCharFormat()
        header_format.setFontWeight(QFont.Bold)
        header_format.setForeground(QBrush(QColor(self.t.get('TEXT_PRIMARY', '#FFFFFF'))))
        self.calendar.setHeaderTextFormat(header_format)
        
        # Calendar container with shadow effect
        calendar_container = QFrame()
        calendar_container.setObjectName("Card")
        container_layout = QVBoxLayout(calendar_container)
        container_layout.setContentsMargins(16, 16, 16, 16)
        container_layout.addWidget(self.calendar)
        
        layout.addWidget(calendar_container)
        
        # --- Monthly Statistics Panel ---
        self.stats_frame = self.create_stats_panel()
        layout.addWidget(self.stats_frame)
        
        # Legend
        legend = self.create_legend(self.t)
        layout.addWidget(legend)
        
        layout.addStretch()
        
        scroll.setWidget(content)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)
        
        # Load initial stats
        self.update_monthly_stats()
    
    def create_stats_panel(self):
        """Create monthly statistics panel."""
        stats_frame = QFrame()
        stats_frame.setObjectName("Card")
        stats_layout = QGridLayout(stats_frame)
        stats_layout.setContentsMargins(16, 16, 16, 16)
        stats_layout.setSpacing(16)
        
        # Title
        title = QLabel(f"📊 {tr('monthly_stats')}")
        title.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {self.t['TEXT_PRIMARY']};")
        stats_layout.addWidget(title, 0, 0, 1, 4)
        
        # Stats cards
        self.stat_cards = {}
        stats_config = [
            ("total_present", "✅", self.t['SUCCESS']),
            ("total_absent", "❌", self.t['DANGER']),
            ("halfday", "⏰", self.t['WARNING']),
            ("overtime_days", "💪", self.t['PRIMARY']),
        ]
        
        for col, (key, icon, color) in enumerate(stats_config):
            card = QFrame()
            card.setStyleSheet(f"""
                QFrame {{
                    background-color: {self.t['BG_CARD']};
                    border-radius: 10px;
                    border-left: 4px solid {color};
                    padding: 12px;
                }}
            """)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 8, 12, 8)
            card_layout.setSpacing(4)
            
            value_label = QLabel(f"{icon} 0")
            value_label.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {color};")
            
            title_label = QLabel(tr(key))
            title_label.setStyleSheet(f"font-size: 12px; color: {self.t['TEXT_SECONDARY']};")
            
            card_layout.addWidget(value_label)
            card_layout.addWidget(title_label)
            
            stats_layout.addWidget(card, 1, col)
            self.stat_cards[key] = value_label
        
        return stats_frame
    
    def update_monthly_stats(self):
        """Update the monthly statistics panel."""
        current_date = self.calendar.selectedDate()
        year = current_date.year()
        month = current_date.month()
        
        stats = self.db.get_monthly_attendance_stats(year, month)
        
        totals = {'Present': 0, 'Absent': 0, 'HalfDay': 0, 'Overtime': 0}
        for date_stats in stats.values():
            for status in totals:
                totals[status] += date_stats.get(status, 0)
        
        # Update cards
        self.stat_cards["total_present"].setText(f"✅ {totals['Present']}")
        self.stat_cards["total_absent"].setText(f"❌ {totals['Absent']}")
        self.stat_cards["halfday"].setText(f"⏰ {totals['HalfDay']}")
        self.stat_cards["overtime_days"].setText(f"💪 {totals['Overtime']}")
    
    def update_hijri_display(self, date: QDate):
        """Update the Hijri date display."""
        if not HIJRI_AVAILABLE:
            return
        
        try:
            hijri = Gregorian(date.year(), date.month(), date.day()).to_hijri()
            hijri_months = {
                1: 'محرم', 2: 'صفر', 3: 'ربيع الأول', 4: 'ربيع الآخر',
                5: 'جمادى الأولى', 6: 'جمادى الآخرة', 7: 'رجب', 8: 'شعبان',
                9: 'رمضان', 10: 'شوال', 11: 'ذو القعدة', 12: 'ذو الحجة'
            }
            hijri_text = f"🌙 {tr('hijri_date')}: {hijri.day} {hijri_months.get(hijri.month, '')} {hijri.year} هـ"
            self.hijri_label.setText(hijri_text)
        except:
            self.hijri_label.setText("")
    
    def on_page_changed(self, year, month):
        """Handle month/year page change."""
        self.update_monthly_stats()
        if HIJRI_AVAILABLE:
            self.update_hijri_display(QDate(year, month, 1))
    
    def get_calendar_qss(self, is_dark, t):
        """Generate QSS for the calendar widget."""
        bg = t.get('BG_PRIMARY', '#1E1E1E' if is_dark else '#FFFFFF')
        text = t.get('TEXT_PRIMARY', '#FFFFFF' if is_dark else '#1E293B')
        muted = t.get('TEXT_SECONDARY', '#888888')
        primary = t.get('PRIMARY', '#3B82F6')
        success = t.get('SUCCESS', '#10B981')
        card_bg = t.get('BG_CARD', '#2D2D2D' if is_dark else '#F8FAFC')
        border = t.get('BORDER', '#3D3D3D' if is_dark else '#E2E8F0')
        
        return f"""
            QCalendarWidget {{
                background-color: {bg};
                color: {text};
            }}
            
            QCalendarWidget QToolButton {{
                color: {text};
                background-color: transparent;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 14px;
                font-weight: bold;
            }}
            
            QCalendarWidget QToolButton:hover {{
                background-color: {primary};
                color: white;
            }}
            
            QCalendarWidget QToolButton::menu-indicator {{
                image: none;
            }}
            
            QCalendarWidget QToolButton#qt_calendar_prevmonth {{
                qproperty-icon: none;
                qproperty-text: "◀";
                font-weight: bold;
            }}
            
            QCalendarWidget QToolButton#qt_calendar_nextmonth {{
                qproperty-icon: none;
                qproperty-text: "▶";
                font-weight: bold;
            }}
            
            QCalendarWidget QSpinBox {{
                background-color: {card_bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 4px 8px;
            }}
            
            QCalendarWidget QSpinBox::up-button,
            QCalendarWidget QSpinBox::down-button {{
                width: 20px;
                background-color: {primary};
                border-radius: 3px;
            }}
            
            QCalendarWidget QMenu {{
                background-color: {card_bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 8px;
            }}
            
            QCalendarWidget QMenu::item:selected {{
                background-color: {primary};
                color: white;
            }}
            
            QCalendarWidget QWidget#qt_calendar_navigationbar {{
                background-color: {card_bg};
                border-bottom: 2px solid {primary};
                padding: 8px;
            }}
            
            QCalendarWidget QAbstractItemView:enabled {{
                background-color: {bg};
                color: {text};
                selection-background-color: {primary};
                selection-color: white;
                outline: none;
            }}
            
            QCalendarWidget QAbstractItemView:disabled {{
                color: {muted};
            }}
            
            QCalendarWidget QWidget {{
                alternate-background-color: {card_bg};
            }}
        """
    
    def create_legend(self, t):
        """Create color legend for the calendar."""
        legend = QFrame()
        legend.setObjectName("Card")
        legend_layout = QHBoxLayout(legend)
        legend_layout.setContentsMargins(16, 12, 16, 12)
        legend_layout.setSpacing(24)
        
        items = [
            ("🟢", tr("has_attendance"), t.get('SUCCESS', '#10B981')),
            ("🔵", tr("today"), t.get('PRIMARY', '#3B82F6')),
            ("⚪", tr("no_records"), t.get('TEXT_SECONDARY', '#64748B')),
        ]
        
        for icon, text, color in items:
            item_layout = QHBoxLayout()
            item_layout.setSpacing(6)
            
            icon_lbl = QLabel(icon)
            icon_lbl.setStyleSheet("font-size: 16px;")
            
            text_lbl = QLabel(text)
            text_lbl.setStyleSheet(f"color: {color}; font-size: 13px;")
            
            item_layout.addWidget(icon_lbl)
            item_layout.addWidget(text_lbl)
            legend_layout.addLayout(item_layout)
        
        legend_layout.addStretch()
        return legend
    
    def load_attendance_highlights(self):
        """Highlight dates that have attendance records."""
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT DISTINCT date FROM attendance
            WHERE date >= date('now', '-3 months')
        """)
        
        dates = cursor.fetchall()
        conn.close()
        
        # Create highlight format
        highlight_format = QTextCharFormat()
        highlight_format.setBackground(QBrush(QColor("#10B981")))
        highlight_format.setForeground(QBrush(QColor("#FFFFFF")))
        
        for (date_str,) in dates:
            try:
                date = QDate.fromString(date_str, "yyyy-MM-dd")
                if date.isValid():
                    self.calendar.setDateTextFormat(date, highlight_format)
            except:
                pass
    
    def open_day_details(self, date: QDate):
        """Open the day details dialog."""
        if HIJRI_AVAILABLE:
            self.update_hijri_display(date)
        dialog = DayDetailsDialog(date, self)
        dialog.exec()
    
    def refresh_data(self):
        """Refresh the calendar highlights and stats."""
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        self.load_attendance_highlights()
        self.update_monthly_stats()
    
    def export_monthly_pdf(self):
        """Export monthly attendance report as PDF."""
        current_date = self.calendar.selectedDate()
        year = current_date.year()
        month = current_date.month()
        
        # Get month name
        months = {
            1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل',
            5: 'مايو', 6: 'يونيو', 7: 'يوليو', 8: 'أغسطس',
            9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'
        }
        month_name = months.get(month, '')
        
        # File dialog
        default_name = f"attendance_report_{year}_{month:02d}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, tr("monthly_report"), default_name, "PDF Files (*.pdf)"
        )
        
        if not path:
            return
        
        try:
            # Get stats
            stats = self.db.get_monthly_attendance_stats(year, month)
            
            totals = {'Present': 0, 'Absent': 0, 'HalfDay': 0, 'Overtime': 0}
            for date_stats in stats.values():
                for status in totals:
                    totals[status] += date_stats.get(status, 0)
            
            # Get all attendance records for the month
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT a.date, w.name, a.status, p.name
                FROM attendance a
                JOIN workers w ON a.worker_id = w.id
                LEFT JOIN projects p ON a.project_id = p.id
                WHERE strftime('%Y-%m', a.date) = ?
                ORDER BY a.date, w.name
            """, (f"{year}-{month:02d}",))
            records = cursor.fetchall()
            conn.close()
            
            # Generate PDF
            gen = PDFReportGenerator(path)
            
            # Hijri date range
            hijri_start = ""
            hijri_end = ""
            if HIJRI_AVAILABLE:
                try:
                    h_start = Gregorian(year, month, 1).to_hijri()
                    import calendar
                    last_day = calendar.monthrange(year, month)[1]
                    h_end = Gregorian(year, month, last_day).to_hijri()
                    hijri_start = f"{h_start.day}/{h_start.month}/{h_start.year}"
                    hijri_end = f"{h_end.day}/{h_end.month}/{h_end.year}"
                except:
                    pass
            
            sections = [
                {
                    'title': f"📊 {tr('monthly_stats')} - {month_name} {year}",
                    'type': 'kv_grid',
                    'data': {
                        tr('total_present'): totals['Present'],
                        tr('total_absent'): totals['Absent'],
                        tr('halfday'): totals['HalfDay'],
                        tr('overtime_days'): totals['Overtime'],
                        f"📅 {tr('working_days')}": len(stats),
                    }
                },
                {
                    'title': f"📋 {tr('trans_details')}",
                    'type': 'table',
                    'headers': [tr('date'), tr('worker'), tr('status'), tr('project')],
                    'data': [[r[0], r[1], r[2], r[3] or '-'] for r in records]
                }
            ]
            
            gen.generate_report(
                tr('calendar_report_title'),
                (f"{year}/{month:02d}/01", f"{year}/{month:02d}/{calendar.monthrange(year, month)[1]}"),
                sections
            )
            
            QMessageBox.information(self, tr("success"), f"{tr('report_exported_success')}\n{path}")
            
        except Exception as e:
            QMessageBox.critical(self, tr("error"), str(e))
