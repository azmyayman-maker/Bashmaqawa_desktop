import sys
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QStackedWidget, QFrame, QLabel, QLineEdit, QApplication)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import  Qt as QtGuiQt


from ui.views.projects import ProjectsView
from ui.views.analytics import AnalyticsView
from ui.views.financial import FinancialView
from ui.views.workforce import WorkforceView
from ui.views.settings import SettingsView
from ui.views.home import HomeView
from ui.views.calendar_view import CalendarView
from ui.views.assistant import AssistantView
# Removed: inventory and contracts views
from ui.views.invoices import InvoicesView
from config import load_config
from utils.translation import tr

# Import notification bell (optional)
try:
    from utils.notifications import NotificationBell
    NOTIFICATIONS_AVAILABLE = True
except ImportError:
    NOTIFICATIONS_AVAILABLE = False


class Sidebar(QFrame):
    def __init__(self, callback):
        super().__init__()
        self.setObjectName("Sidebar")
        self.setFixedWidth(260)
        self.callback = callback
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        # Logo - Clean professional text
        logo = QLabel(tr('app_name'))
        logo.setObjectName("Logo")
        logo.setAlignment(Qt.AlignCenter)
        layout.addWidget(logo)
        
        layout.addSpacing(16)
        
        # Navigation - Clean text labels without emojis
        self.buttons = {}
        items = [
            ("dashboard", "nav_home"),
            ("projects", "nav_projects"),
            ("financial", "nav_financial"),
            ("invoices", "nav_invoices"),
            ("workforce", "nav_workforce"),
            ("calendar", "nav_calendar"),
            ("assistant", "nav_assistant"),
            ("analytics", "nav_analytics"),
            ("settings", "nav_settings")
        ]
        
        for pid, key in items:
            btn = QPushButton(tr(key))
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, x=pid: self.on_click(x))
            layout.addWidget(btn)
            self.buttons[pid] = btn
            
        layout.addStretch()
        self.setLayout(layout)
        
        # Default
        self.buttons["dashboard"].setChecked(True)

    def on_click(self, pid):
        for k, b in self.buttons.items():
            if k != pid: b.setChecked(False)
        self.buttons[pid].setChecked(True)
        self.callback(pid)


class TopBar(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Header")
        self.setFixedHeight(70)
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        
        layout = QHBoxLayout()
        layout.setContentsMargins(20, 0, 20, 0)
        
        # Search - Clean placeholder without emoji
        search = QLineEdit()
        search.setObjectName("SearchBox")
        search.setPlaceholderText(tr("search_placeholder") if tr("search_placeholder") != "search_placeholder" else "Search...")
        search.setFixedWidth(300)
        
        layout.addWidget(search)
        layout.addStretch()
        
        # Notification Bell
        if NOTIFICATIONS_AVAILABLE:
            self.notification_bell = NotificationBell()
            layout.addWidget(self.notification_bell)
            layout.addSpacing(16)
        
        # User Profile - Clean text without emoji
        owner_name = cfg.get("owner_name", "المدير العام")
        user = QLabel(owner_name)
        user.setStyleSheet("font-weight: bold; color: #6B6B6B; font-size: 14px;")
        layout.addWidget(user)
        
        self.setLayout(layout)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{tr('app_name')} - {tr('app_sub_title') if tr('app_sub_title') != 'app_sub_title' else 'Construction Management System'}")
        self.resize(1400, 900)
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0,0,0,0)
        
        # Sidebar
        self.sidebar = Sidebar(self.switch_view)
        main_layout.addWidget(self.sidebar)
        
        # Content Area
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0,0,0,0)
        content_layout.setSpacing(0)
        
        self.topbar = TopBar()
        content_layout.addWidget(self.topbar)
        
        self.stack = QStackedWidget()
        self.stack.setContentsMargins(0,0,0,0)
        content_layout.addWidget(self.stack)
        
        main_layout.addWidget(content_widget)
        
        # Initialize Views
        self.views = {}
        
        # Dashboard (Home)
        self.views["dashboard"] = HomeView(self.switch_view)
        self.stack.addWidget(self.views["dashboard"])
        
        # Core Modules
        self.views["projects"] = ProjectsView()
        self.stack.addWidget(self.views["projects"])
        
        self.views["financial"] = FinancialView()
        self.stack.addWidget(self.views["financial"])
        
        # Removed: inventory and contracts views
        
        self.views["invoices"] = InvoicesView()
        self.stack.addWidget(self.views["invoices"])
        
        # Existing Modules
        self.views["workforce"] = WorkforceView()
        self.stack.addWidget(self.views["workforce"])
        
        self.views["calendar"] = CalendarView()
        self.stack.addWidget(self.views["calendar"])
        
        self.views["assistant"] = AssistantView()
        self.stack.addWidget(self.views["assistant"])
        
        self.views["analytics"] = AnalyticsView()
        self.stack.addWidget(self.views["analytics"])
        
        self.views["settings"] = SettingsView()
        self.stack.addWidget(self.views["settings"])
        
        # Default view
        self.stack.setCurrentWidget(self.views["dashboard"])
        
    def switch_view(self, pid):
        if pid in self.views:
            self.stack.setCurrentWidget(self.views[pid])
            # Update sidebar button state
            if hasattr(self.sidebar, 'buttons') and pid in self.sidebar.buttons:
                for k, b in self.sidebar.buttons.items():
                    b.setChecked(k == pid)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
