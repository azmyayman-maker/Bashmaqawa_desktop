from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QGridLayout, QPushButton, QTableView, QHeaderView, QDialog,
                               QLineEdit, QComboBox, QFormLayout, QMessageBox, QDateEdit, QFileDialog,
                               QSplitter, QTreeWidget, QTreeWidgetItem, QScrollArea, QTabWidget,
                               QTextEdit, QSpinBox)
from PySide6.QtCore import Qt, QAbstractTableModel, QDate, Signal, QSortFilterProxyModel
from PySide6.QtGui import QColor, QBrush, QCursor
from database.manager import DatabaseManager
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from ui.common_dialogs import DateRangeDialog
from utils.pdf_generator import PDFReportGenerator
from utils.translation import tr

# Import AI components (with fallback)
try:
    from ai.ollama.service import get_ollama_service
    from ai.ollama.worker import OllamaWorker
    from ai.ollama.prompts import (
        SYSTEM_PROMPTS, 
        build_expense_categorization_prompt
    )
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False


class StatCard(QFrame):
    def __init__(self, title, value, color, icon="💰"):
        super().__init__()
        self.setObjectName("Card")
        self.setMinimumHeight(100)
        self.setMaximumHeight(110)
        
        # Get theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        # Professional Styling
        self.setStyleSheet(f"""
            QFrame#Card {{
                background-color: {t['BG_CARD']};
                border-radius: 12px;
                border: 1px solid {t['BORDER']};
                border-left: 4px solid {color};
            }}
            QFrame#Card:hover {{
                border: 1px solid {color};
                border-left: 4px solid {color};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        
        # Header with Icon
        header = QHBoxLayout()
        header.setSpacing(10)
        lbl_icon = QLabel(icon)
        lbl_icon.setStyleSheet("font-size: 20px; border: none; background: transparent;")
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-size: 13px; font-weight: 600; border: none; background: transparent;")
        header.addWidget(lbl_icon)
        header.addWidget(lbl_title)
        header.addStretch()
        
        self.lbl_value = QLabel(value)
        self.lbl_value.setStyleSheet(f"color: {t['TEXT_PRIMARY']}; font-size: 24px; font-weight: bold; border: none; background: transparent;")
        
        layout.addLayout(header)
        layout.addWidget(self.lbl_value)
    
    def set_value(self, value):
        self.lbl_value.setText(value)


class AccountCard(QFrame):
    clicked = Signal(int)

    def __init__(self, account_id, name, acc_type, balance, category):
        super().__init__()
        self.account_id = account_id
        self.setObjectName("Card")
        self.setMinimumWidth(200)
        self.setMaximumWidth(280)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        
        icons = {"Bank": "🏦", "CashBox": "💶", "Wallet": "👛"}
        icon_char = icons.get(acc_type, "💰")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        
        # Top Row: Icon + Type
        top = QHBoxLayout()
        lbl_icon = QLabel(icon_char)
        lbl_icon.setStyleSheet("font-size: 28px;") 
        
        # Category badge
        cat_names = {'Asset': 'أصول', 'Liability': 'خصوم', 'Revenue': 'إيرادات', 'Expense': 'مصروفات'}
        lbl_cat = QLabel(cat_names.get(category, category))
        lbl_cat.setObjectName("BadgeInfo")
        
        top.addWidget(lbl_icon)
        top.addStretch()
        top.addWidget(lbl_cat)
        layout.addLayout(top)
        
        # Name
        lbl_name = QLabel(name)
        lbl_name.setStyleSheet("font-size: 15px; font-weight: bold; margin-top: 4px;")
        lbl_name.setWordWrap(True)
        layout.addWidget(lbl_name)
        
        # Type
        type_names = {'Bank': 'بنك', 'CashBox': 'خزنة', 'Wallet': 'محفظة'}
        lbl_type = QLabel(type_names.get(acc_type, acc_type))
        lbl_type.setStyleSheet("font-size: 12px; color: #64748B;")
        layout.addWidget(lbl_type)
        
        layout.addStretch()
        
        # Balance
        # Get theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        color = t['SUCCESS'] if balance >= 0 else t['DANGER']
        lbl_bal = QLabel(f"{balance:,.0f} ج.م")
        lbl_bal.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {color};") 
        layout.addWidget(lbl_bal)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.account_id)
        super().mousePressEvent(event)


class TransactionsTableModel(QAbstractTableModel):
    def __init__(self, transactions, show_actions=False):
        super().__init__()
        self._data = transactions
        self.show_actions = show_actions
        self.columns = [tr("date"), tr("account"), tr("description"), tr("category"), tr("amount"), tr("type")]
        if show_actions:
            self.columns.append(tr("actions"))

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
            
        t = self._data[index.row()]
        # (id, desc, amt, type, date, cat, acc_name)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return t[4]
            if col == 1: return t[6]
            if col == 2: return t[1]
            if col == 3: 
                cat_map = {'Material': 'مواد', 'Wages': 'أجور', 'Transport': 'نقل', 
                          'Fees': 'رسوم', 'Deposit': 'عربون', 'Other': 'أخرى'}
                return cat_map.get(t[5], t[5])
            if col == 4: return f"{t[2]:,.0f}"
            if col == 5: return "دخل" if t[3] == "Income" else "صرف"
            if col == 6 and self.show_actions:
                return "✏️ 🗑️"

        if role == Qt.ForegroundRole:
            if index.column() == 4 or index.column() == 5:
                # Get theme logic manually here or pass it in
                cfg = load_config()
                is_dark = cfg.get("theme") == "dark"
                t = DARK_THEME if is_dark else LIGHT_THEME
                return QBrush(QColor(t['SUCCESS'])) if t[3] == "Income" else QBrush(QColor(t['DANGER']))

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter
        
        if role == Qt.UserRole:
            return t[0]  # Return transaction ID

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class EditTransactionDialog(QDialog):
    """Dialog for editing an existing transaction."""
    def __init__(self, trans_id, parent=None):
        super().__init__(parent)
        self.trans_id = trans_id
        
        self.setWindowTitle(tr("edit_transaction"))
        self.resize(450, 350)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        # Load existing data
        db = DatabaseManager()
        # Get transaction details - we need a method for this
        # For now, we'll use the passed data
        
        self.amount = QLineEdit()
        self.type = QComboBox()
        self.type.addItems(["Income", "Expense"])
        self.category = QComboBox()
        self.category.addItems(["Material", "Wages", "Transport", "Fees", "Deposit", "Other"])
        self.desc = QLineEdit()
        
        # Load cost centers
        self.cost_center = QComboBox()
        self.cost_center.addItem("-- بدون --", None)
        
        form.addRow(f"{tr('trans_type')}:", self.type)
        form.addRow(f"{tr('category')}:", self.category)
        form.addRow(f"{tr('amount')}:", self.amount)
        form.addRow(f"{tr('description')}:", self.desc)
        form.addRow(f"{tr('cost_center')}:", self.cost_center)
        
        layout.addLayout(form)
        
        btn_save = QPushButton(tr("save_changes"))
        btn_save.setObjectName("BtnPrimary")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
    
    def set_data(self, amount, t_type, category, description):
        """Pre-fill data from caller."""
        self.amount.setText(str(amount))
        
        type_idx = self.type.findText(t_type)
        if type_idx >= 0: self.type.setCurrentIndex(type_idx)
        
        cat_idx = self.category.findText(category)
        if cat_idx >= 0: self.category.setCurrentIndex(cat_idx)
        
        self.desc.setText(description or '')
    
    def save(self):
        try:
            amount = float(self.amount.text())
        except ValueError:
            QMessageBox.warning(self, tr("error"), tr("err_invalid_numbers"))
            return
        
        db = DatabaseManager()
        try:
            db.update_transaction(
                self.trans_id,
                amount,
                self.category.currentText(),
                self.type.currentText(),
                self.desc.text(),
                self.cost_center.currentData()
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), str(e))


class AccountDetailsDialog(QDialog):
    def __init__(self, account_id, account_name, current_balance, parent=None):
        super().__init__(parent)
        self.account_id = account_id
        self.account_name = account_name
        self.setWindowTitle(f"{tr('account_details_title')}: {account_name}")
        self.resize(900, 600)
        
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header
        header = QHBoxLayout()
        lbl_name = QLabel(account_name)
        lbl_name.setStyleSheet("font-size: 20px; font-weight: bold;")
        
        lbl_bal = QLabel(f"{tr('current_balance')}: {current_balance:,.0f} ج.م")
        color = "#166534" if current_balance >= 0 else "#DC2626"
        lbl_bal.setStyleSheet(f"font-size: 18px; color: {color}; font-weight: bold;")
        
        btn_export = QPushButton(tr("export_statement"))
        btn_export.setObjectName("BtnSecondary")
        btn_export.clicked.connect(self.export_pdf)
        
        header.addWidget(lbl_name)
        header.addStretch()
        header.addWidget(lbl_bal)
        header.addSpacing(20)
        header.addWidget(btn_export)
        
        layout.addLayout(header)
        layout.addSpacing(10)
        
        # Table with edit/delete actions
        self.table = QTableView()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self.edit_transaction)
        layout.addWidget(self.table)
        
        # Action buttons
        btn_layout = QHBoxLayout()
        btn_delete = QPushButton(tr("delete_selected"))
        btn_delete.setObjectName("BtnDanger")
        btn_delete.clicked.connect(self.delete_transaction)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_delete)
        layout.addLayout(btn_layout)
        
        self.load_data()
        
    def load_data(self):
        db = DatabaseManager()
        self.transactions = db.get_account_transactions(self.account_id)
        self.model = TransactionsTableModel(self.transactions, show_actions=False)
        self.table.setModel(self.model)

    def edit_transaction(self, index):
        trans = self.transactions[index.row()]
        # trans: (id, desc, amt, type, date, cat, '')
        
        dlg = EditTransactionDialog(trans[0], self)
        dlg.set_data(trans[2], trans[3], trans[5], trans[1])
        
        if dlg.exec() == QDialog.Accepted:
            self.load_data()
            QMessageBox.information(self, tr("success"), tr("transaction_updated"))
    
    def delete_transaction(self):
        index = self.table.currentIndex()
        if not index.isValid():
            QMessageBox.warning(self, tr("warning"), tr("select_transaction"))
            return
        
        trans = self.transactions[index.row()]
        
        reply = QMessageBox.question(
            self, tr("confirm"), tr("confirm_delete_transaction"),
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            db = DatabaseManager()
            try:
                db.delete_transaction(trans[0])
                self.load_data()
                QMessageBox.information(self, tr("success"), tr("transaction_deleted"))
            except Exception as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def export_pdf(self):
        dlg = DateRangeDialog(self)
        if dlg.exec():
            start, end = dlg.get_dates()
            path, _ = QFileDialog.getSaveFileName(self, tr("export_statement"), 
                f"Account_{self.account_name}_{start}_{end}.pdf", "PDF Files (*.pdf)")
            if not path: return
            
            filtered = [t for t in self.transactions if start <= (t[4] or '') <= end]
            
            table_data = []
            total_in = 0
            total_out = 0
            
            for t in filtered:
                amount = t[2]
                type_ = t[3]
                
                in_val = amount if type_ == "Income" else 0
                out_val = amount if type_ == "Expense" else 0
                
                total_in += in_val
                total_out += out_val
                
                table_data.append([t[4], t[1], t[5], f"{in_val:,.0f}", f"{out_val:,.0f}"])
                
            sections = [
                {
                    'title': tr("period_summary"),
                    'type': 'kv_grid',
                    'data': {
                        tr("total_receipts"): f"{total_in:,.2f}",
                        tr("total_payments"): f"{total_out:,.2f}",
                        tr("net_movement"): f"{total_in - total_out:,.2f}"
                    }
                },
                {
                    'title': tr("trans_details"),
                    'type': 'table',
                    'headers': [tr("date"), tr("description"), tr("category"), tr("Income"), tr("Expense")],
                    'data': table_data
                }
            ]
            
            gen = PDFReportGenerator(path)
            gen.generate_report(f"{tr('account_statement')}: {self.account_name}", (start, end), sections)
            QMessageBox.information(self, tr("success"), tr("report_exported_success"))


class NewAccountDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("add_account_title"))
        self.resize(400, 280)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        self.acc_name = QLineEdit()
        self.acc_type = QComboBox()
        self.acc_type.addItems(["CashBox", "Bank", "Wallet"])
        self.acc_balance = QLineEdit()
        self.details = QLineEdit()
        
        self.category = QComboBox()
        self.category.addItem("أصول", "Asset")
        self.category.addItem("خصوم", "Liability")
        self.category.addItem("إيرادات", "Revenue")
        self.category.addItem("مصروفات", "Expense")
        
        form.addRow(f"{tr('account_name')}:", self.acc_name)
        form.addRow(f"{tr('type')}:", self.acc_type)
        form.addRow(f"{tr('account_category')}:", self.category)
        form.addRow(f"{tr('opening_balance')}:", self.acc_balance)
        form.addRow(f"{tr('extra_details')}:", self.details)
        
        layout.addLayout(form)
        
        btn_save = QPushButton(tr("save_account"))
        btn_save.setObjectName("BtnSuccess")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
        
    def save(self):
        name = self.acc_name.text()
        acc_type = self.acc_type.currentText()
        try:
            balance = float(self.acc_balance.text() or 0)
        except ValueError:
            QMessageBox.warning(self, tr("error"), tr("err_invalid_numbers"))
            return
            
        if not name:
            QMessageBox.warning(self, tr("error"), tr("err_account_name"))
            return

        db = DatabaseManager()
        try:
            db.add_account(name, acc_type, balance, self.details.text(), None, self.category.currentData())
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), f"{tr('error')}: {e}")


class NewTransactionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("add_trans_title"))
        self.resize(450, 450)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        self.project = QComboBox()
        self.project.addItem("-- بدون مشروع --", None)
        self.account = QComboBox()
        self.amount = QLineEdit()
        self.type = QComboBox()
        self.type.addItems(["Income", "Expense"])
        self.category = QComboBox()
        self.category.addItems(["Material", "Wages", "Transport", "Fees", "Deposit", "Other"])
        self.desc = QLineEdit()
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        
        self.cost_center = QComboBox()
        self.cost_center.addItem("-- بدون مركز تكلفة --", None)
        
        # Load Data
        db = DatabaseManager()
        
        projects = db.get_active_projects()
        for pid, name in projects:
            self.project.addItem(name, pid)
        
        # When project changes, update cost centers
        self.project.currentIndexChanged.connect(self.update_cost_centers)
            
        accounts = db.get_all_accounts()
        for aid, name, _, _, _, _, _ in accounts:
            self.account.addItem(name, aid)
        
        form.addRow(f"{tr('project_optional')}:", self.project)
        form.addRow(f"{tr('cost_center')}:", self.cost_center)
        form.addRow(f"{tr('account')}:", self.account)
        form.addRow(f"{tr('trans_type')}:", self.type)
        
        # Category row with AI suggest button
        cat_layout = QHBoxLayout()
        cat_layout.addWidget(self.category)
        
        if AI_AVAILABLE:
            self.ai_suggest_btn = QPushButton("🤖 اقتراح")
            self.ai_suggest_btn.setFixedWidth(80)
            self.ai_suggest_btn.setStyleSheet("background-color: #8B5CF6; color: white; padding: 4px 8px;")
            self.ai_suggest_btn.clicked.connect(self.suggest_category)
            cat_layout.addWidget(self.ai_suggest_btn)
            self.ai_worker = None
        
        form.addRow(f"{tr('category')}:", cat_layout)
        form.addRow(f"{tr('amount')}:", self.amount)
        form.addRow(f"{tr('description')}:", self.desc)
        form.addRow(f"{tr('date')}:", self.date_edit)
        
        layout.addLayout(form)
        
        btn_save = QPushButton(tr("save_trans"))
        btn_save.setObjectName("BtnPrimary")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
    
    def update_cost_centers(self):
        self.cost_center.clear()
        self.cost_center.addItem("-- بدون مركز تكلفة --", None)
        
        project_id = self.project.currentData()
        if project_id:
            db = DatabaseManager()
            centers = db.get_cost_centers_by_project(project_id)
            for c in centers:
                # (id, project_id, name, budget, spent)
                self.cost_center.addItem(c[2], c[0])
        
    def save(self):
        try:
            amount = float(self.amount.text())
        except ValueError:
            QMessageBox.warning(self, tr("error"), tr("err_invalid_numbers"))
            return
            
        acc_idx = self.account.currentIndex()
        if acc_idx < 0: 
            QMessageBox.warning(self, tr("error"), tr("err_select_account"))
            return
        acc_id = self.account.itemData(acc_idx)
        
        proj_id = self.project.currentData()
        cost_center_id = self.cost_center.currentData()
        
        db = DatabaseManager()
        try:
            db.add_transaction(
                proj_id, acc_id, amount, 
                self.category.currentText(), 
                self.type.currentText(), 
                self.desc.text(), 
                self.date_edit.date().toString("yyyy-MM-dd"),
                cost_center_id
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), f"{tr('error')}: {e}")
    
    def suggest_category(self):
        """Use AI to suggest expense category based on description."""
        desc = self.desc.text().strip()
        if not desc:
            QMessageBox.information(self, "تلميح", "أدخل وصف المعاملة أولاً للحصول على اقتراح")
            return
        
        try:
            amount = float(self.amount.text() or 0)
        except ValueError:
            amount = 0
        
        self.ai_suggest_btn.setEnabled(False)
        self.ai_suggest_btn.setText("...")
        
        try:
            cfg = load_config()
            service = get_ollama_service(cfg)
            
            if not service.is_available():
                QMessageBox.warning(self, "تنبيه", "خادم Ollama غير متاح")
                self._reset_suggest_btn()
                return
            
            self.ai_worker = OllamaWorker(service)
            self.ai_worker.response_ready.connect(self._on_category_suggested)
            self.ai_worker.error_occurred.connect(self._on_suggest_error)
            
            prompt = build_expense_categorization_prompt(desc, amount)
            self.ai_worker.generate_async(
                prompt=prompt,
                system=SYSTEM_PROMPTS["financial"],
                temperature=0.3  # Lower temp for more deterministic categorization
            )
            
        except Exception as e:
            QMessageBox.warning(self, "خطأ", str(e)[:50])
            self._reset_suggest_btn()
    
    def _on_category_suggested(self, response: str):
        """Handle AI category suggestion."""
        self._reset_suggest_btn()
        
        # Map Arabic/English category names to internal keys
        category_map = {
            "مواد بناء": "Material", "مواد": "Material", "material": "Material",
            "أجور عمالة": "Wages", "أجور": "Wages", "wages": "Wages",
            "نقل ومواصلات": "Transport", "نقل": "Transport", "transport": "Transport",
            "معدات وأدوات": "Fees", "معدات": "Fees", "fees": "Fees",
            "مصروفات إدارية": "Other", "إدارية": "Other",
            "صيانة": "Other", "maintenance": "Other",
            "أخرى": "Other", "other": "Other",
            "عربون": "Deposit", "deposit": "Deposit",
        }
        
        response_lower = response.strip().lower()
        
        # Find matching category
        for key, value in category_map.items():
            if key.lower() in response_lower:
                idx = self.category.findText(value)
                if idx >= 0:
                    self.category.setCurrentIndex(idx)
                    return
        
        # If no match, try default
        QMessageBox.information(self, "اقتراح", f"الاقتراح: {response[:50]}")
    
    def _on_suggest_error(self, error: str):
        """Handle AI suggestion error."""
        self._reset_suggest_btn()
        QMessageBox.warning(self, "خطأ", error[:50])
    
    def _reset_suggest_btn(self):
        """Reset the suggest button state."""
        if hasattr(self, 'ai_suggest_btn'):
            self.ai_suggest_btn.setEnabled(True)
            self.ai_suggest_btn.setText("🤖 اقتراح")


class FinancialView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        # --- Header ---
        header = QHBoxLayout()
        title = QLabel(tr("financial_title"))
        title.setObjectName("PageTitle")
        
        btns_layout = QHBoxLayout()
        btns_layout.setSpacing(8)
        
        report_btn = QPushButton(tr("financial_global_report"))
        report_btn.setObjectName("BtnSecondary")
        report_btn.clicked.connect(self.export_global_report)
        
        add_acc_btn = QPushButton(tr("add_account"))
        add_acc_btn.setObjectName("BtnOutline")
        add_acc_btn.clicked.connect(self.add_account)
        
        add_trans_btn = QPushButton(tr("add_transaction"))
        add_trans_btn.setObjectName("BtnPrimary")
        add_trans_btn.clicked.connect(self.add_transaction)
        
        btns_layout.addWidget(report_btn)
        btns_layout.addWidget(add_acc_btn)
        btns_layout.addWidget(add_trans_btn)
        
        header.addWidget(title)
        header.addStretch()
        header.addLayout(btns_layout)
        layout.addLayout(header)
        
        # --- Stats Row ---
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        self.stat_total = StatCard(tr("total_liquidity"), "0 ج.م", t["PRIMARY"], "💵")
        self.stat_bank = StatCard(tr("bank_balances"), "0 ج.م", t["PRIMARY_LIGHT"], "🏦")
        self.stat_cash = StatCard(tr("cash_balances"), "0 ج.م", t["SUCCESS"], "💶")
        self.stat_wallet = StatCard(tr("wallet_balances"), "0 ج.م", t["ACCENT_PURPLE"], "👛")
        
        stats_layout.addWidget(self.stat_total)
        stats_layout.addWidget(self.stat_bank)
        stats_layout.addWidget(self.stat_cash)
        stats_layout.addWidget(self.stat_wallet)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        
        # --- Tabs for Accounts and Transactions ---
        self.tabs = QTabWidget()
        
        # Tab 1: Accounts
        accounts_tab = QWidget()
        acc_layout = QVBoxLayout(accounts_tab)
        acc_layout.setContentsMargins(0, 16, 0, 0)
        
        # Category filter
        filter_layout = QHBoxLayout()
        self.cat_filter = QComboBox()
        self.cat_filter.addItem(tr("all_accounts"), None)
        self.cat_filter.addItem("أصول", "Asset")
        self.cat_filter.addItem("خصوم", "Liability")
        self.cat_filter.addItem("إيرادات", "Revenue")
        self.cat_filter.addItem("مصروفات", "Expense")
        self.cat_filter.currentIndexChanged.connect(self.refresh_data)
        filter_layout.addWidget(QLabel(tr("filter_by_category") + ":"))
        filter_layout.addWidget(self.cat_filter)
        filter_layout.addStretch()
        acc_layout.addLayout(filter_layout)
        
        # Accounts grid
        accounts_scroll = QScrollArea()
        accounts_scroll.setWidgetResizable(True)
        accounts_scroll.setFrameShape(QFrame.NoFrame)
        
        accounts_container = QWidget()
        self.accounts_layout = QGridLayout(accounts_container)
        self.accounts_layout.setAlignment(Qt.AlignRight | Qt.AlignTop)
        self.accounts_layout.setSpacing(16)
        
        accounts_scroll.setWidget(accounts_container)
        acc_layout.addWidget(accounts_scroll)
        
        self.tabs.addTab(accounts_tab, tr("accounts_title"))
        
        # Tab 2: Recent Transactions
        trans_tab = QWidget()
        trans_layout = QVBoxLayout(trans_tab)
        trans_layout.setContentsMargins(0, 16, 0, 0)
        
        self.trans_table = QTableView()
        self.trans_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.trans_table.setAlternatingRowColors(True)
        self.trans_table.verticalHeader().setVisible(False)
        self.trans_table.setSortingEnabled(True)
        self.trans_table.doubleClicked.connect(self.edit_transaction)
        trans_layout.addWidget(self.trans_table)
        
        # Delete button
        btn_layout = QHBoxLayout()
        btn_delete = QPushButton(tr("delete_selected"))
        btn_delete.setObjectName("BtnDanger")
        btn_delete.clicked.connect(self.delete_transaction)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_delete)
        trans_layout.addLayout(btn_layout)
        
        self.tabs.addTab(trans_tab, tr("recent_transactions"))
        
        layout.addWidget(self.tabs)
        
        self.setLayout(layout)
        self.refresh_data()
        
    def refresh_data(self):
        db = DatabaseManager()
        
        # Get filter
        cat_filter = self.cat_filter.currentData()
        
        # 1. Accounts
        if cat_filter:
            accounts = db.get_accounts_by_category(cat_filter)
        else:
            accounts = db.get_all_accounts()
        
        # Clear existing accounts
        while self.accounts_layout.count():
            child = self.accounts_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
                
        total_balance = 0
        bank_balance = 0
        cash_balance = 0
        wallet_balance = 0

        row, col = 0, 0
        for acc in accounts:
            # (id, name, type, balance, details, parent_id, category)
            category = acc[6] if len(acc) > 6 else 'Asset'
            card = AccountCard(acc[0], acc[1], acc[2], acc[3], category)
            card.clicked.connect(self.show_account_details)
            self.accounts_layout.addWidget(card, row, col)
            
            total_balance += acc[3]
            if acc[2] == "Bank": bank_balance += acc[3]
            elif acc[2] == "Wallet": wallet_balance += acc[3]
            else: cash_balance += acc[3]

            col += 1
            if col > 3: 
                col = 0
                row += 1
                
        # Update Stats
        self.stat_total.set_value(f"{total_balance:,.0f} ج.م")
        self.stat_bank.set_value(f"{bank_balance:,.0f} ج.م")
        self.stat_cash.set_value(f"{cash_balance:,.0f} ج.م")
        self.stat_wallet.set_value(f"{wallet_balance:,.0f} ج.م")
        
        # Recent Transactions
        self.transactions = db.get_recent_transactions(50)
        
        self.trans_model = TransactionsTableModel(self.transactions)
        self.proxy_model = QSortFilterProxyModel()
        self.proxy_model.setSourceModel(self.trans_model)
        self.trans_table.setModel(self.proxy_model)

    def add_account(self):
        if NewAccountDialog(self).exec() == QDialog.Accepted:
            self.refresh_data()
            
    def add_transaction(self):
        if NewTransactionDialog(self).exec() == QDialog.Accepted:
            self.refresh_data()

    def show_account_details(self, account_id):
        db = DatabaseManager()
        accounts = db.get_all_accounts()
        target_acc = next((a for a in accounts if a[0] == account_id), None)
        if target_acc:
            dlg = AccountDetailsDialog(account_id, target_acc[1], target_acc[3], self)
            dlg.exec()
            self.refresh_data()
    
    def edit_transaction(self, index):
        source_index = self.proxy_model.mapToSource(index)
        trans = self.transactions[source_index.row()]
        
        dlg = EditTransactionDialog(trans[0], self)
        dlg.set_data(trans[2], trans[3], trans[5], trans[1])
        
        if dlg.exec() == QDialog.Accepted:
            self.refresh_data()
            QMessageBox.information(self, tr("success"), tr("transaction_updated"))
    
    def delete_transaction(self):
        index = self.trans_table.currentIndex()
        if not index.isValid():
            QMessageBox.warning(self, tr("warning"), tr("select_transaction"))
            return
        
        source_index = self.proxy_model.mapToSource(index)
        trans = self.transactions[source_index.row()]
        
        reply = QMessageBox.question(
            self, tr("confirm"), tr("confirm_delete_transaction"),
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            db = DatabaseManager()
            try:
                db.delete_transaction(trans[0])
                self.refresh_data()
                QMessageBox.information(self, tr("success"), tr("transaction_deleted"))
            except Exception as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def export_global_report(self):
        dlg = DateRangeDialog(self)
        if dlg.exec():
            start, end = dlg.get_dates()
            path, _ = QFileDialog.getSaveFileName(self, tr("financial_global_report"), 
                f"Financial_Report_{start}_{end}.pdf", "PDF Files (*.pdf)")
            if not path: return
            
            db = DatabaseManager()
            transactions = db.get_transactions_by_date_range(start, end)
            
            total_income = sum(t[2] for t in transactions if t[3] == 'Income')
            total_expense = sum(t[2] for t in transactions if t[3] == 'Expense')
            
            table_data = []
            for t in transactions:
                table_data.append([t[4], t[6], t[5], t[1], f"{t[2]:,.0f}", 
                                 "مقبوضات" if t[3]=="Income" else "مدفوعات"])

            sections = [
                {
                    'title': tr("financial_summary"),
                    'type': 'kv_grid',
                    'data': {
                        tr("total_income"): f"{total_income:,.2f}",
                        tr("total_expense"): f"{total_expense:,.2f}",
                        tr("net_profit"): f"{total_income - total_expense:,.2f}"
                    }
                },
                {
                    'title': tr("trans_details"),
                    'type': 'table',
                    'headers': [tr("date"), tr("account"), tr("category"), tr("description"), tr("amount"), tr("type")],
                    'data': table_data
                }
            ]
            
            gen = PDFReportGenerator(path)
            gen.generate_report(tr("financial_global_report"), (start, end), sections)
            QMessageBox.information(self, tr("success"), tr("report_exported_success"))
