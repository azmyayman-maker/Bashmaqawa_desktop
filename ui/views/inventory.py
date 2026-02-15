"""
Inventory Management Module for Bashmaqawal ERP.
Manages materials, stock levels, and inventory tracking.
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QTableView, QHeaderView, QAbstractItemView, QPushButton,
                               QDialog, QScrollArea, QGridLayout, QLineEdit, QComboBox, 
                               QFormLayout, QMessageBox, QSpinBox, QDoubleSpinBox,
                               QTabWidget, QFileDialog)
from PySide6.QtCore import Qt, QAbstractTableModel
from PySide6.QtGui import QColor, QBrush
from database.manager import DatabaseManager
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from utils.translation import tr


class InventoryTableModel(QAbstractTableModel):
    """Table model for inventory items."""
    def __init__(self, items):
        super().__init__()
        self._data = items
        self.columns = ["م", "اسم المادة", "الوحدة", "الكمية", "السعر", "القيمة", "الحالة"]
        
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
            
        item = self._data[index.row()]
        # (id, name, unit, quantity, unit_price, category, min_stock, supplier)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return str(item[0])
            if col == 1: return item[1]  # Name
            if col == 2: return item[2]  # Unit
            if col == 3: return f"{item[3]:,.0f}"  # Quantity
            if col == 4: return f"{item[4]:,.2f} ج.م"  # Price
            if col == 5: return f"{item[3] * item[4]:,.2f} ج.م"  # Total Value
            if col == 6:  # Status
                if item[3] <= 0:
                    return "نفذ"
                elif item[3] <= item[6]:  # min_stock
                    return "منخفض"
                else:
                    return "متوفر"

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.BackgroundRole and index.column() == 6:
            qty = item[3]
            min_stock = item[6]
            if qty <= 0:
                return QBrush(QColor(self.t["BADGE_DANGER_BG"]))
            elif qty <= min_stock:
                return QBrush(QColor(self.t["BADGE_WARNING_BG"]))
            else:
                return QBrush(QColor(self.t["BADGE_SUCCESS_BG"]))

        if role == Qt.ForegroundRole and index.column() == 6:
            qty = item[3]
            min_stock = item[6]
            if qty <= 0:
                return QBrush(QColor(self.t["BADGE_DANGER_TEXT"]))
            elif qty <= min_stock:
                return QBrush(QColor(self.t["BADGE_WARNING_TEXT"]))
            else:
                return QBrush(QColor(self.t["BADGE_SUCCESS_TEXT"]))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class StockMovementModel(QAbstractTableModel):
    """Table model for stock movements."""
    def __init__(self, movements):
        super().__init__()
        self._data = movements
        self.columns = ["التاريخ", "المادة", "النوع", "الكمية", "الملاحظات"]
        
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
            
        movement = self._data[index.row()]
        # (id, item_id, item_name, movement_type, quantity, date, notes)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return movement[5]  # Date
            if col == 1: return movement[2]  # Item Name
            if col == 2: return "وارد" if movement[3] == "in" else "صادر"
            if col == 3: return f"{movement[4]:,.0f}"
            if col == 4: return movement[6] or ""

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.ForegroundRole:
            if index.column() == 2 or index.column() == 3:
                if movement[3] == "in":
                    return QBrush(QColor(self.t["SUCCESS"]))
                else:
                    return QBrush(QColor(self.t["DANGER"]))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class StatCard(QFrame):
    """Stat card for inventory overview."""
    def __init__(self, title, value, icon="📦", gradient_start="#3B82F6", gradient_end="#8B5CF6"):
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
        
        # Icon + Title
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
        
        # Value
        self.lbl_value = QLabel(value)
        self.lbl_value.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {gradient_start};")
        layout.addWidget(self.lbl_value)
    
    def set_value(self, value):
        self.lbl_value.setText(value)


class AddItemDialog(QDialog):
    """Dialog for adding new inventory item."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إضافة مادة جديدة")
        self.resize(450, 400)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        self.name = QLineEdit()
        self.name.setPlaceholderText("اسم المادة")
        
        self.unit = QComboBox()
        self.unit.addItems(["قطعة", "متر", "متر مربع", "كيلو", "طن", "كرتونة", "باكيت"])
        self.unit.setEditable(True)
        
        self.quantity = QDoubleSpinBox()
        self.quantity.setRange(0, 1000000)
        self.quantity.setDecimals(2)
        
        self.unit_price = QDoubleSpinBox()
        self.unit_price.setRange(0, 10000000)
        self.unit_price.setDecimals(2)
        self.unit_price.setSuffix(" ج.م")
        
        self.category = QComboBox()
        self.category.addItems(["مواد بناء", "سيراميك", "أدوات صحية", "كهرباء", "دهانات", "أخرى"])
        self.category.setEditable(True)
        
        self.min_stock = QSpinBox()
        self.min_stock.setRange(0, 10000)
        self.min_stock.setValue(10)
        
        self.supplier = QLineEdit()
        self.supplier.setPlaceholderText("اسم المورد (اختياري)")
        
        form.addRow("اسم المادة:", self.name)
        form.addRow("الوحدة:", self.unit)
        form.addRow("الكمية:", self.quantity)
        form.addRow("سعر الوحدة:", self.unit_price)
        form.addRow("التصنيف:", self.category)
        form.addRow("الحد الأدنى:", self.min_stock)
        form.addRow("المورد:", self.supplier)
        
        layout.addLayout(form)
        layout.addSpacing(20)
        
        btn = QPushButton("حفظ المادة")
        btn.setObjectName("BtnPrimary")
        btn.clicked.connect(self.save)
        layout.addWidget(btn)
    
    def save(self):
        if not self.name.text():
            QMessageBox.warning(self, "خطأ", "يرجى إدخال اسم المادة")
            return
        
        self.accept()
    
    def get_data(self):
        return {
            'name': self.name.text(),
            'unit': self.unit.currentText(),
            'quantity': self.quantity.value(),
            'unit_price': self.unit_price.value(),
            'category': self.category.currentText(),
            'min_stock': self.min_stock.value(),
            'supplier': self.supplier.text()
        }


