"""
Contracts Management Module for Bashmaqawal ERP.
Manages contracts with clients, payment schedules, and contract tracking.
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QTableView, QHeaderView, QAbstractItemView, QPushButton,
                               QDialog, QScrollArea, QGridLayout, QLineEdit, QComboBox, 
                               QFormLayout, QMessageBox, QSpinBox, QDoubleSpinBox,
                               QTabWidget, QFileDialog, QDateEdit, QTextEdit, QProgressBar)
from PySide6.QtCore import Qt, QAbstractTableModel, QDate
from PySide6.QtGui import QColor, QBrush
from database.manager import DatabaseManager
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from utils.translation import tr


class ContractsTableModel(QAbstractTableModel):
    """Table model for contracts."""
    def __init__(self, contracts):
        super().__init__()
        self._data = contracts
        self.columns = ["م", "رقم العقد", "العميل", "المشروع", "القيمة", "المدفوع", "المتبقي", "الحالة"]
        
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.t = DARK_THEME if self.is_dark else LIGHT_THEME

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
            
        contract = self._data[index.row()]
        # (id, contract_no, client, project, total, paid, status, start_date, end_date)
        remaining = contract[4] - contract[5]
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return str(contract[0])
            if col == 1: return contract[1]
            if col == 2: return contract[2]
            if col == 3: return contract[3]
            if col == 4: return f"{contract[4]:,.0f} ج.م"
            if col == 5: return f"{contract[5]:,.0f} ج.م"
            if col == 6: return f"{remaining:,.0f} ج.م"
            if col == 7: return contract[6]

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.BackgroundRole and index.column() == 7:
            status = contract[6]
            if status == "نشط": return QBrush(QColor(self.t["BADGE_SUCCESS_BG"]))
            elif status == "منتهي": return QBrush(QColor(self.t["BADGE_INFO_BG"]))
            elif status == "معلق": return QBrush(QColor(self.t["BADGE_WARNING_BG"]))
            elif status == "ملغي": return QBrush(QColor(self.t["BADGE_DANGER_BG"]))

        if role == Qt.ForegroundRole and index.column() == 7:
            status = contract[6]
            if status == "نشط": return QBrush(QColor(self.t["BADGE_SUCCESS_TEXT"]))
            elif status == "منتهي": return QBrush(QColor(self.t["BADGE_INFO_TEXT"]))
            elif status == "معلق": return QBrush(QColor(self.t["BADGE_WARNING_TEXT"]))
            elif status == "ملغي": return QBrush(QColor(self.t["BADGE_DANGER_TEXT"]))
        
        # Highlight remaining if more than 0
        if role == Qt.ForegroundRole and index.column() == 6:
            if remaining > 0:
                return QBrush(QColor(self.t["DANGER"]))
            else:
                return QBrush(QColor(self.t["SUCCESS"]))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class PaymentScheduleModel(QAbstractTableModel):
    """Table model for payment schedule."""
    def __init__(self, payments):
        super().__init__()
        self._data = payments
        self.columns = ["التاريخ المستحق", "الوصف", "المبلغ", "الحالة"]
        
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.t = DARK_THEME if self.is_dark else LIGHT_THEME

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
            
        payment = self._data[index.row()]
        # (id, contract_id, due_date, description, amount, status)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return payment[2]
            if col == 1: return payment[3]
            if col == 2: return f"{payment[4]:,.0f} ج.م"
            if col == 3: return "مدفوع" if payment[5] == "paid" else "مستحق"

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.BackgroundRole and index.column() == 3:
            if payment[5] == "paid":
                return QBrush(QColor(self.t["BADGE_SUCCESS_BG"]))
            else:
                return QBrush(QColor(self.t["BADGE_WARNING_BG"]))

        if role == Qt.ForegroundRole and index.column() == 3:
            if payment[5] == "paid":
                return QBrush(QColor(self.t["BADGE_SUCCESS_TEXT"]))
            else:
                return QBrush(QColor(self.t["BADGE_WARNING_TEXT"]))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class StatCard(QFrame):
    """Stat card for contracts overview."""
    def __init__(self, title, value, icon="📋", gradient_start="#3B82F6", gradient_end="#8B5CF6"):
        super().__init__()
        self.setObjectName("StatCard")
        self.setMinimumWidth(180)
        self.setMinimumHeight(110)
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        self.setStyleSheet(f"""
            QFrame#StatCard {{
                background-color: {t['BG_CARD']};
                border-radius: 16px;
                border: 1px solid {t['BORDER']};
                border-top: 4px solid {gradient_start};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        
        top = QHBoxLayout()
        lbl_icon = QLabel(icon)
        lbl_icon.setStyleSheet("font-size: 24px;")
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(f"font-size: 13px; color: {t['TEXT_SECONDARY']}; font-weight: 600;")
        top.addWidget(lbl_icon)
        top.addSpacing(8)
        top.addWidget(lbl_title)
        top.addStretch()
        layout.addLayout(top)
        
        self.lbl_value = QLabel(value)
        self.lbl_value.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {gradient_start};")
        layout.addWidget(self.lbl_value)
    
    def set_value(self, value):
        self.lbl_value.setText(value)


