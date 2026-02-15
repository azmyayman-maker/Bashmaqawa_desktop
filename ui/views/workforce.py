import sys
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QTableView, QHeaderView, QPushButton, 
                               QFormLayout, QComboBox, QSpinBox, QAbstractItemView, QMessageBox,
                               QDialog, QLineEdit, QTabWidget, QDateEdit, QTextEdit,
                               QSplitter, QScrollArea, QGridLayout)
from PySide6.QtCore import Qt, QAbstractTableModel, QDate, QSortFilterProxyModel
from PySide6.QtGui import QColor, QBrush
from database.manager import DatabaseManager
from database.schema import get_connection
from ui.common_dialogs import DateRangeDialog
from utils.pdf_generator import PDFReportGenerator
from PySide6.QtWidgets import QFileDialog
from utils.translation import tr
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME


class WorkersTableModel(QAbstractTableModel):
    def __init__(self, workers, categories):
        super().__init__()
        self._data = workers
        self._categories = {c[0]: c[1] for c in categories}  # id -> name mapping
        self.columns = [tr("seq"), tr("workers_table_name"), tr("workers_table_role"), 
                       tr("skill_level"), tr("workers_table_rate"), tr("workers_table_phone"), tr("status")]

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        
        worker = self._data[index.row()]
        # Extended: (id, name, role, daily_rate, phone, national_id, skill_level, status, category_id)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return str(worker[0])
            if col == 1: return worker[1]
            if col == 2:
                role_map = {'Sanay3y': 'صنايعي', 'Ommal': 'عمال'}
                return role_map.get(worker[2], worker[2] or 'غير محدد')
            if col == 3: 
                skill_map = {'Helper': 'مساعد', 'Craftsman': 'صنايعي', 'Master': 'أسطى'}
                return skill_map.get(worker[6], worker[6] or 'غير محدد')
            if col == 4: return f"{worker[3]:.0f} ج.م"
            if col == 5: return worker[4]
            if col == 6:
                status_map = {'Active': 'نشط', 'Archive': 'أرشيف'}
                return status_map.get(worker[7], worker[7] or 'نشط')

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter
        
        if role == Qt.ForegroundRole:
            if index.column() == 6:
                status = worker[7]
                # Status Colors via Theme logic
                try:
                     cfg = load_config()
                     is_dark = cfg.get("theme") == "dark"
                     t = DARK_THEME if is_dark else LIGHT_THEME
                except:
                     t = LIGHT_THEME
                     
                status_color = t['DANGER'] if status == 'Archive' else t['SUCCESS']
                return QBrush(QColor(status_color))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class StatementTableModel(QAbstractTableModel):
    """Model for worker statement (all financial records)."""
    def __init__(self, records):
        super().__init__()
        self._data = records
        self.columns = [tr("date"), tr("type"), tr("amount"), tr("description")]

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        
        record = self._data[index.row()]
        # (date, amount, reason/desc, type)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return record[0] or ''
            if col == 1: 
                type_map = {'Payment': 'دفعة', 'Advance': 'سلفة', 'Deduction': 'خصم'}
                return type_map.get(record[3], record[3])
            if col == 2: return f"{record[1]:,.0f}"
            if col == 3: return record[2] or ''
        
        if role == Qt.ForegroundRole:
            rec_type = record[3]
            if index.column() == 2:
                # Get Theme
                try:
                     cfg = load_config()
                     is_dark = cfg.get("theme") == "dark"
                     t = DARK_THEME if is_dark else LIGHT_THEME
                except:
                     t = LIGHT_THEME

                if rec_type == 'Payment': return QBrush(QColor(t['SUCCESS']))
                if rec_type == 'Advance': return QBrush(QColor(t['WARNING']))
                if rec_type == 'Deduction': return QBrush(QColor(t['DANGER']))
        
        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class NewWorkerDialog(QDialog):
    def __init__(self, parent=None, worker_data=None):
        super().__init__(parent)
        self.worker_data = worker_data
        self.is_edit = worker_data is not None
        
        self.setWindowTitle(tr("edit_worker_title") if self.is_edit else tr("add_worker_title"))
        self.resize(450, 400)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        form = QFormLayout()
        form.setSpacing(10)
        
        self.name = QLineEdit()
        self.phone = QLineEdit()
        self.national_id = QLineEdit()
        self.rate = QLineEdit()
        
        self.role = QComboBox()
        self.role.addItem("صنايعي", "Sanay3y")
        self.role.addItem("عمال", "Ommal")
        
        self.skill_level = QComboBox()
        self.skill_level.addItem("مساعد", "Helper")
        self.skill_level.addItem("صنايعي", "Craftsman")
        self.skill_level.addItem("أسطى", "Master")
        
        self.category = QComboBox()
        self.category.addItem("-- بدون فئة --", None)
        db = DatabaseManager()
        for cat in db.get_all_worker_categories():
            self.category.addItem(cat[1], cat[0])  # name, id
        
        self.status = QComboBox()
        self.status.addItem("نشط", "Active")
        self.status.addItem("أرشيف", "Archive")
        
        form.addRow(f"{tr('workers_table_name')}:", self.name)
        form.addRow(f"{tr('national_id')}:", self.national_id)
        form.addRow(f"{tr('workers_table_phone')}:", self.phone)
        form.addRow(f"{tr('workers_table_role')}:", self.role)
        form.addRow(f"{tr('skill_level')}:", self.skill_level)
        form.addRow(f"{tr('workers_table_rate')}:", self.rate)
        form.addRow(f"{tr('category')}:", self.category)
        form.addRow(f"{tr('status')}:", self.status)
        
        layout.addLayout(form)
        layout.addSpacing(10)
        
        # Pre-fill if editing
        if self.is_edit:
            # (id, name, role, daily_rate, phone, national_id, skill_level, status, category_id)
            self.name.setText(worker_data[1] or '')
            self.phone.setText(worker_data[4] or '')
            self.national_id.setText(worker_data[5] or '')
            self.rate.setText(str(worker_data[3] or 0))
            
            role_idx = self.role.findData(worker_data[2])
            if role_idx >= 0: self.role.setCurrentIndex(role_idx)
            
            skill_idx = self.skill_level.findData(worker_data[6])
            if skill_idx >= 0: self.skill_level.setCurrentIndex(skill_idx)
            
            status_idx = self.status.findData(worker_data[7])
            if status_idx >= 0: self.status.setCurrentIndex(status_idx)
            
            cat_idx = self.category.findData(worker_data[8])
            if cat_idx >= 0: self.category.setCurrentIndex(cat_idx)
        
        btn_save = QPushButton(tr("save_worker"))
        btn_save.setObjectName("BtnPrimary")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
        
    def save(self):
        if not self.name.text():
            QMessageBox.warning(self, tr("error"), tr("err_worker_name"))
            return
            
        try:
            rate_val = float(self.rate.text() or 0)
        except ValueError:
            QMessageBox.warning(self, tr("error"), tr("err_invalid_numbers"))
            return
            
        db = DatabaseManager()
        try:
            if self.is_edit:
                db.update_worker(
                    self.worker_data[0],
                    self.name.text(),
                    self.role.currentData(),
                    rate_val,
                    self.phone.text(),
                    self.national_id.text(),
                    self.skill_level.currentData(),
                    self.status.currentData(),
                    self.category.currentData()
                )
            else:
                db.add_worker(
                    self.name.text(),
                    self.role.currentData(),
                    rate_val,
                    self.phone.text(),
                    self.national_id.text(),
                    self.skill_level.currentData(),
                    self.status.currentData(),
                    self.category.currentData()
                )
        except Exception as e:
            QMessageBox.critical(self, tr("error"), f"{tr('error')}: {e}")
            return
        
        self.accept()


