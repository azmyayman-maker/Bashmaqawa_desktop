
from PySide6.QtGui import QColor

# =============================================================================
# ENTERPRISE COLOR SYSTEM - Fortune 500 Grade
# Inspired by: Linear, Notion, Figma, Stripe
# Design Philosophy: Clean, sophisticated, highly readable
# =============================================================================

LIGHT_THEME = {
    # -------------------------------------------------------------------------
    # BACKGROUND LAYERS - Zen Calm
    # -------------------------------------------------------------------------
    "BG_MAIN": "#F8FAFC",              # Slate 50 - Very soft, calm background
    "BG_SIDEBAR": "#FFFFFF",           # White sidebar for clean look
    "BG_CARD": "#FFFFFF",              # White cards
    "BG_INPUT": "#F1F5F9",             # Slate 100 inputs
    "BG_HOVER": "#F3F4F6",             # Gray 100
    "BG_PRESSED": "#E5E7EB",           # Gray 200
    "TABLE_ROW_ALT": "#F9FAFB",        # Gray 50
    "STAT_CARD_BG": "#FFFFFF",
    "BG_GLASS": "rgba(255, 255, 255, 0.95)",
    "BG_MODAL": "rgba(15, 23, 42, 0.40)", # Darker, smoother overlay
    
    # -------------------------------------------------------------------------
    # TEXT HIERARCHY - High Legibility
    # -------------------------------------------------------------------------
    "TEXT_PRIMARY": "#1E293B",         # Slate 800 - softer than black
    "TEXT_SECONDARY": "#64748B",       # Slate 500
    "TEXT_TERTIARY": "#94A3B8",        # Slate 400
    "TEXT_ON_PRIMARY": "#FFFFFF",
    "TEXT_LINK": "#3B82F6",            # Blue 500
    
    # -------------------------------------------------------------------------
    # BORDERS & SHADOWS
    # -------------------------------------------------------------------------
    "BORDER": "#E2E8F0",               # Slate 200 - Very subtle
    "BORDER_SUBTLE": "#F1F5F9",
    "BORDER_FOCUS": "#3B82F6",
    
    # -------------------------------------------------------------------------
    # PRIMARY BRAND - Sophisticated Application
    # -------------------------------------------------------------------------
    "PRIMARY": "#3B82F6",              # Blue 500 - Calm but active
    "PRIMARY_LIGHT": "#60A5FA",
    "PRIMARY_DARK": "#2563EB",
    "PRIMARY_HOVER": "#2563EB",
    "PRIMARY_PRESSED": "#1D4ED8",
    "PRIMARY_GRADIENT_START": "#3B82F6",
    "PRIMARY_GRADIENT_END": "#60A5FA",
    "PRIMARY_SUBTLE": "#EFF6FF",
    
    # -------------------------------------------------------------------------
    # SEMANTIC COLORS - Pastel / Soft
    # -------------------------------------------------------------------------
    "SUCCESS": "#10B981",              # Emerald 500
    "SUCCESS_LIGHT": "#34D399",
    "SUCCESS_HOVER": "#059669",
    "SUCCESS_SUBTLE": "#ECFDF5",
    
    "DANGER": "#EF4444",               # Red 500
    "DANGER_LIGHT": "#F87171",
    "DANGER_HOVER": "#DC2626",
    "DANGER_SUBTLE": "#FEF2F2",
    
    "WARNING": "#F59E0B",              # Amber 500
    "WARNING_LIGHT": "#FBBF24",
    "WARNING_HOVER": "#D97706",
    "WARNING_SUBTLE": "#FFFBEB",
    
    "INFO": "#0EA5E9",                 # Sky 500
    "INFO_LIGHT": "#38BDF8",
    "INFO_SUBTLE": "#F0F9FF",
    
    "SECONDARY": "#94A3B8",
    "SECONDARY_HOVER": "#64748B",
    
    # -------------------------------------------------------------------------
    # EXTENDED PALETTE
    # -------------------------------------------------------------------------
    "ACCENT_PURPLE": "#8B5CF6",
    "ACCENT_PINK": "#EC4899",
    "ACCENT_TEAL": "#14B8A6",
    "ACCENT_ORANGE": "#F97316",
    
    # -------------------------------------------------------------------------
    # BADGES
    # -------------------------------------------------------------------------
    "BADGE_SUCCESS_BG": "#ECFDF5",
    "BADGE_SUCCESS_TEXT": "#059669",
    "BADGE_WARNING_BG": "#FFFBEB",
    "BADGE_WARNING_TEXT": "#B45309",
    "BADGE_INFO_BG": "#F0F9FF",
    "BADGE_INFO_TEXT": "#0284C7",
    "BADGE_DANGER_BG": "#FEF2F2",
    "BADGE_DANGER_TEXT": "#DC2626",
    "BADGE_NEUTRAL_BG": "#F1F5F9",
    "BADGE_NEUTRAL_TEXT": "#475569"
}