class ContractDetailsDialog(QDialog):
    """Dialog showing contract details and payment schedule."""
    def __init__(self, contract, payments, parent=None):
        super().__init__(parent)
        self.contract = contract
        self.payments = payments
        
        self.setWindowTitle(f"تفاصيل العقد: {contract[1]}")
        self.resize(700, 600)
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Header
        header = QHBoxLayout()
        title = QLabel(f"📋 {contract[1]}")
        title.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {t['TEXT_PRIMARY']};")
        
        status_badge = QLabel(contract[6])
        status_colors = {
            "نشط": (t["BADGE_SUCCESS_BG"], t["BADGE_SUCCESS_TEXT"]),
            "منتهي": (t["BADGE_INFO_BG"], t["BADGE_INFO_TEXT"]),
            "معلق": (t["BADGE_WARNING_BG"], t["BADGE_WARNING_TEXT"]),
            "ملغي": (t["BADGE_DANGER_BG"], t["BADGE_DANGER_TEXT"])
        }
        bg, fg = status_colors.get(contract[6], (t["BADGE_INFO_BG"], t["BADGE_INFO_TEXT"]))
        status_badge.setStyleSheet(f"""
            background-color: {bg};
            color: {fg};
            padding: 6px 16px;
            border-radius: 8px;
            font-weight: bold;
        """)
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(status_badge)
        layout.addLayout(header)
        
        # Contract Info Card
        info_card = QFrame()
        info_card.setObjectName("Card")
        info_layout = QGridLayout(info_card)
        info_layout.setContentsMargins(16, 16, 16, 16)
        info_layout.setSpacing(12)
        
        labels = [
            ("العميل:", contract[2]),
            ("المشروع:", contract[3]),
            ("تاريخ البدء:", contract[7]),
            ("تاريخ الانتهاء:", contract[8]),
            ("قيمة العقد:", f"{contract[4]:,.0f} ج.م"),
            ("المدفوع:", f"{contract[5]:,.0f} ج.م"),
        ]
        
        for i, (label, value) in enumerate(labels):
            row = i // 2
            col = (i % 2) * 2
            lbl = QLabel(label)
            lbl.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-weight: 600;")
            val = QLabel(str(value))
            val.setStyleSheet(f"color: {t['TEXT_PRIMARY']}; font-weight: bold;")
            info_layout.addWidget(lbl, row, col)
            info_layout.addWidget(val, row, col + 1)
        
        layout.addWidget(info_card)
        
        # Payment Progress
        progress_layout = QVBoxLayout()
        progress_lbl = QLabel("نسبة التحصيل:")
        progress_lbl.setStyleSheet(f"font-size: 14px; color: {t['TEXT_SECONDARY']};")
        
        paid_percent = int((contract[5] / contract[4]) * 100) if contract[4] > 0 else 0
        progress = QProgressBar()
        progress.setValue(paid_percent)
        progress.setStyleSheet(f"""
            QProgressBar {{
                border: none;
                border-radius: 8px;
                background-color: {t['BG_HOVER']};
                height: 20px;
                text-align: center;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10B981, stop:1 #34D399);
                border-radius: 8px;
            }}
        """)
        
        progress_layout.addWidget(progress_lbl)
        progress_layout.addWidget(progress)
        layout.addLayout(progress_layout)
        
        # Payment Schedule Table
        schedule_lbl = QLabel("جدول الدفعات:")
        schedule_lbl.setObjectName("SectionTitle")
        layout.addWidget(schedule_lbl)
        
        self.table = QTableView()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        
        model = PaymentScheduleModel(payments)
        self.table.setModel(model)
        layout.addWidget(self.table)
        
        # Buttons
        btns = QHBoxLayout()
        btns.addStretch()
        
        btn_close = QPushButton("إغلاق")
        btn_close.clicked.connect(self.close)
        btns.addWidget(btn_close)
        
        layout.addLayout(btns)


