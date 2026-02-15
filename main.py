import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from ui.main_window import MainWindow
from ui.login import LoginWindow
from ui.theme import get_qss
from database.schema import init_db
from config import load_config

def main():
    # Initialize DB
    init_db()
    
    app = QApplication(sys.argv)
    app.setApplicationName("Bashmaqawal")
    app.setApplicationDisplayName("بشمقاول")
    app.setWindowIcon(QIcon("assets/icon.png"))
    
    # Load Config & Theme
    # Load Config & Theme
    cfg = load_config()
    is_dark = cfg.get("theme", "light") == "dark"
    lang = cfg.get("language", "ar")
    
    app.setStyleSheet(get_qss(is_dark))
    
    # Set Layout Direction
    if lang == "ar":
        app.setLayoutDirection(Qt.RightToLeft)
    else:
        app.setLayoutDirection(Qt.LeftToRight)
    
    # Login Flow
    login_window = LoginWindow()
    main_window = None # Placeholder

    def start_main():
        nonlocal main_window
        main_window = MainWindow()
        main_window.show()

    login_window.login_successful.connect(start_main)
    login_window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
