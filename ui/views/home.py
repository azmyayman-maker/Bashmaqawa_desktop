from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QGridLayout, QPushButton, QTableView, QHeaderView, QFileDialog, QMessageBox,
                               QSplitter, QScrollArea, QSizePolicy, QProgressBar)
from PySide6.QtCore import Qt, QAbstractTableModel, QThread, Signal, QSize
from PySide6.QtGui import QColor, QBrush, QIcon
from database.manager import DatabaseManager
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from database.schema import get_connection
from ui.common_dialogs import DateRangeDialog, DailyLogsDialog
from utils.pdf_generator import PDFReportGenerator
from utils.translation import tr
import datetime

# Import charts
try:
    from utils.charts import CashFlowChart, ProjectProgressChart
    CHARTS_AVAILABLE = True
except ImportError:
    CHARTS_AVAILABLE = False

# Import AI components
try:
    from ai.qwen_engine.connector import QwenConnector
    from ai.qwen_engine.config import load_qwen_config
    
    def build_dashboard_insight_prompt(summary: dict) -> str:
        return f"""بناءً على بيانات لوحة التحكم التالية، قدم 3 رؤى تحليلية استراتيجية قصيرة:
السيولة: {summary.get('total_liquidity', 0):,.0f}
المشاريع النشطة: {summary.get('active_projects', 0)}
العمال: {summary.get('total_workers', 0)}
السلف: {summary.get('total_advances', 0):,.0f}"""
    
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False


class RecentTransactionsModel(QAbstractTableModel):
    def __init__(self, transactions):
        super().__init__()
        self._data = transactions
        self.columns = [tr("date"), tr("description"), tr("amount"), tr("type")]

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
            
        trans = self._data[index.row()]
        # (id, desc, amount, type, date, cat, acc_name)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return trans[4] # Date
            if col == 1: return trans[1] # Desc
            if col == 2: return f"{trans[2]:,.0f}" # Amount
            if col == 3: return "دخل" if trans[3] == "Income" else "صرف"

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.ForegroundRole:
            t_type = trans[3]
            if index.column() == 2 or index.column() == 3:
                if t_type == "Income": return QBrush(QColor("#10B981"))
                if t_type == "Expense": return QBrush(QColor("#EF4444"))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None


