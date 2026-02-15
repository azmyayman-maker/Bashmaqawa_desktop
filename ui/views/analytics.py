
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QGridLayout, QLineEdit, QPushButton, QDialog, QDateEdit, QFileDialog, QMessageBox)
from PySide6.QtCore import Qt, QDate
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import arabic_reshaper
from bidi.algorithm import get_display
from ai.predictor import ProjectPredictor
from database.schema import get_connection
from datetime import datetime
from utils.pdf_generator import PDFReportGenerator
from ui.common_dialogs import DateRangeDialog
from utils.translation import tr

# Import AI components (with fallback)
try:
    from ai.ollama.service import get_ollama_service
    from ai.ollama.worker import OllamaWorker
    from ai.ollama.prompts import (
        SYSTEM_PROMPTS, 
        build_analytics_narrative_prompt
    )
    from config import load_config
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False

# RTL Support for Matplotlib
plt.rcParams['font.family'] = 'Segoe UI'

def fix_text(text):
    try:
        reshaped_text = arabic_reshaper.reshape(text)
        return get_display(reshaped_text)
    except:
        return text

class StatCard(QFrame):
    def __init__(self, title, value, color):
        super().__init__()
        self.setObjectName("Card")
        self.setFixedHeight(100)
        
        # Get Theme
        from config import load_config
        from ui.theme import LIGHT_THEME, DARK_THEME
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        layout = QVBoxLayout()
        
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 15, 20, 15)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-size: 13px; font-weight: 500; border: none;")
        
        lbl_value = QLabel(value)
        lbl_value.setStyleSheet(f"color: {t['TEXT_PRIMARY']}; font-size: 26px; font-weight: bold; border: none;")
        
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_value)
        self.setLayout(layout)

        self.setStyleSheet(f"""
            QFrame#Card {{
                background-color: {t['BG_CARD']};
                border-radius: 12px;
                border: 1px solid {t['BORDER']};
                border-left: 4px solid {color};
            }}
            QFrame#Card:hover {{
                border: 1px solid {color};
                border-left: 4px solid {color};
            }}
        """)

class RevenueChart(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor='#FFFFFF')
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.plot()

    def plot(self):
        self.axes.clear()
        
        # Fetch Data
        conn = get_connection()
        cursor = conn.cursor()
        
        # Group by Month (simplified for SQLite)
        cursor.execute("""
            SELECT strftime('%Y-%m', date) as month, SUM(amount) 
            FROM transactions 
            WHERE type = 'Income' 
            GROUP BY month 
            ORDER BY month DESC LIMIT 6
        """)
        data = cursor.fetchall()
        conn.close()
        
        # Process Data (Reverse to show chronological)
        data.reverse()
        
        raw_months = [datetime.strptime(row[0], '%Y-%m').strftime('%b') for row in data] if data else []
        revenue = [row[1] for row in data] if data else []
        
        months = []
        if not data:
            raw_months = ['Jan', 'Feb', 'Mar']
            revenue = [0, 0, 0]
            self.axes.text(1, 0, fix_text(tr("no_data")), ha='center', fontsize=12)
        
        # Fix Months Labels
        for m in raw_months:
            months.append(fix_text(m))

        # Get Theme
        from config import load_config
        from ui.theme import LIGHT_THEME, DARK_THEME
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        # Determine Matplotlib colors
        bg_color = t['BG_CARD']
        text_color = t['TEXT_PRIMARY']
        grid_color = t['BORDER']
        bar_color = t['PRIMARY']
        
        # Update figure facecolor
        self.fig.patch.set_facecolor(bg_color)
        self.axes.set_facecolor(bg_color)

        self.axes.bar(months, revenue, color=bar_color, width=0.5)
        self.axes.set_title(fix_text(tr("monthly_revenue")), fontsize=12, pad=20, loc='right', color=text_color)
        
        self.axes.spines['top'].set_visible(False)
        self.axes.spines['right'].set_visible(False)
        self.axes.spines['left'].set_visible(False)
        self.axes.spines['bottom'].set_color(grid_color)
        self.axes.tick_params(axis='x', colors=t['TEXT_SECONDARY'])
        self.axes.tick_params(axis='y', colors=t['TEXT_SECONDARY'], left=False)
        self.axes.grid(axis='y', linestyle='--', alpha=0.3, color=grid_color)
        self.fig.tight_layout()
        self.draw()

