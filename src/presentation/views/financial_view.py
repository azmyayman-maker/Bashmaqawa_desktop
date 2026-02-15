from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                               QFrame, QGridLayout, QDialog, QFormLayout, QComboBox, QLineEdit, QMessageBox)
from PySide6.QtCore import Qt
from src.presentation.viewmodels.financial_viewmodel import FinancialViewModel
from src.app.container import container

class AccountCard(QFrame):
    def __init__(self, name, balance, acc_type):
        super().__init__()
        self.setProperty("class", "card")
        layout = QVBoxLayout(self)
        
        name_lbl = QLabel(name)
        name_lbl.setStyleSheet("color: #94a3b8; font-size: 14px;")
        layout.addWidget(name_lbl)
        
        bal_lbl = QLabel(f"{balance:,.2f} ج.م")
        bal_lbl.setStyleSheet("color: white; font-size: 22px; font-weight: bold;")
        layout.addWidget(bal_lbl)
        
        type_lbl = QLabel(acc_type)
        type_lbl.setStyleSheet("color: #3b82f6; font-size: 12px;")
        layout.addWidget(type_lbl)

class FinancialView(QWidget):
    def __init__(self):
        super().__init__()
        self.view_model = FinancialViewModel()
        self.setup_ui()
        self.setup_connections()
        self.view_model.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30,30,30,30)
        
        # Header
        header = QHBoxLayout()
        title = QLabel("الإدارة المالية")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: white;")
        header.addWidget(title)
        header.addStretch()
        
        # New Transaction Button
        self.add_btn = QPushButton("+ معاملة جديدة")
        self.add_btn.setProperty("class", "primary-btn")
        header.addWidget(self.add_btn)
        layout.addLayout(header)
        
        # Accounts Grid
        self.accounts_layout = QGridLayout()
        layout.addLayout(self.accounts_layout)
        
        # Recent Transactions
        lbl = QLabel("آخر المعاملات")
        lbl.setStyleSheet("font-size: 18px; color: white; margin-top: 20px;")
        layout.addWidget(lbl)
        
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["التاريخ", "الوصف", "المبلغ", "النوع", "الحساب"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False) # Modern look
        layout.addWidget(self.table)

    def setup_connections(self):
        self.view_model.accounts_changed.connect(self.update_accounts)
        self.view_model.transactions_changed.connect(self.update_transactions)
        self.view_model.error_occurred.connect(self.show_error)
        self.add_btn.clicked.connect(self.show_add_dialog)

    def update_accounts(self, accounts):
        # clear grid
        for i in reversed(range(self.accounts_layout.count())): 
            self.accounts_layout.itemAt(i).widget().setParent(None)
            
        for i, acc in enumerate(accounts):
            card = AccountCard(acc['name'], acc['balance'], acc['type'])
            self.accounts_layout.addWidget(card, 0, i)

    def update_transactions(self, transactions):
        self.table.setRowCount(0)
        for row, t in enumerate(transactions):
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(t['date']))
            self.table.setItem(row, 1, QTableWidgetItem(t['description']))
            
            amount_item = QTableWidgetItem(f"{t['amount']:,.2f}")
            if t['type'] == 'Income':
                amount_item.setForeground(Qt.green)
            else:
                amount_item.setForeground(Qt.red)
                
            self.table.setItem(row, 2, amount_item)
            self.table.setItem(row, 3, QTableWidgetItem(t['type']))
            self.table.setItem(row, 4, QTableWidgetItem(t['account_name']))

    def show_add_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("معاملة جديدة")
        dialog.setStyleSheet(self.styleSheet())
        dialog.setFixedSize(400, 450)
        
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        
        # Fields
        t_type = QComboBox()
        t_type.addItems(["Expense", "Income"])
        
        amount = QLineEdit()
        desc = QLineEdit()
        
        # Accounts Combo
        acc_combo = QComboBox()
        accounts = container.resolve('AccountRepository').get_all()
        for acc in accounts:
            acc_combo.addItem(acc['name'], acc['id'])
            
        category = QComboBox()
        category.addItems(["Material", "Wages", "Equipment", "Deposit", "Other"])

        form.addRow("النوع:", t_type)
        form.addRow("الحساب:", acc_combo)
        form.addRow("المبلغ:", amount)
        form.addRow("الوصف:", desc)
        form.addRow("التصنيف:", category)
        
        layout.addLayout(form)
        
        save_btn = QPushButton("حفظ")
        save_btn.setProperty("class", "primary-btn")
        save_btn.clicked.connect(lambda: self.save_trans(dialog, {
            "type": t_type.currentText(),
            "account_id": acc_combo.currentData(),
            "amount": amount.text(),
            "description": desc.text(),
            "category": category.currentText(),
            "project_id": None # Global transaction for now
        }))
        layout.addWidget(save_btn)
        
        dialog.exec()

    def save_trans(self, dialog, data):
        if not data['amount']: return
        self.view_model.add_transaction(data)
        dialog.accept()

    def show_error(self, msg):
        QMessageBox.critical(self, "خطأ", msg)