class NewContractDialog(QDialog):
    """Dialog for creating a new contract."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إنشاء عقد جديد")
        self.resize(500, 500)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        self.contract_no = QLineEdit()
        self.contract_no.setPlaceholderText("CNT-2024-001")
        
        self.client = QLineEdit()
        self.client.setPlaceholderText("اسم العميل")
        
        self.project = QComboBox()
        self.project.setEditable(True)
        # Load projects from database
        try:
            db = DatabaseManager()
            projects = db.get_all_projects()
            for p in projects:
                self.project.addItem(p[1], p[0])
        except:
            pass
        
        self.total_value = QDoubleSpinBox()
        self.total_value.setRange(0, 100000000)
        self.total_value.setDecimals(2)
        self.total_value.setSuffix(" ج.م")
        
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate())
        self.start_date.setCalendarPopup(True)
        
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate().addMonths(6))
        self.end_date.setCalendarPopup(True)
        
        self.status = QComboBox()
        self.status.addItems(["نشط", "معلق", "منتهي", "ملغي"])
        
        self.notes = QTextEdit()
        self.notes.setPlaceholderText("ملاحظات إضافية...")
        self.notes.setMaximumHeight(80)
        
        form.addRow("رقم العقد:", self.contract_no)
        form.addRow("العميل:", self.client)
        form.addRow("المشروع:", self.project)
        form.addRow("قيمة العقد:", self.total_value)
        form.addRow("تاريخ البدء:", self.start_date)
        form.addRow("تاريخ الانتهاء:", self.end_date)
        form.addRow("الحالة:", self.status)
        form.addRow("ملاحظات:", self.notes)
        
        layout.addLayout(form)
        layout.addSpacing(16)
        
        btn = QPushButton("حفظ العقد")
        btn.setObjectName("BtnPrimary")
        btn.clicked.connect(self.save)
        layout.addWidget(btn)
    
    def save(self):
        if not self.contract_no.text() or not self.client.text():
            QMessageBox.warning(self, "خطأ", "يرجى ملء جميع الحقول المطلوبة")
            return
        self.accept()
    
    def get_data(self):
        return {
            'contract_no': self.contract_no.text(),
            'client': self.client.text(),
            'project': self.project.currentText(),
            'total_value': self.total_value.value(),
            'start_date': self.start_date.date().toString("yyyy-MM-dd"),
            'end_date': self.end_date.date().toString("yyyy-MM-dd"),
            'status': self.status.currentText(),
            'notes': self.notes.toPlainText()
        }


class ContractsView(QWidget):
    """Main contracts management view."""
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(20)
        
        # Header
        header = QHBoxLayout()
        title = QLabel("📋 إدارة العقود")
        title.setObjectName("PageTitle")
        
        btn_add = QPushButton("+ عقد جديد")
        btn_add.setObjectName("BtnPrimary")
        btn_add.clicked.connect(self.add_contract)
        
        btn_report = QPushButton("📄 تقرير")
        btn_report.setObjectName("BtnSecondary")
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(btn_report)
        header.addWidget(btn_add)
        layout.addLayout(header)
        
        # Stats Row
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)
        
        self.stat_total = StatCard("إجمالي العقود", "0", "📋", "#3B82F6", "#60A5FA")
        self.stat_active = StatCard("عقود نشطة", "0", "✅", "#10B981", "#34D399")
        self.stat_value = StatCard("إجمالي القيمة", "0 ج.م", "💰", "#8B5CF6", "#A78BFA")
        self.stat_pending = StatCard("مستحقات متأخرة", "0 ج.م", "⚠️", "#EF4444", "#F87171")
        
        stats_layout.addWidget(self.stat_total)
        stats_layout.addWidget(self.stat_active)
        stats_layout.addWidget(self.stat_value)
        stats_layout.addWidget(self.stat_pending)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        
        # Search & Filter
        search_layout = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 بحث عن عقد...")
        self.search.setMaximumWidth(300)
        
        self.status_filter = QComboBox()
        self.status_filter.addItems(["كل الحالات", "نشط", "معلق", "منتهي", "ملغي"])
        
        search_layout.addWidget(self.search)
        search_layout.addWidget(self.status_filter)
        search_layout.addStretch()
        layout.addLayout(search_layout)
        
        # Table
        self.table = QTableView()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self.show_details)
        
        layout.addWidget(self.table)
        
        # Hint
        hint = QLabel("💡 اضغط مرتين على العقد لعرض التفاصيل وجدول الدفعات")
        hint.setObjectName("Hint")
        layout.addWidget(hint)
        
        self.load_data()
    
    def load_data(self):
        """Load contracts data."""
        self.contracts = [
            (1, "CNT-2024-001", "شركة النيل للتطوير", "فيلا النرجس", 500000, 250000, "نشط", "2024-01-15", "2024-07-15"),
            (2, "CNT-2024-002", "أحمد محمد علي", "عمارة المعادي", 1200000, 1200000, "منتهي", "2024-02-01", "2024-08-01"),
            (3, "CNT-2024-003", "مستشفى الشفاء", "توسعة المستشفى", 3500000, 1000000, "نشط", "2024-06-01", "2025-06-01"),
            (4, "CNT-2024-004", "شركة الفتح", "مول تجاري", 8000000, 2000000, "معلق", "2024-09-01", "2025-12-01"),
        ]
        
        self.payments = {
            1: [
                (1, 1, "2024-01-15", "دفعة مقدمة", 100000, "paid"),
                (2, 1, "2024-03-15", "دفعة ثانية", 150000, "paid"),
                (3, 1, "2024-05-15", "دفعة ثالثة", 150000, "pending"),
                (4, 1, "2024-07-15", "دفعة نهائية", 100000, "pending"),
            ]
        }
        
        self.update_table()
        self.update_stats()
    
    def update_table(self):
        """Update table model."""
        self.model = ContractsTableModel(self.contracts)
        self.table.setModel(self.model)
    
    def update_stats(self):
        """Update statistics cards."""
        total = len(self.contracts)
        active = sum(1 for c in self.contracts if c[6] == "نشط")
        total_value = sum(c[4] for c in self.contracts)
        pending = sum(c[4] - c[5] for c in self.contracts if c[6] in ["نشط", "معلق"])
        
        self.stat_total.set_value(str(total))
        self.stat_active.set_value(str(active))
        self.stat_value.set_value(f"{total_value:,.0f} ج.م")
        self.stat_pending.set_value(f"{pending:,.0f} ج.م")
    
    def add_contract(self):
        """Add new contract."""
        dlg = NewContractDialog(self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            new_id = len(self.contracts) + 1
            self.contracts.append((
                new_id, data['contract_no'], data['client'], data['project'],
                data['total_value'], 0, data['status'], data['start_date'], data['end_date']
            ))
            self.update_table()
            self.update_stats()
            QMessageBox.information(self, "نجاح", "تم إنشاء العقد بنجاح")
    
    def show_details(self, index):
        """Show contract details dialog."""
        row = index.row()
        contract = self.contracts[row]
        contract_id = contract[0]
        payments = self.payments.get(contract_id, [])
        
        dlg = ContractDetailsDialog(contract, payments, self)
        dlg.exec()
