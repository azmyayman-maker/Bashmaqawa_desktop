from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                               QComboBox, QDialog, QFormLayout, QMessageBox, QFrame)
from PySide6.QtCore import Qt
from src.presentation.viewmodels.project_viewmodel import ProjectViewModel

class ProjectsView(QWidget):
    def __init__(self):
        super().__init__()
        self.view_model = ProjectViewModel()
        self.setup_ui()
        self.setup_connections()
        
        # Initial Load
        self.view_model.load_projects()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Top Header Area
        header_layout = QHBoxLayout()
        
        title = QLabel("إدارة المشاريع")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: white;")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        self.add_btn = QPushButton("+ مشروع جديد")
        self.add_btn.setProperty("class", "primary-btn")
        self.add_btn.setCursor(Qt.PointingHandCursor)
        header_layout.addWidget(self.add_btn)
        
        layout.addLayout(header_layout)
        
        # Filter Bar
        filter_frame = QFrame()
        filter_frame.setProperty("class", "card")
        filter_layout = QHBoxLayout(filter_frame)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 بحث باسم المشروع أو العميل...")
        filter_layout.addWidget(self.search_input)
        
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All", "Active", "Pending", "Completed", "Paused"])
        filter_layout.addWidget(self.status_filter)
        
        layout.addWidget(filter_frame)

        # Projects Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["المشروع", "العميل", "الموقع", "تاريخ البدء", "الحالة", "إجراءات"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

    def setup_connections(self):
        self.view_model.projects_changed.connect(self.update_table)
        self.view_model.error_occurred.connect(self.show_error)
        
        self.add_btn.clicked.connect(self.show_add_dialog)
        self.search_input.textChanged.connect(self.on_filter_changed)
        self.status_filter.currentTextChanged.connect(self.on_filter_changed)

    def on_filter_changed(self):
        status = self.status_filter.currentText()
        text = self.search_input.text()
        self.view_model.filter_projects(status, text)

    def update_table(self, projects):
        self.table.setRowCount(0)
        for row, proj in enumerate(projects):
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(proj['name']))
            self.table.setItem(row, 1, QTableWidgetItem(proj['client_name'] or ""))
            self.table.setItem(row, 2, QTableWidgetItem(proj['location'] or ""))
            self.table.setItem(row, 3, QTableWidgetItem(proj['start_date'] or ""))
            
            # Status Badge
            status_item = QTableWidgetItem(proj['status'])
            status_color = "#10b981" if proj['status'] == "Active" else "#f59e0b"
            status_item.setForeground(Qt.white)
            status_item.setBackground(QFrame(style="background-color: {};".format(status_color)).palette().color(QFrame.Window)) # Simplified
            self.table.setItem(row, 4, status_item)
            
            # Actions (Delete for now)
            btn = QPushButton("🗑️")
            btn.setFixedSize(30, 30)
            btn.setStyleSheet("background: transparent; border: none; font-size: 16px;")
            btn.setCursor(Qt.PointingHandCursor)
            # Use closure to capture ID
            btn.clicked.connect(lambda checked, pid=proj['id']: self.confirm_delete(pid))
            self.table.setCellWidget(row, 5, btn)

    def show_add_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("إضافة مشروع جديد")
        dialog.setFixedSize(400, 500)
        dialog.setStyleSheet(self.styleSheet()) # Inherit theme
        
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        
        name = QLineEdit()
        client = QLineEdit()
        location = QLineEdit()
        area = QLineEdit("0")
        price = QLineEdit("0")
        status = QComboBox()
        status.addItems(["Active", "Pending", "Completed"])
        
        form.addRow("اسم المشروع:", name)
        form.addRow("العميل:", client)
        form.addRow("الموقع:", location)
        form.addRow("المساحة (م2):", area)
        form.addRow("سعر المتر:", price)
        form.addRow("الحالة:", status)
        
        layout.addLayout(form)
        
        save_btn = QPushButton("حفظ")
        save_btn.setProperty("class", "primary-btn")
        save_btn.clicked.connect(lambda: self.save_project(dialog, {
            "name": name.text(),
            "client_name": client.text(),
            "location": location.text(),
            "area_sqm": area.text(),
            "price_per_meter": price.text(),
            "status": status.currentText()
        }))
        layout.addWidget(save_btn)
        
        dialog.exec()

    def save_project(self, dialog, data):
        if not data['name']:
            QMessageBox.warning(dialog, "خطأ", "يجب إدخال اسم المشروع")
            return
        self.view_model.add_project(data)
        dialog.accept()

    def confirm_delete(self, project_id):
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل أنت متأكد من حذف هذا المشروع؟", 
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.view_model.delete_project(project_id)

    def show_error(self, message):
        QMessageBox.critical(self, "خطأ", message)