class AdvanceDeductionDialog(QDialog):
    """Dialog for adding advances or deductions."""
    def __init__(self, worker_id, worker_name, is_advance=True, parent=None):
        super().__init__(parent)
        self.worker_id = worker_id
        self.is_advance = is_advance
        
        title = tr("add_advance") if is_advance else tr("add_deduction")
        self.setWindowTitle(f"{title}: {worker_name}")
        self.resize(400, 200)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        self.amount = QLineEdit()
        self.reason = QLineEdit()
        
        form.addRow(f"{tr('amount')}:", self.amount)
        form.addRow(f"{tr('reason')}:", self.reason)
        
        layout.addLayout(form)
        
        btn_save = QPushButton(tr("save"))
        btn_save.setObjectName("BtnSuccess" if is_advance else "BtnDanger")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
    
    def save(self):
        try:
            amount = float(self.amount.text())
        except ValueError:
            QMessageBox.warning(self, tr("error"), tr("err_invalid_numbers"))
            return
        
        db = DatabaseManager()
        try:
            if self.is_advance:
                db.add_worker_advance(self.worker_id, amount, self.reason.text())
            else:
                db.add_worker_deduction(self.worker_id, amount, self.reason.text())
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), str(e))


class AttendanceDialog(QDialog):
    """Dialog for recording worker attendance."""
    def __init__(self, worker_id, worker_name, parent=None):
        super().__init__(parent)
        self.worker_id = worker_id
        
        self.setWindowTitle(f"{tr('record_attendance')}: {worker_name}")
        self.resize(400, 300)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        
        self.project = QComboBox()
        db = DatabaseManager()
        for pid, name in db.get_active_projects():
            self.project.addItem(name, pid)
        
        self.status = QComboBox()
        self.status.addItem("حاضر", "Present")
        self.status.addItem("غائب", "Absent")
        self.status.addItem("نصف يوم", "HalfDay")
        
        form.addRow(f"{tr('date')}:", self.date_edit)
        form.addRow(f"{tr('project')}:", self.project)
        form.addRow(f"{tr('status')}:", self.status)
        
        layout.addLayout(form)
        
        btn_save = QPushButton(tr("save"))
        btn_save.setObjectName("BtnPrimary")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
    
    def save(self):
        db = DatabaseManager()
        try:
            db.record_attendance(
                self.worker_id,
                self.project.currentData(),
                self.date_edit.date().toString("yyyy-MM-dd"),
                self.status.currentData()
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), str(e))


