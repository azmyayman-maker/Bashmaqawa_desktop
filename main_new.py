import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from src.presentation.views.modern_window import ModernMainWindow

def main():
    app = QApplication(sys.argv)
    
    # RTL Layout for Arabic
    app.setLayoutDirection(Qt.RightToLeft)
    
    window = ModernMainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
