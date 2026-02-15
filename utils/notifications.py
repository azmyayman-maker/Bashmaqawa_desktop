"""
Notification System for Bashmaqawal ERP.
Provides in-app notifications for tasks, payments, and deadlines.
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QPushButton, QScrollArea, QMenu,
                               QGraphicsDropShadowEffect)
from PySide6.QtCore import Qt, Signal, QTimer, QDateTime
from PySide6.QtGui import QColor
from database.manager import DatabaseManager
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from utils.translation import tr


class NotificationType:
    """Notification type constants."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    DANGER = "danger"


class Notification:
    """Data class for a notification."""
    def __init__(self, title, message, notif_type=NotificationType.INFO, 
                 action=None, timestamp=None, read=False):
        self.title = title
        self.message = message
        self.type = notif_type
        self.action = action  # Callback function when clicked
        self.timestamp = timestamp or QDateTime.currentDateTime()
        self.read = read
    
    @property
    def time_ago(self):
        """Get human-readable time since notification."""
        now = QDateTime.currentDateTime()
        secs = self.timestamp.secsTo(now)
        
        if secs < 60:
            return tr("just_now") if tr("just_now") != "just_now" else "الآن"
        elif secs < 3600:
            mins = secs // 60
            return f"منذ {mins} دقيقة"
        elif secs < 86400:
            hours = secs // 3600
            return f"منذ {hours} ساعة"
        else:
            days = secs // 86400
            return f"منذ {days} يوم"


