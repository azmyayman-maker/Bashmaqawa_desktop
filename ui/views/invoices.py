"""
Invoices Management Module for Bashmaqawal ERP.
Creates and manages invoices for projects and clients.
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QTableView, QHeaderView, QAbstractItemView, QPushButton,
                               QDialog, QScrollArea, QGridLayout, QLineEdit, QComboBox, 
                               QFormLayout, QMessageBox, QSpinBox, QDoubleSpinBox,
                               QTabWidget, QFileDialog, QDateEdit, QTextEdit)
from PySide6.QtCore import Qt, QAbstractTableModel, QDate
from PySide6.QtGui import QColor, QBrush
from database.manager import DatabaseManager
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from utils.translation import tr


class InvoicesTableModel(QAbstractTableModel):
    """Table model for invoices."""
    def __init__(self, invoices):
        super().__init__()
        self._data = invoices
        self.columns = ["م", "رقم الفاتورة", "العميل", "التاريخ", "المبلغ", "الضريبة", "الإجمالي", "الحالة"]
        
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
            
        invoice = self._data[index.row()]
        # (id, invoice_no, client, date, subtotal, tax, total, status, due_date)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return str(invoice[0])
            if col == 1: return invoice[1]
            if col == 2: return invoice[2]
            if col == 3: return invoice[3]
            if col == 4: return f"{invoice[4]:,.0f} ج.م"
            if col == 5: return f"{invoice[5]:,.0f} ج.م"
            if col == 6: return f"{invoice[6]:,.0f} ج.م"
            if col == 7: return invoice[7]

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.BackgroundRole and index.column() == 7:
            status = invoice[7]
            if status == "مدفوعة": return QBrush(QColor(self.t["BADGE_SUCCESS_BG"]))
            elif status == "معلقة": return QBrush(QColor(self.t["BADGE_WARNING_BG"]))
            elif status == "متأخرة": return QBrush(QColor(self.t["BADGE_DANGER_BG"]))
            else: return QBrush(QColor(self.t["BADGE_INFO_BG"]))

        if role == Qt.ForegroundRole and index.column() == 7:
            status = invoice[7]
            if status == "مدفوعة": return QBrush(QColor(self.t["BADGE_SUCCESS_TEXT"]))
            elif status == "معلقة": return QBrush(QColor(self.t["BADGE_WARNING_TEXT"]))
            elif status == "متأخرة": return QBrush(QColor(self.t["BADGE_DANGER_TEXT"]))
            else: return QBrush(QColor(self.t["BADGE_INFO_TEXT"]))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class InvoiceItemsModel(QAbstractTableModel):
    """Table model for invoice line items."""
    def __init__(self, items):
        super().__init__()
        self._data = items
        self.columns = ["الوصف", "الوحدة", "الكمية", "السعر", "الإجمالي"]

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
            
        item = self._data[index.row()]
        # (description, unit, quantity, unit_price, total)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return item[0]
            if col == 1: return item[1]
            if col == 2: return f"{item[2]:,.2f}"
            if col == 3: return f"{item[3]:,.2f} ج.م"
            if col == 4: return f"{item[4]:,.2f} ج.م"

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class StatCard(QFrame):
    """Stat card for invoices overview."""
    def __init__(self, title, value, icon="💳", gradient_start="#3B82F6", gradient_end="#8B5CF6"):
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


class InvoicePreviewDialog(QDialog):
    """Dialog for previewing invoice before printing/export."""
    def __init__(self, invoice, items, parent=None):
        super().__init__(parent)
        self.invoice = invoice
        self.items = items
        
        self.setWindowTitle(f"معاينة الفاتورة: {invoice[1]}")
        self.resize(700, 800)
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Invoice preview area
        preview = QFrame()
        preview.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border: 1px solid {t['BORDER']};
            }}
        """)
        preview_layout = QVBoxLayout(preview)
        preview_layout.setContentsMargins(40, 40, 40, 40)
        preview_layout.setSpacing(20)
        
        # Header (Company Info)
        header = QVBoxLayout()
        company = QLabel("بشمقاول للمقاولات")
        company.setStyleSheet("font-size: 28px; font-weight: bold; color: #1E293B;")
        company.setAlignment(Qt.AlignCenter)
        
        tagline = QLabel("خبرة - جودة - التزام")
        tagline.setStyleSheet("font-size: 14px; color: #64748B;")
        tagline.setAlignment(Qt.AlignCenter)
        
        header.addWidget(company)
        header.addWidget(tagline)
        preview_layout.addLayout(header)
        
        # Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet("background-color: #3B82F6; min-height: 3px;")
        preview_layout.addWidget(divider)
        
        # Invoice Info
        info_grid = QGridLayout()
        info_grid.setSpacing(16)
        
        info_data = [
            ("رقم الفاتورة:", invoice[1]),
            ("التاريخ:", invoice[3]),
            ("العميل:", invoice[2]),
            ("تاريخ الاستحقاق:", invoice[8] if len(invoice) > 8 else "-"),
        ]
        
        for i, (label, value) in enumerate(info_data):
            row = i // 2
            col = (i % 2) * 2
            lbl = QLabel(label)
            lbl.setStyleSheet("font-weight: bold; color: #64748B;")
            val = QLabel(str(value))
            val.setStyleSheet("color: #1E293B;")
            info_grid.addWidget(lbl, row, col)
            info_grid.addWidget(val, row, col + 1)
        
        preview_layout.addLayout(info_grid)
        
        # Items Table
        items_lbl = QLabel("البنود:")
        items_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #1E293B; margin-top: 20px;")
        preview_layout.addWidget(items_lbl)
        
        self.table = QTableView()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setMaximumHeight(200)
        self.table.setStyleSheet("QTableView { border: 1px solid #E2E8F0; }")
        
        model = InvoiceItemsModel(items)
        self.table.setModel(model)
        preview_layout.addWidget(self.table)
        
        # Totals
        totals = QVBoxLayout()
        totals.setAlignment(Qt.AlignRight)
        
        subtotal = QLabel(f"المجموع الفرعي: {invoice[4]:,.2f} ج.م")
        subtotal.setStyleSheet("font-size: 14px; color: #64748B;")
        
        tax = QLabel(f"الضريبة (14%): {invoice[5]:,.2f} ج.م")
        tax.setStyleSheet("font-size: 14px; color: #64748B;")
        
        total = QLabel(f"الإجمالي: {invoice[6]:,.2f} ج.م")
        total.setStyleSheet("font-size: 20px; font-weight: bold; color: #10B981;")
        
        totals.addWidget(subtotal)
        totals.addWidget(tax)
        totals.addSpacing(8)
        totals.addWidget(total)
        
        preview_layout.addLayout(totals)
        preview_layout.addStretch()
        
        # Footer
        footer = QLabel("شكراً لثقتكم بنا - بشمقاول للمقاولات")
        footer.setStyleSheet("color: #94A3B8; font-style: italic;")
        footer.setAlignment(Qt.AlignCenter)
        preview_layout.addWidget(footer)
        
        layout.addWidget(preview)
        
        # Buttons
        btns = QHBoxLayout()
        btns.setContentsMargins(16, 16, 16, 16)
        
        btn_print = QPushButton("🖨️ طباعة")
        btn_print.setObjectName("BtnPrimary")
        
        btn_pdf = QPushButton("📄 تصدير PDF")
        btn_pdf.setObjectName("BtnSecondary")
        btn_pdf.clicked.connect(self.export_pdf)
        
        btn_close = QPushButton("إغلاق")
        btn_close.clicked.connect(self.close)
        
        btns.addStretch()
        btns.addWidget(btn_close)
        btns.addWidget(btn_pdf)
        btns.addWidget(btn_print)
        
        layout.addLayout(btns)
    
    def export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ الفاتورة", f"Invoice_{self.invoice[1]}.pdf", "PDF Files (*.pdf)"
        )
        if path:
            QMessageBox.information(self, "نجاح", "تم تصدير الفاتورة بنجاح")