DARK_THEME = {
    # -------------------------------------------------------------------------
    # BACKGROUND LAYERS - Midnight Zen
    # -------------------------------------------------------------------------
    "BG_MAIN": "#0F172A",              # Slate 900
    "BG_SIDEBAR": "#020617",           # Slate 950
    "BG_CARD": "#1E293B",              # Slate 800
    "BG_INPUT": "#334155",             # Slate 700
    "BG_HOVER": "#334155",
    "BG_PRESSED": "#475569",
    "TABLE_ROW_ALT": "#1E293B",
    "STAT_CARD_BG": "#1E293B",
    "BG_GLASS": "rgba(15, 23, 42, 0.95)",
    "BG_MODAL": "rgba(0, 0, 0, 0.70)",
    
    # Text
    "TEXT_PRIMARY": "#F1F5F9",         # Slate 100
    "TEXT_SECONDARY": "#94A3B8",       # Slate 400
    "TEXT_TERTIARY": "#64748B",        # Slate 500
    "TEXT_ON_PRIMARY": "#FFFFFF",
    "TEXT_LINK": "#60A5FA",
    
    # Borders
    "BORDER": "#334155",               # Slate 700
    "BORDER_SUBTLE": "#1E293B",
    "BORDER_FOCUS": "#3B82F6",
    
    # Brand
    "PRIMARY": "#3B82F6",
    "PRIMARY_LIGHT": "#60A5FA",
    "PRIMARY_DARK": "#2563EB",
    "PRIMARY_HOVER": "#60A5FA",
    "PRIMARY_PRESSED": "#2563EB",
    "PRIMARY_GRADIENT_START": "#3B82F6",
    "PRIMARY_GRADIENT_END": "#60A5FA",
    "PRIMARY_SUBTLE": "#1E3A5F",
    
    # Semantic
    "SUCCESS": "#10B981",              # Emerald 500
    "SUCCESS_HOVER": "#34D399",
    "SUCCESS_LIGHT": "#34D399",
    "SUCCESS_SUBTLE": "#064E3B",
    
    "DANGER": "#EF4444",               # Red 500
    "DANGER_HOVER": "#F87171",
    "DANGER_LIGHT": "#F87171",
    "DANGER_SUBTLE": "#450A0A",
    
    "WARNING": "#F59E0B",              # Amber 500
    "WARNING_HOVER": "#FBBF24",
    "WARNING_LIGHT": "#FBBF24",
    "WARNING_SUBTLE": "#451A03",
    
    "INFO": "#0EA5E9",                 # Sky 500
    "INFO_LIGHT": "#38BDF8",
    "INFO_SUBTLE": "#0C4A6E",
    
    "SECONDARY": "#64748B",
    "SECONDARY_HOVER": "#94A3B8",
    
    # -------------------------------------------------------------------------
    # EXTENDED PALETTE
    # -------------------------------------------------------------------------
    "ACCENT_PURPLE": "#A78BFA",
    "ACCENT_PINK": "#F472B6",
    "ACCENT_TEAL": "#2DD4BF",
    "ACCENT_ORANGE": "#FB923C",
    "ACCENT_INDIGO": "#818CF8",
    "ACCENT_CYAN": "#22D3EE",
    
    # Badges
    "BADGE_SUCCESS_BG": "#064E3B",
    "BADGE_SUCCESS_TEXT": "#6EE7B7",
    "BADGE_WARNING_BG": "#451A03",
    "BADGE_WARNING_TEXT": "#FCD34D",
    "BADGE_INFO_BG": "#0C4A6E",
    "BADGE_INFO_TEXT": "#7DD3FC",
    "BADGE_DANGER_BG": "#450A0A",
    "BADGE_DANGER_TEXT": "#FCA5A5",
    "BADGE_NEUTRAL_BG": "#1E293B",
    "BADGE_NEUTRAL_TEXT": "#CBD5E1"
}

