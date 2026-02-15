from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                               QDialog, QFormLayout, QLineEdit, QComboBox, QMessageBox)
from PySide6.QtCore import Qt
from src.presentation.viewmodels.worker_viewmodel import WorkerViewModel

class WorkforceView(QWidget):
    def __init__(self):
        super().__init__()
        self.view_model = WorkerViewModel()
        self.setup_ui()
        self.setup_connections()
        self.view_model.load_workers()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Header
        header = QHBoxLayout()
        title = QLabel("إدارة العمالة")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: white;")
        header.addWidget(title)
        header.addStretch()
        
        self.add_btn = QPushButton("+ عامل جديد")
        self.add_btn.setProperty("class", "primary-btn")
        header.addWidget(self.add_btn)
        layout.addLayout(header)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["الاسم", "الدور", "اليومية", "الهاتف", "إجراءات"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        layout.addWidget(self.table)

    def setup_connections(self):
        self.view_model.workers_changed.connect(self.update_table)
        self.view_model.error_occurred.connect(lambda e: QMessageBox.critical(self, "Error", e))
        self.add_btn.clicked.connect(self.show_add_dialog)

    def update_table(self, workers):
        self.table.setRowCount(0)
        for row, w in enumerate(workers):
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(w['name']))
            self.table.setItem(row, 1, QTableWidgetItem(w['role']))
            self.table.setItem(row, 2, QTableWidgetItem(f"{w['daily_rate']} ج.م"))
            self.table.setItem(row, 3, QTableWidgetItem(w['phone']))
            
            # Delete Btn
            btn = QPushButton("🗑️")
            btn.setFixedSize(30, 30)
            btn.setStyleSheet("background: transparent; border: none;")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked, wid=w['id']: self.view_model.delete_worker(wid))
            self.table.setCellWidget(row, 4, btn)

    def show_add_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("إضافة عامل")
        dialog.setStyleSheet(self.styleSheet())
        dialog.setFixedSize(400, 400)
        
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        
        name = QLineEdit()
        role = QComboBox()
        role.addItems(["صنايعي", "مساعد", "عامل", "مشرف"])
        rate = QLineEdit("150")
        phone = QLineEdit()
        
        form.addRow("الاسم:", name)
        form.addRow("الدور:", role)
        form.addRow("اليومية:", rate)
        form.addRow("الهاتف:", phone)
        
        layout.addLayout(form)
        
        save_btn = QPushButton("حفظ")
        save_btn.setProperty("class", "primary-btn")
        save_btn.clicked.connect(lambda: self.save_worker(dialog, {
            "name": name.text(),
            "role": role.currentText(),
            "daily_rate": rate.text(),
            "phone": phone.text()
        }))
        layout.addWidget(save_btn)
        
        dialog.exec()

    def save_worker(self, dialog, data):
        if not data['name']: return
        self.view_model.add_worker(data)
        dialog.accept()