class AnimatedStatCard(QFrame):
    """Professional Stat Card with Premium Enterprise Aesthetics."""
    def __init__(self, title, value, icon_char, color="#2563EB", parent=None):
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        # Determine background for icon based on theme
        icon_bg = f"{color}15" if len(color) == 7 else color # Simple opacity hack or use theme util
        
        self.setStyleSheet(f"""
            QFrame#StatCard {{
                background-color: {t['BG_CARD']};
                border-radius: 20px;
                border: 1px solid {t['BORDER']};
            }}
            QFrame#StatCard:hover {{
                border: 1px solid {color};
                background-color: {t['BG_HOVER']};
                margin-top: -2px; /* Lift effect */
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        
        # Header: Icon + Title
        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)
        
        # Icon Container
        icon_label = QLabel(icon_char)
        icon_label.setFixedSize(42, 42)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet(f"""
            background-color: {color}1A; /* 10% opacity approx */
            color: {color};
            border-radius: 12px;
            font-size: 20px;
        """)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(f"font-size: 14px; color: {t['TEXT_SECONDARY']}; font-weight: 600;")
        
        header_layout.addWidget(icon_label)
        header_layout.addWidget(lbl_title)
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Value Row
        self.lbl_value = QLabel(value)
        self.lbl_value.setStyleSheet(f"""
            font-size: 32px; 
            font-weight: 800; 
            color: {t['TEXT_PRIMARY']};
            font-family: 'Segoe UI', sans-serif;
            margin-top: 8px;
        """)
        layout.addWidget(self.lbl_value)
        
        # Trend / Footer
        self.trend_layout = QHBoxLayout()
        self.lbl_trend = QLabel()
        self.trend_layout.addWidget(self.lbl_trend)
        self.trend_layout.addStretch()
        
        # Decorative watermark icon (subtle)
        self.lbl_watermark = QLabel(icon_char)
        self.lbl_watermark.setStyleSheet(f"color: {t['BORDER']}; font-size: 60px; opacity: 0.1;")
        # Note: Absolute positioning for watermark is tricky in QFrame layouts, keeping it simple for now
        
        layout.addLayout(self.trend_layout)
        
    def set_value(self, value):
        self.lbl_value.setText(value)
        
    def set_trend(self, percent, is_positive_good=True):
        """Set trend indicator."""
        if percent is None:
            self.lbl_trend.setText("--")
            self.lbl_trend.setStyleSheet("color: gray;")
            return
            
        is_up = percent >= 0
        color = "#10B981" if (is_up == is_positive_good) else "#EF4444"
        arrow = "↗" if is_up else "↘"
        
        self.lbl_trend.setText(f"{arrow} {abs(percent):.1f}% عن الشهر الماضي")
        self.lbl_trend.setStyleSheet(f"color: {color}; font-size: 13px; font-weight: 700;")


class QuickActionBtn(QPushButton):
    """Modern Gradient Action Card."""
    def __init__(self, title, subtitle, icon_char, color_start, color_end):
        super().__init__()
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(110)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        self.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {color_start}, stop:1 {color_end});
                border: none;
                border-radius: 20px;
                text-align: left;
                padding: 0px;
            }}
            QPushButton:hover {{
                margin-top: -2px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {color_end}, stop:1 {color_start});
            }}
        """)
        
        # Internal Layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 0, 24, 0)
        layout.setSpacing(16)
        
        # Icon
        lbl_icon = QLabel(icon_char)
        lbl_icon.setStyleSheet("font-size: 32px; color: rgba(255,255,255,0.95); background: transparent;")
        lbl_icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_icon)
        
        # Text Column
        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)
        text_layout.setAlignment(Qt.AlignVCenter)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 16px; font-weight: 800; color: white; background: transparent;")
        
        lbl_sub = QLabel(subtitle)
        lbl_sub.setStyleSheet("font-size: 12px; color: rgba(255,255,255,0.85); background: transparent;")
        
        text_layout.addWidget(lbl_title)
        text_layout.addWidget(lbl_sub)
        
        layout.addLayout(text_layout)
        layout.addStretch()
        
        # Arrow indicator
        lbl_arrow = QLabel("←") # RTL arrow, or use → for LTR
        lbl_arrow.setStyleSheet("font-size: 20px; color: rgba(255,255,255,0.6); background: transparent;")
        layout.addWidget(lbl_arrow)