class AnalyticsView(QWidget):
    def __init__(self):
        super().__init__()
        self.ai = ProjectPredictor()
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Title Row
        # Get Theme
        from config import load_config
        from ui.theme import LIGHT_THEME, DARK_THEME
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        header = QHBoxLayout()
        title = QLabel(tr("analytics_title"))
        title.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {t['TEXT_PRIMARY']};")
        
        export_btn = QPushButton(tr("export_pdf_btn"))
        export_btn.setObjectName("BtnDanger") 
        # export_btn.setStyleSheet(...) -> Handled by QSS BtnDanger now
        export_btn.clicked.connect(self.show_export_dialog)
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(export_btn)
        
        layout.addLayout(header)
        layout.addSpacing(20)
        
        # Stats Grid
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(20)
        
        # Fetch Real Stats
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Income'")
        total_revenue = cursor.fetchone()[0] or 0
        
        cursor.execute("SELECT count(*) FROM projects WHERE status='Active'")
        active_projects = cursor.fetchone()[0] or 0
        
        avg_time = "14 يوماً"
        
        conn.close()
        
        self.stat_rev = StatCard(tr("total_income"), f"{total_revenue:,.0f} ج.م", t['SUCCESS'])
        self.stat_proj = StatCard(tr("active_projects"), f"{active_projects} {tr('projects_in_report').split(' ')[-1] if ' ' in tr('projects_in_report') else 'Projects'}", t['PRIMARY'])
        self.stat_time = StatCard(tr("avg_execution_time"), avg_time, t['WARNING'])
        
        stats_layout.addWidget(self.stat_rev)
        stats_layout.addWidget(self.stat_proj)
        stats_layout.addWidget(self.stat_time)
        
        layout.addLayout(stats_layout)
        layout.addSpacing(30)
        
        # Content Split
        content = QHBoxLayout()
        
        # Chart
        chart_frame = QFrame()
        chart_frame.setObjectName("Card")
        chart_layout = QVBoxLayout(chart_frame)
        self.chart = RevenueChart()
        chart_layout.addWidget(self.chart)
        content.addWidget(chart_frame, stretch=2)
        
        content.addSpacing(20)
        
        # AI Widget
        ai_frame = QFrame()
        ai_frame.setObjectName("Card")
        ai_layout = QVBoxLayout(ai_frame)
        ai_layout.setContentsMargins(20, 20, 20, 20)
        
        ai_title = QLabel(tr("ai_predictor_title"))
        ai_title.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {t['ACCENT_INDIGO']};")
        ai_layout.addWidget(ai_title)
        
        ai_layout.addSpacing(15)
        
        form_layout = QGridLayout()
        self.area_input = QLineEdit()
        self.area_input.setPlaceholderText(tr("area"))
        form_layout.addWidget(QLabel(f"{tr('area')}:"), 0, 0)
        form_layout.addWidget(self.area_input, 0, 1)
        
        self.workers_input = QLineEdit()
        self.workers_input.setPlaceholderText(tr("workers_count"))
        form_layout.addWidget(QLabel(f"{tr('workers_count')}:"), 1, 0)
        form_layout.addWidget(self.workers_input, 1, 1)
        
        ai_layout.addLayout(form_layout)
        
        predict_btn = QPushButton(tr("predict_duration_btn"))
        predict_btn.setStyleSheet(f"background-color: {t['ACCENT_INDIGO']}; color: white; border-radius: 6px; padding: 10px; font-weight: bold;")
        predict_btn.clicked.connect(self.calculate_prediction)
        ai_layout.addWidget(predict_btn)
        
        self.result_lbl = QLabel(f"{tr('expected_duration')}: -- {tr('day_unit')}")
        self.result_lbl.setAlignment(Qt.AlignCenter)
        self.result_lbl.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {t['TEXT_PRIMARY']}; margin-top: 10px;")
        ai_layout.addWidget(self.result_lbl)
        
        ai_layout.addStretch()
        content.addWidget(ai_frame, stretch=1)
        
        layout.addLayout(content)
        
        # --- AI Narrative Section ---
        if AI_AVAILABLE:
            layout.addSpacing(20)
            
            narrative_frame = QFrame()
            narrative_frame.setObjectName("Card")
            narrative_layout = QVBoxLayout(narrative_frame)
            narrative_layout.setContentsMargins(20, 16, 20, 16)
            
            # Header
            nar_header = QHBoxLayout()
            nar_title = QLabel("🤖 " + (tr("ai_smart_report") if tr("ai_smart_report") != "ai_smart_report" else "تقرير ذكي"))
            nar_title.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {t['ACCENT_PURPLE']};")
            
            self.nar_generate_btn = QPushButton(tr("generate") if tr("generate") != "generate" else "توليد")
            self.nar_generate_btn.setStyleSheet(f"background-color: {t['ACCENT_PURPLE']}; color: white; padding: 6px 16px; border-radius: 4px;")
            self.nar_generate_btn.clicked.connect(self.generate_narrative)
            
            nar_header.addWidget(nar_title)
            nar_header.addStretch()
            nar_header.addWidget(self.nar_generate_btn)
            narrative_layout.addLayout(nar_header)
            
            # Narrative text
            self.narrative_lbl = QLabel(tr("click_generate") if tr("click_generate") != "click_generate" else "اضغط 'توليد' للحصول على ملخص سردي ذكي")
            self.narrative_lbl.setWordWrap(True)
            self.narrative_lbl.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-style: italic; padding: 10px 0;")
            narrative_layout.addWidget(self.narrative_lbl)
            
            layout.addWidget(narrative_frame)
            self.ai_worker = None
        
        self.setLayout(layout)
        
    def calculate_prediction(self):
        try:
            area = float(self.area_input.text())
            workers = float(self.workers_input.text())
            days = self.ai.predict_duration(area, workers)
            self.result_lbl.setText(f"{tr('expected_duration')}: {days} {tr('days_unit')}")
            self.result_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #166534; margin-top: 10px;")
        except ValueError:
            self.result_lbl.setText(tr("err_invalid_numbers"))
            self.result_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #DC2626; margin-top: 10px;")
    
    def generate_narrative(self):
        """Generate AI narrative summary of analytics data."""
        if not AI_AVAILABLE:
            return
        
        self.nar_generate_btn.setEnabled(False)
        self.nar_generate_btn.setText("جاري التوليد...")
        self.narrative_lbl.setText("🔄 جاري تحليل البيانات...")
        self.narrative_lbl.setStyleSheet("color: #8B5CF6; font-style: italic;")
        
        try:
            # Gather stats
            conn = get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Income'")
            total_income = cursor.fetchone()[0] or 0
            
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Expense'")
            total_expenses = cursor.fetchone()[0] or 0
            
            cursor.execute("SELECT count(*) FROM projects WHERE status='Active'")
            active_projects = cursor.fetchone()[0] or 0
            
            cursor.execute("SELECT count(*) FROM projects WHERE status='Completed'")
            completed_projects = cursor.fetchone()[0] or 0
            
            cursor.execute("SELECT count(*) FROM workers")
            total_workers = cursor.fetchone()[0] or 0
            
            conn.close()
            
            stats = {
                'total_income': total_income,
                'total_expenses': total_expenses,
                'active_projects': active_projects,
                'completed_projects': completed_projects,
                'total_workers': total_workers
            }
            
            # Request AI
            cfg = load_config()
            service = get_ollama_service(cfg)
            
            if not service.is_available():
                self._show_narrative_error("خادم Ollama غير متاح")
                return
            
            self.ai_worker = OllamaWorker(service)
            self.ai_worker.response_ready.connect(self._on_narrative_received)
            self.ai_worker.error_occurred.connect(self._show_narrative_error)
            
            prompt = build_analytics_narrative_prompt(stats)
            self.ai_worker.generate_async(
                prompt=prompt,
                system=SYSTEM_PROMPTS["analytics"],
                temperature=0.7
            )
            
        except Exception as e:
            self._show_narrative_error(f"خطأ: {str(e)[:50]}")
    
    def _on_narrative_received(self, response: str):
        """Handle AI narrative response."""
        self._reset_narrative_btn()
        self.narrative_lbl.setText(response.strip())
        self.narrative_lbl.setStyleSheet("color: #1E293B; font-size: 14px; line-height: 1.5;")
    
    def _show_narrative_error(self, error: str):
        """Show narrative error."""
        self._reset_narrative_btn()
        self.narrative_lbl.setText(f"⚠️ {error}")
        self.narrative_lbl.setStyleSheet("color: #DC2626; font-style: italic;")
    
    def _reset_narrative_btn(self):
        """Reset narrative button."""
        if hasattr(self, 'nar_generate_btn'):
            self.nar_generate_btn.setEnabled(True)
            self.nar_generate_btn.setText(tr("generate") if tr("generate") != "generate" else "توليد")

    def show_export_dialog(self):
        dlg = DateRangeDialog(self)
        if dlg.exec():
            start_date, end_date = dlg.get_dates()
            self.export_pdf(start_date, end_date)
            
    def export_pdf(self, start_date, end_date):
        # 1. Select Path
        path, _ = QFileDialog.getSaveFileName(self, tr("export_pdf_btn"), "Analytics_Report.pdf", "PDF Files (*.pdf)")
        if not path: return
        
        # 2. Fetch Data
        conn = get_connection()
        cursor = conn.cursor()
        
        # Financial Summary
        cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Income' AND date BETWEEN ? AND ?", (start_date, end_date))
        income = cursor.fetchone()[0] or 0
        cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Expense' AND date BETWEEN ? AND ?", (start_date, end_date))
        expense = cursor.fetchone()[0] or 0
        
        # Projects Analysis
        cursor.execute("""
            SELECT p.name, p.client_name, p.status, SUM(t.amount) as total_expenses
            FROM projects p
            LEFT JOIN transactions t ON p.id = t.project_id
            WHERE t.type = 'Expense' AND t.date BETWEEN ? AND ?
            GROUP BY p.id
        """, (start_date, end_date))
        projects_data = []
        rows = cursor.fetchall()
        for r in rows:
            expense_val = r[3] if r[3] is not None else 0
            projects_data.append([r[0], r[1], r[2], f"{expense_val:,.0f}"])
        
        conn.close()
        
        # 3. Generate Report using Generic Generator
        sections = [
            {
                'title': tr("financial_summary"),
                'type': 'kv_grid',
                'data': {
                    tr("total_income"): f"{income:,.2f} ج.م",
                    tr("total_expense"): f"{expense:,.2f} ج.م",
                    tr("net_profit"): f"{(income - expense):,.2f} ج.م"
                }
            },
            {
                'title': tr("projects_analysis"),
                'type': 'table',
                'headers': [tr("project_name"), tr("client"), tr("status"), tr("total_expense")],
                'data': projects_data
            }
        ]
        
        try:
            gen = PDFReportGenerator(path)
            gen.generate_report(tr("analytics_title"), (start_date, end_date), sections)
            QMessageBox.information(self, tr("success"), tr("report_exported_success"))
        except Exception as e:
            QMessageBox.critical(self, tr("error"), f"{tr('error')}:\n{str(e)}")
