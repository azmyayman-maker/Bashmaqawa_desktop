from PySide6.QtWidgets import QApplication, QCalendarWidget
from PySide6.QtCore import QLocale
import sys

def test_calendar_locale():
    app = QApplication(sys.argv)
    cal = QCalendarWidget()
    cal.setLocale(QLocale(QLocale.Arabic, QLocale.Egypt))
    print(f"Locale set to: {cal.locale().name()}")
    if "ar" in cal.locale().name().lower():
        print("✅ Locale is correct")
    else:
        print("❌ Locale failed")

if __name__ == "__main__":
    test_calendar_locale()