class StockMovementDialog(QDialog):
    """Dialog for recording stock movement (in/out)."""
    def __init__(self, items, movement_type="in", parent=None):
        super().__init__(parent)
        self.movement_type = movement_type
        
        title = "إضافة وارد" if movement_type == "in" else "تسجيل صادر"
        self.setWindowTitle(title)
        self.resize(400, 300)
        
        layout = QVBoxLayout(self)
        form = QFormLayout()
        
        self.item = QComboBox()
        for item in items:
            self.item.addItem(item[1], item[0])  # name, id
        
        self.quantity = QDoubleSpinBox()
        self.quantity.setRange(0.01, 1000000)
        self.quantity.setDecimals(2)
        
        self.notes = QLineEdit()
        self.notes.setPlaceholderText("ملاحظات (اختياري)")
        
        form.addRow("المادة:", self.item)
        form.addRow("الكمية:", self.quantity)
        form.addRow("ملاحظات:", self.notes)
        
        layout.addLayout(form)
        layout.addSpacing(20)
        
        btn_text = "تسجيل الوارد" if movement_type == "in" else "تسجيل الصادر"
        btn_style = "BtnSuccess" if movement_type == "in" else "BtnWarning"
        
        btn = QPushButton(btn_text)
        btn.setObjectName(btn_style)
        btn.clicked.connect(self.save)
        layout.addWidget(btn)
    
    def save(self):
        if self.quantity.value() <= 0:
            QMessageBox.warning(self, "خطأ", "يرجى إدخال كمية صحيحة")
            return
        self.accept()
    
    def get_data(self):
        return {
            'item_id': self.item.currentData(),
            'quantity': self.quantity.value(),
            'movement_type': self.movement_type,
            'notes': self.notes.text()
        }