# Values not used in dict but kept for reference
FONT_FAMILY = "Segoe UI, Inter, Arial, sans-serif"

from config import load_config

def get_qss(is_dark=False):
    t = DARK_THEME if is_dark else LIGHT_THEME
    
    cfg = load_config()
    lang = cfg.get("language", "ar")
    is_rtl = lang == "ar"
    
    # Dynamic styling helpers
    text_align = "right" if is_rtl else "left"
    sidebar_border = "border-left" if is_rtl else "border-right"
    nav_marker = "border-right" if is_rtl else "border-left"
    
    return f"""
    /* ========================================================================
       BASHMAQAWAL ERP - ZEN PROFESSIONAL THEME
       Calm, spacious, and modern interface design.
       ======================================================================== */
    
    * {{
        outline: none;
    }}

    QMainWindow {{
        background-color: {t['BG_MAIN']};
    }}

    QWidget {{
        font-family: "{FONT_FAMILY}";
        font-size: 14px;
        color: {t['TEXT_PRIMARY']};
    }}

    /* --- Sidebar: Light & Airy in Day Mode --- */
    QFrame#Sidebar {{
        background-color: {t['BG_SIDEBAR']};
        {sidebar_border}: 1px solid {t['BORDER']};
    }}
    
    /* --- Logo Area --- */
    QLabel#Logo {{
        font-size: 22px;
        font-weight: 800;
        padding: 30px 24px;
        color: {t['PRIMARY']};
        background: transparent;
        border-bottom: 1px solid {t['BORDER_SUBTLE']};
        margin-bottom: 16px;
    }}

    /* --- Navigation Buttons: Modern Pills --- */
    QPushButton#NavButton {{
        background-color: transparent;
        color: {t['TEXT_SECONDARY']};
        text-align: {text_align};
        padding: 12px 24px;
        border: none;
        border-radius: 12px;
        font-size: 15px;
        font-weight: 600;
        margin: 4px 16px;
    }}
    
    QPushButton#NavButton:hover {{
        background-color: {t['BG_HOVER']};
        color: {t['TEXT_PRIMARY']};
    }}
    
    QPushButton#NavButton:checked {{
        background-color: {t['PRIMARY_SUBTLE']};
        color: {t['PRIMARY']};
    }}

    /* --- Main Header --- */
    QFrame#Header {{
        background-color: {t['BG_MAIN']}; /* Blend with main bg for cleaner look */
        border-bottom: none;
    }}
    
    QLabel#PageTitle {{
        font-size: 24px;
        font-weight: 800;
        color: {t['TEXT_PRIMARY']};
    }}

    /* --- Cards: Soft & Elevated --- */
    QFrame#Card {{
        background-color: {t['BG_CARD']};
        border-radius: 20px;
        border: 1px solid {t['BORDER']};
    }}
    
    QFrame#Card:hover {{
        border: 1px solid {t['BORDER_FOCUS']}; 
        /* Subtle elevation effect via border color shift */
    }}

    /* --- Inputs: Relaxed & Friendly --- */
    QLineEdit, QTextEdit, QPlainTextEdit {{
        background-color: {t['BG_INPUT']};
        border: 1px solid {t['BORDER']};
        border-radius: 12px;
        padding: 14px 16px;
        font-size: 14px;
        color: {t['TEXT_PRIMARY']};
        selection-background-color: {t['PRIMARY']};
    }}
    
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
        border: 1px solid {t['PRIMARY']};
        background-color: {t['BG_CARD']};
    }}
    
    /* --- Dropdowns --- */
    QComboBox {{
        background-color: {t['BG_INPUT']};
        border: 1px solid {t['BORDER']};
        border-radius: 12px;
        padding: 12px 16px;
        color: {t['TEXT_PRIMARY']};
    }}
    
    QComboBox:focus {{
        border: 1px solid {t['PRIMARY']};
    }}
    
    QComboBox::drop-down {{
        border: none;
        padding-right: 16px;
    }}
    
    QComboBox QAbstractItemView {{
        background-color: {t['BG_CARD']};
        border: 1px solid {t['BORDER']};
        border-radius: 12px;
        padding: 8px;
        selection-background-color: {t['PRIMARY_SUBTLE']};
        selection-color: {t['PRIMARY']};
    }}
    
    /* --- Buttons: Massive & Clickable --- */
    QPushButton {{
        padding: 12px 24px;
        border-radius: 12px;
        font-weight: 600;
        font-size: 14px;
        border: none;
    }}
    
    /* Primary Action */
    QPushButton#BtnPrimary {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
            stop:0 {t['PRIMARY_GRADIENT_START']}, stop:1 {t['PRIMARY_GRADIENT_END']});
        color: white;
    }}
    QPushButton#BtnPrimary:hover {{
        background: {t['PRIMARY_HOVER']};
    }}
    QPushButton#BtnPrimary:pressed {{
        background: {t['PRIMARY_PRESSED']};
    }}
    
    /* Secondary / Outline */
    QPushButton#BtnSecondary {{
        background-color: {t['BG_INPUT']};
        color: {t['TEXT_PRIMARY']};
        border: 1px solid {t['BORDER']};
    }}
    QPushButton#BtnSecondary:hover {{
        background-color: {t['BG_HOVER']};
        border: 1px solid {t['TEXT_SECONDARY']};
    }}
    
    QPushButton#BtnOutline {{
        background: transparent;
        border: 1px solid {t['BORDER']};
        color: {t['TEXT_SECONDARY']};
    }}
    QPushButton#BtnOutline:hover {{
        border: 1px solid {t['PRIMARY']};
        color: {t['PRIMARY']};
        background-color: {t['PRIMARY_SUBTLE']};
    }}

    /* --- Tables: Clean & Spacious --- */
    QTableView {{
        background-color: {t['BG_CARD']};
        border: 1px solid {t['BORDER']};
        border-radius: 16px;
        gridline-color: transparent; /* No grid lines for cleaner look */
        selection-background-color: {t['PRIMARY_SUBTLE']};
        selection-color: {t['PRIMARY']};
    }}
    
    QTableView::item {{
        padding: 16px 20px; /* Massive padding */
        border-bottom: 1px solid {t['BORDER_SUBTLE']};
    }}
    
    QHeaderView::section {{
        background-color: {t['BG_CARD']};
        color: {t['TEXT_SECONDARY']};
        padding: 16px 20px;
        border: none;
        border-bottom: 2px solid {t['BORDER']};
        font-weight: 700;
        text-transform: uppercase;
        font-size: 12px;
        letter-spacing: 0.5px;
    }}

    /* --- Scrollbars: Minimalist --- */
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {t['BORDER']};
        border-radius: 4px;
        min-height: 40px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {t['TEXT_TERTIARY'] if 'TEXT_TERTIARY' in t else t['TEXT_SECONDARY']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

    /* --- Tab Widget --- */
    QTabWidget::pane {{
        border: 1px solid {t['BORDER']};
        border-radius: 16px;
        background: {t['BG_CARD']};
    }}
    QTabBar::tab {{
        background: transparent;
        color: {t['TEXT_SECONDARY']};
        padding: 14px 24px;
        font-weight: 600;
        border-bottom: 2px solid transparent;
        margin-right: 8px;
    }}
    QTabBar::tab:selected {{
        color: {t['PRIMARY']};
        border-bottom: 2px solid {t['PRIMARY']};
    }}
    QTabBar::tab:hover:!selected {{
        color: {t['TEXT_PRIMARY']};
    }}
    
    /* --- Group Box --- */
    QGroupBox {{
        border: 1px solid {t['BORDER']};
        border-radius: 16px;
        margin-top: 24px;
        padding-top: 24px;
        font-weight: 700;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top center;
        padding: 0 10px;
        color: {t['TEXT_PRIMARY']};
    }}
    
    /* --- Typography --- */
    QLabel#PageTitle {{
        font-size: 28px;
        font-weight: bold;
        color: {t['TEXT_PRIMARY']};
        padding-bottom: 10px;
    }}
    
    QLabel#SectionTitle {{
        font-size: 20px;
        font-weight: bold;
        color: {t['TEXT_SECONDARY']};
        padding: 10px 0;
    }}
    
    QLabel#StatValue {{
        font-size: 32px;
        font-weight: bold;
        color: {t['PRIMARY']};
    }}
    
    QLabel#Hint {{
        font-size: 13px;
        color: {t['TEXT_TERTIARY']};
        font-style: italic;
    }}
    
    /* --- Enhanced Badges --- */
    QLabel#BadgeSuccess {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {t['BADGE_SUCCESS_BG']}, 
            stop:1 {t['SUCCESS_LIGHT']});
        color: {t['BADGE_SUCCESS_TEXT']};
        border-radius: 6px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: bold;
    }}
    
    QLabel#BadgeWarning {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {t['BADGE_WARNING_BG']}, 
            stop:1 {t['WARNING_LIGHT']});
        color: {t['BADGE_WARNING_TEXT']};
        border-radius: 6px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: bold;
    }}
    
    QLabel#BadgeInfo {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {t['BADGE_INFO_BG']}, 
            stop:1 {t['INFO_LIGHT']});
        color: {t['BADGE_INFO_TEXT']};
        border-radius: 6px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: bold;
    }}
    
    QLabel#BadgeDanger {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {t['BADGE_DANGER_BG']}, 
            stop:1 {t['DANGER_LIGHT']});
        color: {t['BADGE_DANGER_TEXT']};
        border-radius: 6px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: bold;
    }}
    
    /* --- Message Box --- */
    QMessageBox {{
        background-color: {t['BG_CARD']};
    }}
    
    QMessageBox QLabel {{
        color: {t['TEXT_PRIMARY']};
    }}
    
    /* --- Calendar Widget --- */
    QCalendarWidget {{
        background-color: {t['BG_CARD']};
        border-radius: 12px;
    }}
    
    QCalendarWidget QToolButton {{
        background-color: {t['BG_HOVER']};
        color: {t['TEXT_PRIMARY']};
        border-radius: 8px;
        padding: 8px;
    }}
    
    QCalendarWidget QToolButton:hover {{
        background-color: {t['PRIMARY']};
        color: #FFFFFF;
    }}
    
    /* --- List Widget --- */
    QListWidget {{
        background-color: {t['BG_CARD']};
        border: 1px solid {t['BORDER']};
        border-radius: 12px;
        padding: 6px;
    }}
    
    QListWidget::item {{
        padding: 10px 14px;
        border-radius: 8px;
    }}
    
    QListWidget::item:hover {{
        background-color: {t['BG_HOVER']};
    }}
    
    QListWidget::item:selected {{
        background-color: {t['PRIMARY']};
        color: #FFFFFF;
    }}
    
    /* --- Tree Widget --- */
    QTreeWidget {{
        background-color: {t['BG_CARD']};
        border: 1px solid {t['BORDER']};
        border-radius: 12px;
    }}
    
    QTreeWidget::item {{
        padding: 8px;
    }}
    
    QTreeWidget::item:hover {{
        background-color: {t['BG_HOVER']};
    }}
    
    QTreeWidget::item:selected {{
        background-color: {t['PRIMARY']};
        color: #FFFFFF;
    }}
    
    /* --- Splitter --- */
    QSplitter::handle {{
        background-color: {t['BORDER']};
    }}
    
    QSplitter::handle:hover {{
        background-color: {t['PRIMARY']};
    }}
    
    /* --- Menu --- */
    QMenu {{
        background-color: {t['BG_CARD']};
        border: 1px solid {t['BORDER']};
        border-radius: 12px;
        padding: 8px;
    }}
    
    QMenu::item {{
        padding: 10px 30px;
        border-radius: 6px;
    }}
    
    QMenu::item:selected {{
        background-color: {t['PRIMARY']};
        color: #FFFFFF;
    }}
    
    QMenu::separator {{
        height: 1px;
        background-color: {t['BORDER']};
        margin: 6px 10px;
    }}
    """
