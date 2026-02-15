from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QStackedWidget, QLabel, QFrame, QGraphicsDropShadowEffect)
from PySide6.QtCore import Qt
from src.presentation.viewmodels.main_viewmodel import MainViewModel
from src.presentation.views.dashboard_view import DashboardView
from src.presentation.views.login_view import LoginView
from src.presentation.views.projects_view import ProjectsView
from src.presentation.views.financial_view import FinancialView
from src.presentation.views.ai_view import AIView
from src.presentation.views.workforce_view import WorkforceView

class ModernMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.view_model = MainViewModel()
        
        self.setWindowTitle("Bashmaqawal Enterprise")
        self.resize(1280, 800)
        
        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        self.setup_sidebar()
        self.setup_content_area()
        
        # Apply CSS
        with open("src/presentation/theme/modern.qss", "r") as f:
            self.setStyleSheet(f.read())
            
    def setup_sidebar(self):
        self.sidebar = QWidget()
        self.sidebar.setObjectName("SideBar")
        layout = QVBoxLayout(self.sidebar)
        layout.setContentsMargins(0, 20, 0, 20)
        
        # Logo
        logo = QLabel("بشمقاول")
        logo.setStyleSheet("font-size: 24px; font-weight: bold; color: #3b82f6; margin-bottom: 20px; margin-right: 20px;")
        logo.setAlignment(Qt.AlignCenter)
        layout.addWidget(logo)
        
        # Navigation Buttons
        self.add_nav_btn("الرئيسية", "home", layout)
        self.add_nav_btn("المشاريع", "projects", layout)
        self.add_nav_btn("المالية", "finance", layout)
        self.add_nav_btn("العمالة", "workers", layout)
        self.add_nav_btn("الذكاء الاصطناعي", "ai", layout)
        
        layout.addStretch()
        
        # Settings
        self.add_nav_btn("الإعدادات", "settings", layout)
        
        self.main_layout.addWidget(self.sidebar)
        
    def add_nav_btn(self, text, icon_name, layout):
        btn = QPushButton(text)
        btn.setProperty("class", "nav-btn")
        btn.setCheckable(True)
        btn.setAutoExclusive(True)
        layout.addWidget(btn)
        return btn

    def setup_content_area(self):
        self.content_area = QStackedWidget()
        
        # Register Views
        self.dashboard_view = DashboardView()
        self.projects_view = ProjectsView()
        self.financial_view = FinancialView()
        self.workforce_view = WorkforceView()
        self.ai_view = AIView()
        
        self.content_area.addWidget(self.dashboard_view) # Index 0
        self.content_area.addWidget(self.projects_view) # Index 1
        self.content_area.addWidget(self.financial_view) # Index 2
        self.content_area.addWidget(self.workforce_view) # Index 3
        self.content_area.addWidget(self.ai_view) # Index 4
        self.content_area.addWidget(self.create_placeholder("⚙️ الإعدادات")) # Index 5
        
        self.main_layout.addWidget(self.content_area)

        # Connect buttons to pages
        # Note: In a real app this would use a proper navigation service
        self.btn_map = {}
        
    def add_nav_btn(self, text, icon_name, layout):
        btn = QPushButton(text)
        btn.setProperty("class", "nav-btn")
        btn.setCheckable(True)
        btn.setAutoExclusive(True)
        layout.addWidget(btn)
        
        # Simple click handler
        index = layout.count() - 2 # Hacky index calculation for demo
        btn.clicked.connect(lambda: self.content_area.setCurrentIndex(max(0, index)))
        return btn
        
    def create_placeholder(self, text):
        page = QWidget()
        layout = QVBoxLayout(page)
        
        card = QFrame()
        card.setProperty("class", "card")
        card_layout = QVBoxLayout(card)
        
        label = QLabel(text)
        label.setStyleSheet("font-size: 32px; color: white;")
        label.setAlignment(Qt.AlignCenter)
        
        card_layout.addWidget(label)
        layout.addWidget(card, 0, Qt.AlignCenter)
        
        # Add shadow
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(Qt.black)
        shadow.setOffset(0, 5)
        card.setGraphicsEffect(shadow)
        
        return page