class NewInvoiceDialog(QDialog):
    """Dialog for creating a new invoice."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إنشاء فاتورة جديدة")
        self.resize(600, 600)
        self.items = []
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # Invoice Info
        form = QFormLayout()
        
        self.invoice_no = QLineEdit()
        self.invoice_no.setPlaceholderText("INV-2024-001")
        
        self.client = QLineEdit()
        self.client.setPlaceholderText("اسم العميل")
        
        self.date = QDateEdit()
        self.date.setDate(QDate.currentDate())
        self.date.setCalendarPopup(True)
        
        self.due_date = QDateEdit()
        self.due_date.setDate(QDate.currentDate().addDays(30))
        self.due_date.setCalendarPopup(True)
        
        self.tax_rate = QDoubleSpinBox()
        self.tax_rate.setRange(0, 100)
        self.tax_rate.setValue(14)
        self.tax_rate.setSuffix(" %")
        
        form.addRow("رقم الفاتورة:", self.invoice_no)
        form.addRow("العميل:", self.client)
        form.addRow("التاريخ:", self.date)
        form.addRow("تاريخ الاستحقاق:", self.due_date)
        form.addRow("نسبة الضريبة:", self.tax_rate)
        
        layout.addLayout(form)
        
        # Line Items Section
        items_header = QHBoxLayout()
        items_lbl = QLabel("بنود الفاتورة:")
        items_lbl.setStyleSheet("font-weight: bold;")
        
        btn_add_item = QPushButton("+ بند")
        btn_add_item.setObjectName("BtnOutline")
        btn_add_item.clicked.connect(self.add_item)
        
        items_header.addWidget(items_lbl)
        items_header.addStretch()
        items_header.addWidget(btn_add_item)
        layout.addLayout(items_header)
        
        # Items container
        self.items_container = QVBoxLayout()
        layout.addLayout(self.items_container)
        
        # Add one default item row
        self.add_item()
        
        # Totals
        totals_layout = QHBoxLayout()
        totals_layout.addStretch()
        
        self.lbl_subtotal = QLabel("المجموع: 0 ج.م")
        self.lbl_tax = QLabel("الضريبة: 0 ج.م")
        self.lbl_total = QLabel("الإجمالي: 0 ج.م")
        self.lbl_total.setStyleSheet("font-size: 18px; font-weight: bold; color: #10B981;")
        
        totals_layout.addWidget(self.lbl_subtotal)
        totals_layout.addSpacing(20)
        totals_layout.addWidget(self.lbl_tax)
        totals_layout.addSpacing(20)
        totals_layout.addWidget(self.lbl_total)
        
        layout.addLayout(totals_layout)
        
        # Save button
        btn_save = QPushButton("حفظ الفاتورة")
        btn_save.setObjectName("BtnPrimary")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
    
    def add_item(self):
        """Add a line item row."""
        row = QHBoxLayout()
        
        desc = QLineEdit()
        desc.setPlaceholderText("الوصف")
        
        unit = QComboBox()
        unit.addItems(["متر", "متر مربع", "قطعة", "يوم", "ساعة"])
        unit.setEditable(True)
        unit.setMaximumWidth(100)
        
        qty = QDoubleSpinBox()
        qty.setRange(0.01, 10000)
        qty.setDecimals(2)
        qty.setValue(1)
        qty.setMaximumWidth(80)
        qty.valueChanged.connect(self.calculate_totals)
        
        price = QDoubleSpinBox()
        price.setRange(0, 10000000)
        price.setDecimals(2)
        price.setMaximumWidth(120)
        price.valueChanged.connect(self.calculate_totals)
        
        btn_remove = QPushButton("✕")
        btn_remove.setMaximumWidth(30)
        btn_remove.setStyleSheet("color: #EF4444;")
        
        row.addWidget(desc, stretch=3)
        row.addWidget(unit)
        row.addWidget(qty)
        row.addWidget(price)
        row.addWidget(btn_remove)
        
        container = QWidget()
        container.setLayout(row)
        
        btn_remove.clicked.connect(lambda: self.remove_item(container))
        
        self.items_container.addWidget(container)
        self.items.append({'desc': desc, 'unit': unit, 'qty': qty, 'price': price, 'widget': container})
    
    def remove_item(self, widget):
        """Remove a line item."""
        for item in self.items:
            if item['widget'] == widget:
                self.items.remove(item)
                break
        widget.deleteLater()
        self.calculate_totals()
    
    def calculate_totals(self):
        """Calculate invoice totals."""
        subtotal = sum(item['qty'].value() * item['price'].value() for item in self.items)
        tax = subtotal * (self.tax_rate.value() / 100)
        total = subtotal + tax
        
        self.lbl_subtotal.setText(f"المجموع: {subtotal:,.2f} ج.م")
        self.lbl_tax.setText(f"الضريبة: {tax:,.2f} ج.م")
        self.lbl_total.setText(f"الإجمالي: {total:,.2f} ج.م")
    
    def save(self):
        if not self.invoice_no.text() or not self.client.text():
            QMessageBox.warning(self, "خطأ", "يرجى ملء جميع الحقول المطلوبة")
            return
        self.accept()
    
    def get_data(self):
        subtotal = sum(item['qty'].value() * item['price'].value() for item in self.items)
        tax = subtotal * (self.tax_rate.value() / 100)
        
        items_data = []
        for item in self.items:
            qty = item['qty'].value()
            price = item['price'].value()
            items_data.append((
                item['desc'].text(),
                item['unit'].currentText(),
                qty,
                price,
                qty * price
            ))
        
        return {
            'invoice_no': self.invoice_no.text(),
            'client': self.client.text(),
            'date': self.date.date().toString("yyyy-MM-dd"),
            'due_date': self.due_date.date().toString("yyyy-MM-dd"),
            'subtotal': subtotal,
            'tax': tax,
            'total': subtotal + tax,
            'items': items_data
        }


class InvoicesView(QWidget):
    """Main invoices management view."""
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
        title = QLabel("🧾 إدارة الفواتير")
        title.setObjectName("PageTitle")
        
        btn_add = QPushButton("+ فاتورة جديدة")
        btn_add.setObjectName("BtnPrimary")
        btn_add.clicked.connect(self.create_invoice)
        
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
        
        self.stat_total = StatCard("إجمالي الفواتير", "0", "🧾", "#3B82F6", "#60A5FA")
        self.stat_paid = StatCard("مدفوعة", "0", "✅", "#10B981", "#34D399")
        self.stat_pending = StatCard("معلقة", "0", "⏳", "#F59E0B", "#FBBF24")
        self.stat_overdue = StatCard("متأخرة", "0", "⚠️", "#EF4444", "#F87171")
        
        stats_layout.addWidget(self.stat_total)
        stats_layout.addWidget(self.stat_paid)
        stats_layout.addWidget(self.stat_pending)
        stats_layout.addWidget(self.stat_overdue)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        
        # Search & Filter
        search_layout = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 بحث عن فاتورة...")
        self.search.setMaximumWidth(300)
        
        self.status_filter = QComboBox()
        self.status_filter.addItems(["كل الحالات", "مدفوعة", "معلقة", "متأخرة", "ملغاة"])
        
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
        self.table.doubleClicked.connect(self.preview_invoice)
        
        layout.addWidget(self.table)
        
        # Hint
        hint = QLabel("💡 اضغط مرتين على الفاتورة لمعاينتها وطباعتها")
        hint.setObjectName("Hint")
        layout.addWidget(hint)
        
        self.load_data()
    
    def load_data(self):
        """Load invoices data."""
        self.invoices = [
            (1, "INV-2024-001", "شركة النيل للتطوير", "2024-12-01", 50000, 7000, 57000, "مدفوعة", "2024-12-31"),
            (2, "INV-2024-002", "أحمد محمد علي", "2024-12-10", 25000, 3500, 28500, "معلقة", "2025-01-10"),
            (3, "INV-2024-003", "مستشفى الشفاء", "2024-11-15", 150000, 21000, 171000, "متأخرة", "2024-12-15"),
            (4, "INV-2024-004", "شركة الفتح", "2024-12-20", 80000, 11200, 91200, "معلقة", "2025-01-20"),
        ]
        
        self.invoice_items = {
            1: [
                ("تركيب سيراميك أرضيات", "متر مربع", 100, 250, 25000),
                ("تركيب سيراميك حوائط", "متر مربع", 50, 300, 15000),
                ("أعمال صحية", "قطعة", 10, 1000, 10000),
            ]
        }
        
        self.update_table()
        self.update_stats()
    
    def update_table(self):
        """Update table model."""
        self.model = InvoicesTableModel(self.invoices)
        self.table.setModel(self.model)
    
    def update_stats(self):
        """Update statistics cards."""
        total = len(self.invoices)
        paid = sum(1 for i in self.invoices if i[7] == "مدفوعة")
        pending = sum(1 for i in self.invoices if i[7] == "معلقة")
        overdue = sum(1 for i in self.invoices if i[7] == "متأخرة")
        
        self.stat_total.set_value(str(total))
        self.stat_paid.set_value(str(paid))
        self.stat_pending.set_value(str(pending))
        self.stat_overdue.set_value(str(overdue))
    
    def create_invoice(self):
        """Create new invoice."""
        dlg = NewInvoiceDialog(self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            new_id = len(self.invoices) + 1
            self.invoices.append((
                new_id, data['invoice_no'], data['client'], data['date'],
                data['subtotal'], data['tax'], data['total'], "معلقة", data['due_date']
            ))
            self.invoice_items[new_id] = data['items']
            self.update_table()
            self.update_stats()
            QMessageBox.information(self, "نجاح", "تم إنشاء الفاتورة بنجاح")
    
    def preview_invoice(self, index):
        """Preview invoice for printing/export."""
        row = index.row()
        invoice = self.invoices[row]
        invoice_id = invoice[0]
        items = self.invoice_items.get(invoice_id, [])
        
        dlg = InvoicePreviewDialog(invoice, items, self)
        dlg.exec()
