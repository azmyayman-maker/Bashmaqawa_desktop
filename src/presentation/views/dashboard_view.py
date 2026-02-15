from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, 
                               QGridLayout, QProgressBar)
from PySide6.QtCore import Qt

class KPICard(QFrame):
    def __init__(self, title, value, icon="💰", color="#3b82f6"):
        super().__init__()
        self.setProperty("class", "card")
        layout = QVBoxLayout(self)
        
        header = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 24px;")
        
        title_label = QLabel(title)
        title_label.setStyleSheet("color: #94a3b8;")
        
        header.addWidget(icon_label)
        header.addWidget(title_label)
        header.addStretch()
        layout.addLayout(header)
        
        value_label = QLabel(value)
        value_label.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {color}; margin-top: 10px;")
        layout.addWidget(value_label)

class DashboardView(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # Header
        header = QLabel("لوحة التحكم العامة")
        header.setStyleSheet("font-size: 24px; font-weight: bold; color: white;")
        layout.addWidget(header)
        
        # KPI Grid
        kpi_layout = QGridLayout()
        kpi_layout.addWidget(KPICard("إجمالي السيولة", "1,250,000 ج.م", "💵", "#10b981"), 0, 0)
        kpi_layout.addWidget(KPICard("المشاريع النشطة", "5 مشاريع", "🏗️", "#3b82f6"), 0, 1)
        kpi_layout.addWidget(KPICard("العمالة الحالية", "42 عامل", "👷", "#f59e0b"), 0, 2)
        kpi_layout.addWidget(KPICard("تنبيهات السلامة", "3 مخالفات", "🚨", "#ef4444"), 0, 3)
        layout.addLayout(kpi_layout)
        
        # Charts Section (Mock)
        charts_layout = QHBoxLayout()
        
        # Chart 1
        chart_card1 = QFrame()
        chart_card1.setProperty("class", "card")
        c1_layout = QVBoxLayout(chart_card1)
        c1_layout.addWidget(QLabel("التدفق النقدي (الستة أشهر الماضية)"))
        # Mock bars with ProgressBars
        for i in range(5):
            h_layout = QHBoxLayout()
            h_layout.addWidget(QLabel(f"شهر {i+1}"))
            bar = QProgressBar()
            bar.setValue(30 + i*10)
            bar.setTextVisible(False)
            bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: #3b82f6; border-radius: 4px; }} QProgressBar {{ background-color: #1e293b; border: none; }}")
            h_layout.addWidget(bar)
            c1_layout.addLayout(h_layout)
            
        charts_layout.addWidget(chart_card1)
        
        # Chart 2
        chart_card2 = QFrame()
        chart_card2.setProperty("class", "card")
        c2_layout = QVBoxLayout(chart_card2)
        c2_layout.addWidget(QLabel("تحليل المصروفات"))
        c2_layout.addWidget(QLabel("(رسم بياني دائري سيتم إضافته لاحقاً)"))
        c2_layout.addStretch()
        charts_layout.addWidget(chart_card2)
        
        layout.addLayout(charts_layout)
        layout.addStretch()