class WorkerStatementDialog(QDialog):
    """Dialog showing full worker financial statement."""
    def __init__(self, worker_id, parent=None):
        super().__init__(parent)
        self.worker_id = worker_id
        
        db = DatabaseManager()
        self.statement = db.get_worker_statement(worker_id)
        worker = self.statement['worker']
        
        self.setWindowTitle(f"{tr('worker_statement')}: {worker[1]}")
        self.resize(700, 500)
        
        layout = QVBoxLayout(self)
        
        # Header with summary
        header = QHBoxLayout()
        
        lbl_name = QLabel(worker[1])
        lbl_name.setStyleSheet("font-size: 20px; font-weight: bold;")
        header.addWidget(lbl_name)
        header.addStretch()
        
        btn_export = QPushButton(tr("export_pdf"))
        btn_export.setObjectName("BtnSecondary")
        btn_export.clicked.connect(self.export_pdf)
        header.addWidget(btn_export)
        
        layout.addLayout(header)
        
        # Summary cards
        summary_layout = QHBoxLayout()
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        self.add_summary_card(summary_layout, tr("total_payments"), 
                            f"{self.statement['total_payments']:,.0f}", t['SUCCESS'])
        self.add_summary_card(summary_layout, tr("total_advances"), 
                            f"{self.statement['total_advances']:,.0f}", t['WARNING'])
        self.add_summary_card(summary_layout, tr("total_deductions"), 
                            f"{self.statement['total_deductions']:,.0f}", t['DANGER'])
        
        net = self.statement['net_owed']
        net_color = t['DANGER'] if net > 0 else t['SUCCESS']
        self.add_summary_card(summary_layout, tr("net_balance"), f"{net:,.0f}", net_color)
        
        layout.addLayout(summary_layout)
        layout.addSpacing(16)
        
        # Transactions table
        self.table = QTableView()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        
        self.model = StatementTableModel(self.statement['records'])
        self.table.setModel(self.model)
        
        layout.addWidget(self.table)
    
    def add_summary_card(self, layout, title, value, color):
        card = QFrame()
        card.setObjectName("Card")
        card.setMaximumHeight(80)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 8, 12, 8)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 12px; color: #64748B;")
        
        lbl_value = QLabel(value)
        lbl_value.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {color};")
        
        card_layout.addWidget(lbl_title)
        card_layout.addWidget(lbl_value)
        
        layout.addWidget(card)
    
    def export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(
            self, tr("export_pdf"), 
            f"Worker_Statement_{self.statement['worker'][1]}.pdf", 
            "PDF Files (*.pdf)"
        )
        if not path: return
        
        worker = self.statement['worker']
        
        table_data = []
        for r in self.statement['records']:
            type_map = {'Payment': 'دفعة', 'Advance': 'سلفة', 'Deduction': 'خصم'}
            table_data.append([r[0], type_map.get(r[3], r[3]), f"{r[1]:,.0f}", r[2] or ''])
        
        sections = [
            {
                'title': tr("worker_summary"),
                'type': 'kv_grid',
                'data': {
                    tr("workers_table_name"): worker[1],
                    tr("workers_table_role"): worker[2],
                    tr("total_payments"): f"{self.statement['total_payments']:,.0f}",
                    tr("total_advances"): f"{self.statement['total_advances']:,.0f}",
                    tr("total_deductions"): f"{self.statement['total_deductions']:,.0f}",
                    tr("net_balance"): f"{self.statement['net_owed']:,.0f}"
                }
            },
            {
                'title': tr("trans_details"),
                'type': 'table',
                'headers': [tr("date"), tr("type"), tr("amount"), tr("description")],
                'data': table_data
            }
        ]
        
        gen = PDFReportGenerator(path)
        gen.generate_report(f"{tr('worker_statement')}: {worker[1]}", None, sections)
        QMessageBox.information(self, tr("success"), tr("report_exported_success"))