class NotificationItem(QFrame):
    """Single notification item widget."""
    clicked = Signal()
    dismissed = Signal()
    
    def __init__(self, notification: Notification, parent=None):
        super().__init__(parent)
        self.notification = notification
        self.setCursor(Qt.PointingHandCursor)
        
        # Get theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        # Type colors
        colors = {
            NotificationType.INFO: (t["BADGE_INFO_BG"], t["BADGE_INFO_TEXT"], t["INFO"]),
            NotificationType.SUCCESS: (t["BADGE_SUCCESS_BG"], t["BADGE_SUCCESS_TEXT"], t["SUCCESS"]),
            NotificationType.WARNING: (t["BADGE_WARNING_BG"], t["BADGE_WARNING_TEXT"], t["WARNING"]),
            NotificationType.DANGER: (t["BADGE_DANGER_BG"], t["BADGE_DANGER_TEXT"], t["DANGER"]),
        }
        bg, text_color, accent = colors.get(notification.type, colors[NotificationType.INFO])
        
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {t['BG_CARD']};
                border-radius: 12px;
                border-left: 4px solid {accent};
                padding: 4px;
            }}
            QFrame:hover {{
                background-color: {t['BG_HOVER']};
            }}
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)
        
        # Icon based on type
        icons = {
            NotificationType.INFO: "ℹ️",
            NotificationType.SUCCESS: "✅",
            NotificationType.WARNING: "⚠️",
            NotificationType.DANGER: "🚨",
        }
        icon = QLabel(icons.get(notification.type, "ℹ️"))
        icon.setStyleSheet("font-size: 24px;")
        layout.addWidget(icon)
        
        # Content
        content = QVBoxLayout()
        content.setSpacing(4)
        
        title = QLabel(notification.title)
        title.setStyleSheet(f"font-weight: bold; color: {t['TEXT_PRIMARY']}; font-size: 14px;")
        
        message = QLabel(notification.message)
        message.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-size: 13px;")
        message.setWordWrap(True)
        
        time_lbl = QLabel(notification.time_ago)
        time_lbl.setStyleSheet(f"color: {t['TEXT_TERTIARY']}; font-size: 11px;")
        
        content.addWidget(title)
        content.addWidget(message)
        content.addWidget(time_lbl)
        
        layout.addLayout(content, stretch=1)
        
        # Dismiss button
        dismiss_btn = QPushButton("✕")
        dismiss_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {t['TEXT_TERTIARY']};
                font-size: 16px;
                border: none;
                padding: 4px;
            }}
            QPushButton:hover {{
                color: {t['DANGER']};
            }}
        """)
        dismiss_btn.clicked.connect(self.dismissed.emit)
        layout.addWidget(dismiss_btn)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
            if self.notification.action:
                self.notification.action()
        super().mousePressEvent(event)


class NotificationCenter(QFrame):
    """Notification center dropdown panel."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.notifications = []
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # Get theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {t['BG_CARD']};
                border: 1px solid {t['BORDER']};
                border-radius: 16px;
            }}
        """)
        
        self.setFixedWidth(380)
        self.setMaximumHeight(500)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        # Header
        header = QHBoxLayout()
        title = QLabel("🔔 " + (tr("notifications") if tr("notifications") != "notifications" else "الإشعارات"))
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {t['TEXT_PRIMARY']};")
        
        clear_btn = QPushButton(tr("clear_all") if tr("clear_all") != "clear_all" else "مسح الكل")
        clear_btn.setObjectName("BtnOutline")
        clear_btn.clicked.connect(self.clear_all)
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(clear_btn)
        layout.addLayout(header)
        
        # Scrollable notifications area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setMaximumHeight(400)
        
        self.notifications_container = QWidget()
        self.notifications_layout = QVBoxLayout(self.notifications_container)
        self.notifications_layout.setContentsMargins(0, 0, 0, 0)
        self.notifications_layout.setSpacing(8)
        self.notifications_layout.addStretch()
        
        scroll.setWidget(self.notifications_container)
        layout.addWidget(scroll)
        
        # Empty state
        self.empty_label = QLabel("لا توجد إشعارات جديدة ✨")
        self.empty_label.setStyleSheet(f"color: {t['TEXT_TERTIARY']}; padding: 20px;")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.notifications_layout.insertWidget(0, self.empty_label)
        
        # Add shadow
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(25)
        shadow.setColor(QColor(0, 0, 0, 50))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)
    
    def add_notification(self, notification: Notification):
        """Add a new notification to the center."""
        self.notifications.insert(0, notification)
        
        item = NotificationItem(notification)
        item.clicked.connect(lambda: self.mark_as_read(notification))
        item.dismissed.connect(lambda: self.dismiss_notification(notification, item))
        
        # Insert at top (after header, before stretch)
        self.notifications_layout.insertWidget(1, item)
        
        # Hide empty state
        self.empty_label.hide()
    
    def dismiss_notification(self, notification, item):
        """Remove a notification."""
        if notification in self.notifications:
            self.notifications.remove(notification)
        item.deleteLater()
        
        if not self.notifications:
            self.empty_label.show()
    
    def mark_as_read(self, notification):
        """Mark notification as read."""
        notification.read = True
    
    def clear_all(self):
        """Clear all notifications."""
        self.notifications.clear()
        
        # Remove all notification items
        while self.notifications_layout.count() > 2:  # Keep stretch and empty label
            item = self.notifications_layout.takeAt(1)
            if item.widget():
                item.widget().deleteLater()
        
        self.empty_label.show()
    
    def get_unread_count(self):
        """Get count of unread notifications."""
        return sum(1 for n in self.notifications if not n.read)


class NotificationBell(QPushButton):
    """Notification bell button for the header."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setText("🔔")
        self.setObjectName("BtnIcon")
        
        self.notification_center = NotificationCenter()
        self.unread_count = 0
        
        # Get theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        self.setStyleSheet(f"""
            QPushButton {{
                font-size: 22px;
                background: transparent;
                border: none;
                padding: 8px;
            }}
            QPushButton:hover {{
                background-color: {t['BG_HOVER']};
                border-radius: 8px;
            }}
        """)
        
        self.clicked.connect(self.toggle_center)
        
        # Auto-generate notifications from database
        self.auto_check_timer = QTimer(self)
        self.auto_check_timer.timeout.connect(self.check_for_notifications)
        self.auto_check_timer.start(60000)  # Check every minute
        
        # Initial check
        QTimer.singleShot(2000, self.check_for_notifications)
    
    def toggle_center(self):
        """Show/hide notification center."""
        if self.notification_center.isVisible():
            self.notification_center.hide()
        else:
            # Position below the bell
            pos = self.mapToGlobal(self.rect().bottomRight())
            pos.setX(pos.x() - self.notification_center.width())
            pos.setY(pos.y() + 5)
            self.notification_center.move(pos)
            self.notification_center.show()
    
    def check_for_notifications(self):
        """Check database for new notifications."""
        try:
            db = DatabaseManager()
            
            # Check for outstanding advances
            summary = db.get_dashboard_summary()
            if summary.get('total_advances', 0) > 0:
                self.add_notification(Notification(
                    "سلف مستحقة",
                    f"توجد سلف بقيمة {summary['total_advances']:,.0f} ج.م تحتاج للمتابعة",
                    NotificationType.WARNING
                ))
            
        except Exception:
            pass  # Silently fail
    
    def add_notification(self, notification: Notification):
        """Add notification and update badge."""
        # Check for duplicates
        for n in self.notification_center.notifications:
            if n.title == notification.title and n.message == notification.message:
                return
        
        self.notification_center.add_notification(notification)
        self.update_badge()
    
    def update_badge(self):
        """Update the unread count badge."""
        count = self.notification_center.get_unread_count()
        if count > 0:
            self.setText(f"🔔 ({count})")
        else:
            self.setText("🔔")


# Helper function to create system notifications
def create_notification(title, message, notif_type=NotificationType.INFO, action=None):
    """Create a notification object."""
    return Notification(title, message, notif_type, action)