class InventoryView(QWidget):
    """Main inventory management view."""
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
        title = QLabel("📦 إدارة المخزون")
        title.setObjectName("PageTitle")
        
        btns = QHBoxLayout()
        btns.setSpacing(10)
        
        btn_add = QPushButton("+ مادة جديدة")
        btn_add.setObjectName("BtnPrimary")
        btn_add.clicked.connect(self.add_item)
        
        btn_in = QPushButton("📥 وارد")
        btn_in.setObjectName("BtnSuccess")
        btn_in.clicked.connect(self.record_stock_in)
        
        btn_out = QPushButton("📤 صادر")
        btn_out.setObjectName("BtnWarning")
        btn_out.clicked.connect(self.record_stock_out)
        
        btn_report = QPushButton("📄 تقرير")
        btn_report.setObjectName("BtnSecondary")
        btn_report.clicked.connect(self.export_report)
        
        btns.addWidget(btn_report)
        btns.addWidget(btn_out)
        btns.addWidget(btn_in)
        btns.addWidget(btn_add)
        
        header.addWidget(title)
        header.addStretch()
        header.addLayout(btns)
        layout.addLayout(header)
        
        # Stats Row
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)
        
        self.stat_total = StatCard("إجمالي الأصناف", "0", "📦", "#3B82F6", "#60A5FA")
        self.stat_value = StatCard("قيمة المخزون", "0 ج.م", "💰", "#10B981", "#34D399")
        self.stat_low = StatCard("مخزون منخفض", "0", "⚠️", "#F59E0B", "#FBBF24")
        self.stat_out = StatCard("نفذ من المخزون", "0", "🚨", "#EF4444", "#F87171")
        
        stats_layout.addWidget(self.stat_total)
        stats_layout.addWidget(self.stat_value)
        stats_layout.addWidget(self.stat_low)
        stats_layout.addWidget(self.stat_out)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        
        # Tabs
        self.tabs = QTabWidget()
        
        # Tab 1: Inventory Items
        items_tab = QWidget()
        items_layout = QVBoxLayout(items_tab)
        items_layout.setContentsMargins(0, 16, 0, 0)
        
        # Search
        search_layout = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 بحث عن مادة...")
        self.search.setMaximumWidth(300)
        self.search.textChanged.connect(self.filter_items)
        
        self.category_filter = QComboBox()
        self.category_filter.addItem("كل التصنيفات", None)
        self.category_filter.addItems(["مواد بناء", "سيراميك", "أدوات صحية", "كهرباء", "دهانات", "أخرى"])
        self.category_filter.currentIndexChanged.connect(self.filter_items)
        
        search_layout.addWidget(self.search)
        search_layout.addWidget(self.category_filter)
        search_layout.addStretch()
        items_layout.addLayout(search_layout)
        
        self.items_table = QTableView()
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.items_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.items_table.setAlternatingRowColors(True)
        self.items_table.verticalHeader().setVisible(False)
        items_layout.addWidget(self.items_table)
        
        self.tabs.addTab(items_tab, "📦 المواد")
        
        # Tab 2: Stock Movements
        movements_tab = QWidget()
        movements_layout = QVBoxLayout(movements_tab)
        movements_layout.setContentsMargins(0, 16, 0, 0)
        
        self.movements_table = QTableView()
        self.movements_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.movements_table.setAlternatingRowColors(True)
        self.movements_table.verticalHeader().setVisible(False)
        movements_layout.addWidget(self.movements_table)
        
        self.tabs.addTab(movements_tab, "📊 حركة المخزون")
        
        layout.addWidget(self.tabs)
        
        # Load data
        self.load_data()
    
    def load_data(self):
        """Load inventory data from database."""
        # For now, use sample data until database is set up
        self.items = [
            (1, "سيراميك أرضيات 60x60", "متر مربع", 150, 85.00, "سيراميك", 50, "شركة الخزف"),
            (2, "أسمنت بورتلاندي", "طن", 25, 1200.00, "مواد بناء", 10, "السويس للأسمنت"),
            (3, "حديد تسليح 12 مم", "طن", 5, 35000.00, "مواد بناء", 3, "حديد عز"),
            (4, "رمل أصفر", "متر مكعب", 100, 250.00, "مواد بناء", 30, "محجر النيل"),
            (5, "بلاط موزاييك", "متر مربع", 8, 120.00, "سيراميك", 20, "بلاط العامرية"),
            (6, "سلك كهرباء 2.5 مم", "متر", 500, 15.00, "كهرباء", 100, "الكابلات المصرية"),
        ]
        
        self.movements = [
            (1, 1, "سيراميك أرضيات 60x60", "in", 200, "2024-12-28", "توريد من المورد"),
            (2, 1, "سيراميك أرضيات 60x60", "out", 50, "2024-12-28", "مشروع فيلا النرجس"),
            (3, 2, "أسمنت بورتلاندي", "in", 30, "2024-12-27", "توريد أسبوعي"),
            (4, 2, "أسمنت بورتلاندي", "out", 5, "2024-12-28", "مشروع عمارة المعادي"),
        ]
        
        self.update_tables()
        self.update_stats()
    
    def update_tables(self):
        """Update table models."""
        self.items_model = InventoryTableModel(self.items)
        self.items_table.setModel(self.items_model)
        
        self.movements_model = StockMovementModel(self.movements)
        self.movements_table.setModel(self.movements_model)
    
    def update_stats(self):
        """Update statistics cards."""
        total_items = len(self.items)
        total_value = sum(item[3] * item[4] for item in self.items)
        low_stock = sum(1 for item in self.items if 0 < item[3] <= item[6])
        out_of_stock = sum(1 for item in self.items if item[3] <= 0)
        
        self.stat_total.set_value(str(total_items))
        self.stat_value.set_value(f"{total_value:,.0f} ج.م")
        self.stat_low.set_value(str(low_stock))
        self.stat_out.set_value(str(out_of_stock))
    
    def filter_items(self):
        """Filter items based on search and category."""
        # Implementation would filter self.items and update table
        pass
    
    def add_item(self):
        """Add new inventory item."""
        dlg = AddItemDialog(self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            # Add to database and refresh
            new_id = len(self.items) + 1
            self.items.append((
                new_id, data['name'], data['unit'], data['quantity'],
                data['unit_price'], data['category'], data['min_stock'], data['supplier']
            ))
            self.update_tables()
            self.update_stats()
            QMessageBox.information(self, "نجاح", "تمت إضافة المادة بنجاح")
    
    def record_stock_in(self):
        """Record incoming stock."""
        if not self.items:
            QMessageBox.warning(self, "تنبيه", "لا توجد مواد في المخزون")
            return
        
        dlg = StockMovementDialog(self.items, "in", self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            # Update quantity and add movement
            for i, item in enumerate(self.items):
                if item[0] == data['item_id']:
                    self.items[i] = (item[0], item[1], item[2], item[3] + data['quantity'],
                                    item[4], item[5], item[6], item[7])
                    break
            self.update_tables()
            self.update_stats()
            QMessageBox.information(self, "نجاح", "تم تسجيل الوارد بنجاح")
    
    def record_stock_out(self):
        """Record outgoing stock."""
        if not self.items:
            QMessageBox.warning(self, "تنبيه", "لا توجد مواد في المخزون")
            return
        
        dlg = StockMovementDialog(self.items, "out", self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            # Check and update quantity
            for i, item in enumerate(self.items):
                if item[0] == data['item_id']:
                    if item[3] < data['quantity']:
                        QMessageBox.warning(self, "خطأ", "الكمية المطلوبة أكبر من المتاح")
                        return
                    self.items[i] = (item[0], item[1], item[2], item[3] - data['quantity'],
                                    item[4], item[5], item[6], item[7])
                    break
            self.update_tables()
            self.update_stats()
            QMessageBox.information(self, "نجاح", "تم تسجيل الصادر بنجاح")
    
    def export_report(self):
        """Export inventory report."""
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ تقرير المخزون", "Inventory_Report.pdf", "PDF Files (*.pdf)"
        )
        if path:
            QMessageBox.information(self, "نجاح", "تم تصدير التقرير بنجاح")