class CategoriesDialog(QDialog):
    """Dialog for managing worker categories."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("manage_categories"))
        self.resize(450, 400)
        
        layout = QVBoxLayout(self)
        
        # Add form
        add_layout = QHBoxLayout()
        self.new_name = QLineEdit()
        self.new_name.setPlaceholderText(tr("category_name"))
        btn_add = QPushButton(tr("add"))
        btn_add.setObjectName("BtnSuccess")
        btn_add.clicked.connect(self.add_category)
        add_layout.addWidget(self.new_name, stretch=3)
        add_layout.addWidget(btn_add, stretch=1)
        layout.addLayout(add_layout)
        
        # Categories list
        self.list_layout = QVBoxLayout()
        self.refresh_list()
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        list_widget = QWidget()
        list_widget.setLayout(self.list_layout)
        scroll.setWidget(list_widget)
        
        layout.addWidget(scroll)
    
    def refresh_list(self):
        # Clear
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        db = DatabaseManager()
        for cat in db.get_all_worker_categories():
            row = QHBoxLayout()
            lbl = QLabel(f"{cat[1]} - {cat[2] or ''}")
            row.addWidget(lbl, stretch=3)
            
            btn_del = QPushButton("🗑️")
            btn_del.setObjectName("BtnIcon")
            btn_del.clicked.connect(lambda checked, cid=cat[0]: self.delete_category(cid))
            row.addWidget(btn_del)
            
            container = QWidget()
            container.setLayout(row)
            self.list_layout.addWidget(container)
        
        self.list_layout.addStretch()
    
    def add_category(self):
        name = self.new_name.text().strip()
        if not name:
            return
        
        db = DatabaseManager()
        db.add_worker_category(name)
        self.new_name.clear()
        self.refresh_list()
    
    def delete_category(self, cat_id):
        reply = QMessageBox.question(
            self, tr("confirm"), tr("confirm_delete_category"),
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            db = DatabaseManager()
            db.delete_worker_category(cat_id)
            self.refresh_list()


class WorkforceView(QWidget):
    def __init__(self):
        super().__init__()
        self.selected_worker = None
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # Header
        header = QHBoxLayout()
        title = QLabel(tr("workforce_title"))
        title.setObjectName("PageTitle")
        
        # Header buttons
        btn_categories = QPushButton(tr("manage_categories"))
        btn_categories.setObjectName("BtnOutline")
        btn_categories.clicked.connect(self.manage_categories)
        
        export_btn = QPushButton(tr("wages_report"))
        export_btn.setObjectName("BtnSecondary")
        export_btn.clicked.connect(self.export_report)
        
        add_btn = QPushButton(tr("add_worker_btn"))
        add_btn.setObjectName("BtnPrimary")
        add_btn.clicked.connect(self.add_worker)
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(btn_categories)
        header.addWidget(export_btn)
        header.addWidget(add_btn)
        layout.addLayout(header)
        
        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(tr("search_workers"))
        self.search_input.setObjectName("SearchInput")
        self.search_input.textChanged.connect(self.filter_workers)
        search_layout.addWidget(self.search_input)
        search_layout.addStretch(2)
        layout.addLayout(search_layout)
        
        # Main content splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Workers Table
        self.table = QTableView()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        self.table.clicked.connect(self.on_row_select)
        self.table.doubleClicked.connect(self.edit_worker)
        
        splitter.addWidget(self.table)
        
        # Action Panel
        self.action_panel = QFrame()
        self.action_panel.setObjectName("Card")
        self.action_panel.setMinimumWidth(350)
        self.action_panel.setMaximumWidth(400)
        
        panel_layout = QVBoxLayout(self.action_panel)
        panel_layout.setContentsMargins(16, 16, 16, 16)
        panel_layout.setSpacing(12)
        
        self.panel_title = QLabel(tr("select_worker_hint"))
        self.panel_title.setObjectName("SectionTitle")
        self.panel_title.setAlignment(Qt.AlignCenter)
        self.panel_title.setWordWrap(True)
        panel_layout.addWidget(self.panel_title)
        
        # Tabs for different actions
        self.tabs = QTabWidget()
        
        # Tab 1: Quick Payment
        payment_tab = QWidget()
        payment_layout = QVBoxLayout(payment_tab)
        
        self.lbl_project = QLabel(f"{tr('project_optional')}:")
        self.combo_project = QComboBox()
        self.lbl_account = QLabel(f"{tr('expense_account')}:")
        self.combo_account = QComboBox()
        self.lbl_days = QLabel(f"{tr('days_count')}:")
        self.spin_days = QSpinBox()
        self.spin_days.setRange(1, 30)
        self.spin_days.setValue(1)
        self.spin_days.valueChanged.connect(self.calc_total)
        
        self.lbl_total = QLabel(f"{tr('total_amount')}: 0")
        
        # Get Theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        self.lbl_total.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {t['SUCCESS']};")
        self.lbl_total.setAlignment(Qt.AlignCenter)
        
        pay_btn = QPushButton(tr("pay_wages_btn"))
        pay_btn.setObjectName("BtnSuccess")
        pay_btn.clicked.connect(self.process_payment)
        
        payment_layout.addWidget(self.lbl_project)
        payment_layout.addWidget(self.combo_project)
        payment_layout.addWidget(self.lbl_account)
        payment_layout.addWidget(self.combo_account)
        payment_layout.addWidget(self.lbl_days)
        payment_layout.addWidget(self.spin_days)
        payment_layout.addSpacing(10)
        payment_layout.addWidget(self.lbl_total)
        payment_layout.addWidget(pay_btn)
        payment_layout.addStretch()
        
        self.tabs.addTab(payment_tab, tr("payment"))
        
        # Tab 2: Advances & Deductions
        adv_tab = QWidget()
        adv_layout = QVBoxLayout(adv_tab)
        
        btn_advance = QPushButton(f"💰 {tr('add_advance')}")
        btn_advance.setObjectName("BtnWarning")
        btn_advance.clicked.connect(lambda: self.add_advance_deduction(True))
        
        btn_deduction = QPushButton(f"➖ {tr('add_deduction')}")
        btn_deduction.setObjectName("BtnDanger")
        btn_deduction.clicked.connect(lambda: self.add_advance_deduction(False))
        
        btn_statement = QPushButton(f"📋 {tr('view_statement')}")
        btn_statement.setObjectName("BtnOutline")
        btn_statement.clicked.connect(self.view_statement)
        
        adv_layout.addWidget(btn_advance)
        adv_layout.addWidget(btn_deduction)
        adv_layout.addSpacing(20)
        adv_layout.addWidget(btn_statement)
        adv_layout.addStretch()
        
        self.tabs.addTab(adv_tab, tr("advances_deductions"))
        
        # Tab 3: Attendance
        att_tab = QWidget()
        att_layout = QVBoxLayout(att_tab)
        
        btn_record = QPushButton(f"📅 {tr('record_attendance')}")
        btn_record.setObjectName("BtnPrimary")
        btn_record.clicked.connect(self.record_attendance)
        
        att_layout.addWidget(btn_record)
        att_layout.addStretch()
        
        self.tabs.addTab(att_tab, tr("attendance"))
        
        self.tabs.setVisible(False)
        panel_layout.addWidget(self.tabs)
        
        # Worker actions
        actions_layout = QHBoxLayout()
        
        btn_edit = QPushButton(tr("edit"))
        btn_edit.setObjectName("BtnOutline")
        btn_edit.clicked.connect(self.edit_worker)
        
        btn_archive = QPushButton(tr("archive"))
        btn_archive.setObjectName("BtnDanger")
        btn_archive.clicked.connect(self.archive_worker)
        
        actions_layout.addWidget(btn_edit)
        actions_layout.addWidget(btn_archive)
        
        self.worker_actions = QWidget()
        self.worker_actions.setLayout(actions_layout)
        self.worker_actions.setVisible(False)
        panel_layout.addWidget(self.worker_actions)
        
        panel_layout.addStretch()
        
        splitter.addWidget(self.action_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        
        layout.addWidget(splitter)
        self.setLayout(layout)
        
        self.load_data()
        
    def load_data(self):
        db = DatabaseManager()
        
        # Load Workers
        self.workers = db.get_all_workers()
        self.categories = db.get_all_worker_categories()
        self.model = WorkersTableModel(self.workers, self.categories)
        
        # Setup proxy for filtering
        self.proxy_model = QSortFilterProxyModel()
        self.proxy_model.setSourceModel(self.model)
        self.proxy_model.setFilterCaseSensitivity(Qt.CaseInsensitive)
        self.proxy_model.setFilterKeyColumn(1)  # Filter by name
        
        self.table.setModel(self.proxy_model)
        
        # Load Active Projects for ComboBox
        self.projects = db.get_active_projects()
        self.combo_project.clear()
        for pid, name in self.projects:
            self.combo_project.addItem(name, pid)

        # Load Accounts
        all_accounts = db.get_all_accounts()
        self.accounts = [(acc[0], acc[1]) for acc in all_accounts]
        
        self.combo_account.clear()
        for acc_id, acc_name in self.accounts:
            self.combo_account.addItem(acc_name, acc_id)
    
    def filter_workers(self, text):
        self.proxy_model.setFilterFixedString(text)
        
    def on_row_select(self, index):
        source_index = self.proxy_model.mapToSource(index)
        row = source_index.row()
        self.selected_worker = self.workers[row]
        
        skill_map = {'Helper': 'مساعد', 'Craftsman': 'صنايعي', 'Master': 'أسطى'}
        skill = skill_map.get(self.selected_worker[6], self.selected_worker[6] or '')
        
        self.panel_title.setText(f"{self.selected_worker[1]}\n({self.selected_worker[2]} - {skill})")
        self.tabs.setVisible(True)
        self.worker_actions.setVisible(True)
        self.calc_total()
        
    def calc_total(self):
        if not self.selected_worker: return
        rate = self.selected_worker[3]
        days = self.spin_days.value()
        total = rate * days
        self.lbl_total.setText(f"{tr('total_amount')}: {total:,.0f}")
        
    def process_payment(self):
        if not self.selected_worker: return
        
        project_idx = self.combo_project.currentIndex()
        if project_idx < 0:
            QMessageBox.warning(self, tr("warning"), tr("err_no_active_projects"))
            return
            
        project_id = self.combo_project.itemData(project_idx)
        worker_id = self.selected_worker[0]
        worker_name = self.selected_worker[1]
        rate = self.selected_worker[3]
        days = self.spin_days.value()
        amount = rate * days
        
        account_idx = self.combo_account.currentIndex()
        if account_idx < 0:
            QMessageBox.warning(self, tr("warning"), tr("err_select_expense_account"))
            return
             
        account_id = self.combo_account.itemData(account_idx)
        
        db = DatabaseManager()
        desc = f"يوميات {worker_name} ({days} أيام)"
        
        try:
            db.process_worker_payment(worker_id, project_id, account_id, amount, desc)
            QMessageBox.information(self, tr("success"), tr("payment_success"))
            self.spin_days.setValue(1)
        except Exception as e:
            QMessageBox.critical(self, tr("error"), f"{tr('error')}: {e}")

    def add_worker(self):
        dialog = NewWorkerDialog(self)
        if dialog.exec() == QDialog.Accepted:
            self.load_data()
    
    def edit_worker(self):
        if not self.selected_worker: return
        dialog = NewWorkerDialog(self, self.selected_worker)
        if dialog.exec() == QDialog.Accepted:
            self.load_data()
            self.selected_worker = None
            self.tabs.setVisible(False)
            self.worker_actions.setVisible(False)
            self.panel_title.setText(tr("select_worker_hint"))
    
    def archive_worker(self):
        if not self.selected_worker: return
        
        reply = QMessageBox.question(
            self, tr("confirm"), tr("confirm_archive_worker"),
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            db = DatabaseManager()
            db.delete_worker(self.selected_worker[0])  # Soft delete
            self.load_data()
            self.selected_worker = None
            self.tabs.setVisible(False)
            self.worker_actions.setVisible(False)
            self.panel_title.setText(tr("select_worker_hint"))
    
    def add_advance_deduction(self, is_advance):
        if not self.selected_worker: return
        
        dlg = AdvanceDeductionDialog(
            self.selected_worker[0], 
            self.selected_worker[1],
            is_advance,
            self
        )
        if dlg.exec() == QDialog.Accepted:
            msg = tr("advance_added") if is_advance else tr("deduction_added")
            QMessageBox.information(self, tr("success"), msg)
    
    def view_statement(self):
        if not self.selected_worker: return
        dlg = WorkerStatementDialog(self.selected_worker[0], self)
        dlg.exec()
    
    def record_attendance(self):
        if not self.selected_worker: return
        dlg = AttendanceDialog(self.selected_worker[0], self.selected_worker[1], self)
        if dlg.exec() == QDialog.Accepted:
            QMessageBox.information(self, tr("success"), tr("attendance_recorded"))
    
    def manage_categories(self):
        dlg = CategoriesDialog(self)
        dlg.exec()
        self.load_data()  # Refresh in case categories changed

    def export_report(self):
        dlg = DateRangeDialog(self)
        if dlg.exec():
            start_date, end_date = dlg.get_dates()
            path, _ = QFileDialog.getSaveFileName(self, tr("wages_report"), "Workforce_Report.pdf", "PDF Files (*.pdf)")
            if not path: return
            
            conn = get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT w.name, w.role, SUM(t.amount)
                FROM workers w
                JOIN transactions t ON t.description LIKE '%' || w.name || '%'
                WHERE t.category = 'Wages' AND t.type = 'Expense' AND t.date BETWEEN ? AND ?
                GROUP BY w.id
            """, (start_date, end_date))
            
            rows = cursor.fetchall()
            conn.close()
            
            total_wages = sum(r[2] or 0 for r in rows)
            
            table_data = []
            for r in rows:
                if r[2]:
                    table_data.append([r[0], r[1], f"{r[2]:,.0f}"])
                
            sections = [
                {
                    'title': tr("wages_report"),
                    'type': 'kv_grid',
                    'data': {
                        tr("total_wages_paid"): f"{total_wages:,.2f} ج.م",
                        tr("period_summary"): f"{start_date} - {end_date}"
                    }
                },
                {
                    'title': tr("wages_details"),
                    'type': 'table',
                    'headers': [tr("workers_table_name"), tr("workers_table_role"), tr("total_paid")],
                    'data': table_data
                }
            ]
            
            gen = PDFReportGenerator(path)
            gen.generate_report(tr("wages_report"), (start_date, end_date), sections)
            QMessageBox.information(self, tr("success"), tr("report_exported_success"))