class AIInsightsSection(QFrame):
    """Compact AI Commander / Insights Panel."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        cfg = load_config()
        self.t = DARK_THEME if cfg.get("theme") == "dark" else LIGHT_THEME
        
        # Gradient border style
        self.setStyleSheet(f"""
            QFrame#Card {{
                background-color: {self.t['BG_CARD']};
                border-radius: 20px;
                border: 1px solid {self.t['BORDER']};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        h_layout = QHBoxLayout()
        title = QLabel(tr("ai_insights"))
        title.setStyleSheet(f"font-weight: 700; font-size: 16px; color: {self.t['TEXT_PRIMARY']};")
        
        btn_refresh = QPushButton("⟳")
        btn_refresh.setFixedSize(28, 28)
        btn_refresh.setCursor(Qt.PointingHandCursor)
        btn_refresh.clicked.connect(self.refresh_insights)
        btn_refresh.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: 1px solid {self.t['BORDER']}; border-radius: 6px; color: {self.t['TEXT_SECONDARY']}; }}
            QPushButton:hover {{ color: {self.t['PRIMARY']}; border-color: {self.t['PRIMARY']}; }}
        """)
        
        h_layout.addWidget(title)
        h_layout.addStretch()
        h_layout.addWidget(btn_refresh)
        layout.addLayout(h_layout)
        
        layout.addSpacing(12)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        
        self.content_lbl = QLabel(tr("loading"))
        self.content_lbl.setWordWrap(True)
        self.content_lbl.setAlignment(Qt.AlignTop | Qt.AlignRight)
        self.content_lbl.setStyleSheet(f"color: {self.t['TEXT_SECONDARY']}; font-size: 14px; line-height: 1.6;")
        
        scroll.setWidget(self.content_lbl)
        layout.addWidget(scroll)
        
        self.summary_data = None
        
    def set_data(self, summary):
        self.summary_data = summary
        
    def refresh_insights(self):
        if not AI_AVAILABLE or not self.summary_data:
            self.content_lbl.setText("AI غير متصل أو لا توجد بيانات.")
            return

        self.content_lbl.setText("جاري التحليل... يرجى الانتظار")
        
        # Threaded AI call
        class Worker(QThread):
            done = Signal(str)
            def __init__(self, sum_data):
                super().__init__()
                self.sum_data = sum_data
            def run(self):
                try:
                    cfg = load_qwen_config()
                    q = QwenConnector(cfg)
                    prompt = build_dashboard_insight_prompt(self.sum_data)
                    resp = q.generate(prompt, max_tokens=200)
                    self.done.emit(q.extract_response_text(resp))
                except Exception as e:
                    self.done.emit(f"Error: {e}")
                    
        self.w = Worker(self.summary_data)
        self.w.done.connect(self.update_text)
        self.w.start()
        
    def update_text(self, text):
        clean_text = text.replace('*', '•').strip()
        self.content_lbl.setText(clean_text)


class HomeView(QWidget):
    def __init__(self, parent_callback=None):
        super().__init__()
        self.parent_callback = parent_callback
        
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.t = DARK_THEME if self.is_dark else LIGHT_THEME
        
        # Main Layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Scroll Area for entire dashboard
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        
        content = QWidget()
        content.setStyleSheet(f"background-color: {self.t['BG_MAIN']};")
        self.grid = QGridLayout(content)
        self.grid.setContentsMargins(40, 40, 40, 40)
        self.grid.setSpacing(24)
        
        # --- 1. Header (Greeting & Actions) ---
        self.init_header()
        
        # --- 2. Stat Cards Row (Row 1) ---
        self.init_stats()
        
        # --- 3. Main Dashboard Grid ---
        
        # Row 2: Charts (Span 2 cols) + Quick Actions (Span 1 col)
        
        # Financial Overview Chart Container
        chart_container = QFrame()
        chart_container.setObjectName("Card")
        chart_container.setStyleSheet(f"""
            QFrame#Card {{
                background-color: {self.t['BG_CARD']};
                border-radius: 20px;
                border: 1px solid {self.t['BORDER']};
            }}
        """)
        chart_layout = QVBoxLayout(chart_container)
        chart_layout.setContentsMargins(24, 24, 24, 24)
        
        chart_h = QHBoxLayout()
        chart_icon = QLabel("📊") # Simple decoration
        chart_icon.setStyleSheet("font-size: 20px;")
        chart_title = QLabel(tr("financial_overview"))
        chart_title.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {self.t['TEXT_PRIMARY']};")
        chart_h.addWidget(chart_icon)
        chart_h.addWidget(chart_title)
        chart_h.addStretch()
        chart_layout.addLayout(chart_h)
        chart_layout.addSpacing(16)
        
        if CHARTS_AVAILABLE:
            self.cash_chart = CashFlowChart(height=3)
            chart_layout.addWidget(self.cash_chart)
        
        self.grid.addWidget(chart_container, 2, 0, 1, 2)
        
        # Quick Actions Section (Right Side)
        actions_container = QWidget()
        actions_layout = QVBoxLayout(actions_container)
        # actions_layout.setContentsMargins(0, 0, 0, 0)
        actions_layout.setSpacing(16)
        
        # Header for Actions
        act_head = QLabel("إجراءات سريعة")
        act_head.setStyleSheet(f"color: {self.t['TEXT_SECONDARY']}; font-weight: 700; margin-bottom: 8px;")
        actions_layout.addWidget(act_head)
        
        self.btn_new_proj = QuickActionBtn(tr("new_project"), "إضافة مشروع جديد", "+", "#3A86FF", "#5C9AFF")
        self.btn_new_worker = QuickActionBtn(tr("register_worker"), "تسجيل عامل جديد", "👤", "#10B981", "#34D399")
        self.btn_log = QuickActionBtn(tr("daily_logs_title"), "تسجيل يوميات العمل", "📝", "#F59E0B", "#FBBF24")
        
        if self.parent_callback:
            self.btn_new_proj.clicked.connect(lambda: self.parent_callback("projects"))
            self.btn_new_worker.clicked.connect(lambda: self.parent_callback("workforce"))
            self.btn_log.clicked.connect(self.open_daily_logs)
            
        actions_layout.addWidget(self.btn_new_proj)
        actions_layout.addWidget(self.btn_new_worker)
        actions_layout.addWidget(self.btn_log)
        actions_layout.addStretch()
        
        self.grid.addWidget(actions_container, 2, 2, 1, 1) # Occupy 3rd column
        
        # --- 4. Bottom Row (Row 3, 3 Columns) ---
        
        # Col 0: Project Progress
        prog_frame = QFrame()
        prog_frame.setObjectName("Card")
        prog_frame.setStyleSheet(f"QFrame#Card {{ background: {self.t['BG_CARD']}; border-radius: 20px; border: 1px solid {self.t['BORDER']}; }}")
        prog_layout = QVBoxLayout(prog_frame)
        prog_layout.setContentsMargins(24, 24, 24, 24)
        
        prog_title = QLabel("تقدم المشاريع مالياً")
        prog_title.setStyleSheet(f"font-weight: 700; font-size: 16px; color: {self.t['TEXT_PRIMARY']};")
        prog_layout.addWidget(prog_title)
        prog_layout.addSpacing(16)
        
        if CHARTS_AVAILABLE:
            self.prog_chart = ProjectProgressChart(height=2.5)
            # self.prog_chart.setMinimumHeight(250)
            prog_layout.addWidget(self.prog_chart)
            
        self.grid.addWidget(prog_frame, 3, 0)
        
        # Col 1: Recent Transactions
        trans_frame = QFrame()
        trans_frame.setObjectName("Card")
        trans_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        trans_frame.setStyleSheet(f"QFrame#Card {{ background: {self.t['BG_CARD']}; border-radius: 20px; border: 1px solid {self.t['BORDER']}; }}")
        trans_layout = QVBoxLayout(trans_frame)
        trans_layout.setContentsMargins(24, 24, 24, 24)
        
        trans_h = QHBoxLayout()
        trans_lbl = QLabel(tr("recent_transactions"))
        trans_lbl.setStyleSheet(f"font-weight: 700; font-size: 16px; color: {self.t['TEXT_PRIMARY']};")
        btn_all = QPushButton("عرض الكل ←")
        btn_all.setCursor(Qt.PointingHandCursor)
        btn_all.setStyleSheet(f"background: transparent; color: {self.t['PRIMARY']}; font-weight: 600; border: none; font-size: 13px;")
        if self.parent_callback:
            btn_all.clicked.connect(lambda: self.parent_callback("financial"))
            
        trans_h.addWidget(trans_lbl)
        trans_h.addStretch()
        trans_h.addWidget(btn_all)
        trans_layout.addLayout(trans_h)
        trans_layout.addSpacing(10)
        
        self.recent_table = QTableView()
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.horizontalHeader().setVisible(False)
        self.recent_table.setShowGrid(False)
        self.recent_table.setSelectionMode(QTableView.NoSelection)
        self.recent_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.recent_table.setStyleSheet(f"""
            QTableView {{ border: none; background: transparent; }}
            QTableView::item {{ padding: 12px 0px; border-bottom: 1px solid {self.t['BORDER_SUBTLE']}; }}
        """)
        trans_layout.addWidget(self.recent_table)
        
        self.grid.addWidget(trans_frame, 3, 1)
        
        # Col 2: AI Insights
        if AI_AVAILABLE:
            self.ai_card = AIInsightsSection()
            self.grid.addWidget(self.ai_card, 3, 2)
            
        # Set Column Stretches (Equality)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)
        self.grid.setColumnStretch(2, 1)
        
        # Make Row 2 (Charts/Actions) taller
        self.grid.setRowStretch(2, 2)
        self.grid.setRowStretch(3, 2)
        
        scroll.setWidget(content)
        main_layout.addWidget(scroll)
        
        self.refresh_data()

    def init_header(self):
        h_layout = QHBoxLayout()
        
        # Greeting Box
        v_box = QVBoxLayout()
        v_box.setSpacing(4)
        
        hour = datetime.datetime.now().hour
        greeting = "صباح الخير" if 5 <= hour < 12 else "طاب مساؤك" if 12 <= hour < 18 else "مرحباً"
        
        # Using HTML for rich text in label
        lbl_greet = QLabel(f"{greeting}، <span style='color:{self.t['PRIMARY']}'>يا بشمهندس</span> 👋")
        lbl_greet.setStyleSheet(f"font-size: 32px; font-weight: 800; color: {self.t['TEXT_PRIMARY']}; font-family: 'Segoe UI', sans-serif;")
        
        date_str = datetime.datetime.now().strftime("%A, %d %B %Y")
        lbl_date = QLabel(date_str)
        lbl_date.setStyleSheet(f"font-size: 16px; color: {self.t['TEXT_SECONDARY']}; font-weight: 500;")
        
        v_box.addWidget(lbl_greet)
        v_box.addWidget(lbl_date)
        h_layout.addLayout(v_box)
        
        h_layout.addStretch()
        
        # Export Report Button
        self.btn_export = QPushButton(f" {tr('export_summary_report')}")
        self.btn_export.setIcon(QIcon("ui/assets/download.svg")) # Placeholder if no icon, text will show
        self.btn_export.setObjectName("BtnOutline")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.setFixedSize(160, 45)
        self.btn_export.setStyleSheet(f"""
            QPushButton {{
                border: 1px solid {self.t['BORDER']};
                border-radius: 12px;
                color: {self.t['TEXT_PRIMARY']};
                background: {self.t['BG_CARD']};
                font-weight: 600;
            }}
            QPushButton:hover {{
                border-color: {self.t['PRIMARY']};
                color: {self.t['PRIMARY']};
                background: {self.t['PRIMARY_SUBTLE']};
            }}
        """)
        self.btn_export.clicked.connect(self.export_report)
        h_layout.addWidget(self.btn_export)
        
        self.grid.addLayout(h_layout, 0, 0, 1, 3)

    def init_stats(self):
        # 4 Stats across the top
        self.stat_liquidity = AnimatedStatCard(tr("total_liquidity"), "...", "💰", "#3B82F6")
        self.stat_projects = AnimatedStatCard(tr("active_projects"), "...", "🏗️", "#10B981")
        self.stat_workers = AnimatedStatCard(tr("registered_workers"), "...", "👷", "#F59E0B")
        self.stat_advances = AnimatedStatCard(tr("outstanding_advances"), "...", "💸", "#EF4444")
        
        # Add to Grid individually to control spacing via Grid Layout, or use HBox
        # Using HLayout for tighter group
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(24) 
        
        self.stat_liquidity.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.stat_projects.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.stat_workers.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.stat_advances.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        
        stats_layout.addWidget(self.stat_liquidity)
        stats_layout.addWidget(self.stat_projects)
        stats_layout.addWidget(self.stat_workers)
        stats_layout.addWidget(self.stat_advances)
        
        self.grid.addLayout(stats_layout, 1, 0, 1, 3)

    def open_daily_logs(self):
        dlg = DailyLogsDialog(self)
        dlg.exec()

    def refresh_data(self):
        db = DatabaseManager()
        summary = db.get_dashboard_summary()
        trends = db.get_dashboard_trends() 
        
        # Update Stats
        self.stat_liquidity.set_value(f"{summary['total_liquidity']:,.0f} ج.م")
        self.stat_liquidity.set_trend(trends.get('income_trend'), is_positive_good=True) 
        
        self.stat_projects.set_value(str(summary['active_projects']))
        # We don't have project count trend yet in backend probably, leaving empty or random
        self.stat_projects.set_trend(None)
        
        self.stat_workers.set_value(str(summary['total_workers']))
        self.stat_workers.set_trend(None)
        
        self.stat_advances.set_value(f"{summary['total_advances']:,.0f} ج.م")
        # For advances, if trend is UP, that is bad (False)
        # Assuming we had an advances trend, but we only have income_trend for now in the stub
        self.stat_advances.set_trend(None)
        
        # Charts
        if CHARTS_AVAILABLE:
            # Cash Flow
            data = db.get_cash_flow_data(6)
            self.cash_chart.update_chart(data)
            
            # Progress
            # progs = db.get_project_financial_progress(5)
            # self.prog_chart.update_chart(progs)
            # NOTE: Optimization - only update if visible or data changed. For now direct update.
            # Error handling: if no projects, pass empty
            try:
                progs = db.get_project_financial_progress(5)
                self.prog_chart.update_chart(progs)
            except:
                pass
            
        # Recent Trans
        trans = db.get_recent_transactions(5) # Get 5 rows
        self.recent_table.setModel(RecentTransactionsModel(trans))
        
        # AI
        if AI_AVAILABLE and hasattr(self, 'ai_card'):
            self.ai_card.set_data(summary)
            
    def export_report(self):
        dlg = DateRangeDialog(self)
        if dlg.exec():
            start_date, end_date = dlg.get_dates()
            path, _ = QFileDialog.getSaveFileName(self, "حفظ تقرير الملخص", "Dashboard_Report.pdf", "PDF Files (*.pdf)")
            if not path: return
            
            conn = get_connection()
            cursor = conn.cursor()
            
            # Financials in period
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Income' AND date BETWEEN ? AND ?", (start_date, end_date))
            income = cursor.fetchone()[0] or 0
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Expense' AND date BETWEEN ? AND ?", (start_date, end_date))
            expense = cursor.fetchone()[0] or 0
            
            # Active Projects in period
            cursor.execute("SELECT count(*) FROM projects WHERE (start_date BETWEEN ? AND ?) OR status='Active'", (start_date, end_date))
            active_projs = cursor.fetchone()[0] or 0
            
            conn.close()
            
            sections = [
                {
                    'title': tr("period_summary"),
                    'type': 'kv_grid',
                    'data': {
                        'الفترة': f"{start_date} إلى {end_date}",
                        tr("active_projects"): str(active_projs),
                        tr("total_income"): f"{income:,.2f}",
                        tr("total_expense"): f"{expense:,.2f}",
                        tr("net_total"): f"{(income - expense):,.2f}"
                    }
                }
            ]
            
            gen = PDFReportGenerator(path)
            gen.generate_report(tr("dashboard_title"), (start_date, end_date), sections)
            QMessageBox.information(self, tr("success"), tr("report_exported_success"))
