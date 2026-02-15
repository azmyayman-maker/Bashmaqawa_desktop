from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QFrame, QTableView, QHeaderView, QAbstractItemView, QPushButton,
                               QDialog, QScrollArea, QGridLayout, QLineEdit, QComboBox, QFormLayout, QMessageBox, QMenu)
from PySide6.QtCore import Qt, QAbstractTableModel
from PySide6.QtGui import QColor, QBrush, QAction
from database.manager import DatabaseManager
from config import load_config
from ui.theme import LIGHT_THEME, DARK_THEME
from database.schema import get_connection
from ui.common_dialogs import DateRangeDialog
from utils.pdf_generator import PDFReportGenerator
from PySide6.QtWidgets import QFileDialog 
from utils.translation import tr 

# Import AI components (with fallback)
try:
    from ai.ollama.service import get_ollama_service
    from ai.ollama.worker import OllamaWorker
    from ai.ollama.prompts import (
        SYSTEM_PROMPTS, 
        build_project_risk_prompt,
        format_risk_response
    )
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False

class ProjectsTableModel(QAbstractTableModel):
    def __init__(self, projects):
        super().__init__()
        self._data = projects
        self.columns = [tr("seq"), tr("project_name"), tr("client"), tr("area"), tr("price_per_m"), tr("status")]
        
        # Determine Theme Logic Once (for performance)
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.theme = DARK_THEME if self.is_dark else LIGHT_THEME

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
            
        project = self._data[index.row()]
        # (id, name, client, location, area, price, start, status)
        
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0: return str(project[0])
            if col == 1: return project[1]
            if col == 2: return project[2]
            if col == 3: return f"{project[4]:,} م²"
            if col == 4: return f"{project[5]} ج.م"
            if col == 5: return project[7] # Status

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.BackgroundRole and index.column() == 5:
            status = project[7]
            t = self.theme
            
            if status == "Active": return QBrush(QColor(t["BADGE_SUCCESS_BG"])) 
            if status == "Pending": return QBrush(QColor(t["BADGE_WARNING_BG"])) 
            if status == "Completed": return QBrush(QColor(t["BADGE_INFO_BG"])) 
            return QBrush(QColor(t["BG_MAIN"]))

        if role == Qt.ForegroundRole and index.column() == 5:
            # Semantic Text Colors
            status = project[7]
            t = self.theme
            
            if status == "Active": return QBrush(QColor(t["BADGE_SUCCESS_TEXT"])) 
            if status == "Pending": return QBrush(QColor(t["BADGE_WARNING_TEXT"])) 
            if status == "Completed": return QBrush(QColor(t["BADGE_INFO_TEXT"])) 
            return QBrush(QColor(t["TEXT_PRIMARY"]))

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.columns[section]
        return None

class ProjectDetailsDialog(QDialog):
    def __init__(self, project_id, parent=None):
        super().__init__(parent)
        self.project_id = project_id
        self.setWindowTitle(tr("project_details_title"))
        self.resize(600, 700)
        # self.setLayoutDirection(Qt.RightToLeft)
        
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)
        
        self.load_data()
        
        
    def load_data(self):
        db = DatabaseManager()
        
        # Project Details
        p = db.get_project_by_id(self.project_id)
        
        # Financials
        trans = db.get_transactions_by_project(self.project_id)
        
        # Calculate Stats
        total_income = sum(t[1] for t in trans if t[2] == 'Income')
        total_expenses = sum(t[1] for t in trans if t[2] == 'Expense')
        net_profit = total_income - total_expenses
        
        expenses_by_cat = {}
        # (category, amount, type, date, description) -> index 0, 1, 2
        for t in trans:
            cat, amount, t_type = t[0], t[1], t[2]
            if t_type == 'Expense':
                expenses_by_cat[cat] = expenses_by_cat.get(cat, 0) + amount
        
        # Get theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME

        # UI Construction
        # Header
        title = QLabel(f"{p[1]} ({p[7]})")
        title.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {t['TEXT_PRIMARY']};")
        self.layout.addWidget(title)
        
        sub = QLabel(f"{tr('client')}: {p[2]} | {tr('location')}: {p[3]}")
        sub.setStyleSheet(f"color: {t['TEXT_SECONDARY']};")
        self.layout.addWidget(sub)
        self.layout.addSpacing(20)
        
        # Financial Cards
        stats_grid = QHBoxLayout()
        stats_grid.setSpacing(10)
        
        stats_grid.addWidget(self.mini_card(tr("total_income"), total_income, t['SUCCESS']))
        stats_grid.addWidget(self.mini_card(tr("total_expense"), total_expenses, t['DANGER']))
        stats_grid.addWidget(self.mini_card(tr("net_profit"), net_profit, t['PRIMARY']))
        
        self.layout.addLayout(stats_grid)
        self.layout.addSpacing(20)
        
        # Expenses Breakdown
        lbl_breakdown = QLabel(f"{tr('expenses_breakdown')}:")
        lbl_breakdown.setStyleSheet(f"font-weight: bold; margin-top: 10px; color: {t['TEXT_PRIMARY']};")
        self.layout.addWidget(lbl_breakdown)
        
        grid = QGridLayout()
        row = 0
        for cat, amt in expenses_by_cat.items():
            cat_lbl = QLabel(cat)
            cat_lbl.setStyleSheet(f"color: {t['TEXT_PRIMARY']};")
            grid.addWidget(cat_lbl, row, 0)
            
            lbl_amt = QLabel(f"{amt:,.0f} ج.م")
            lbl_amt.setStyleSheet(f"color: {t['DANGER']}; font-weight: bold;")
            grid.addWidget(lbl_amt, row, 1)
            row += 1
            
        if not expenses_by_cat:
            no_exp = QLabel(tr("no_expenses"))
            no_exp.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-style: italic;")
            grid.addWidget(no_exp, 0, 0)
            
        self.layout.addLayout(grid)
        
        # --- AI Risk Analysis Section ---
        if AI_AVAILABLE:
            self.layout.addSpacing(20)
            
            ai_header = QHBoxLayout()
            ai_title = QLabel("🤖 " + (tr("ai_risk_analysis") if tr("ai_risk_analysis") != "ai_risk_analysis" else "تحليل مخاطر المشروع"))
            ai_title.setStyleSheet(f"font-weight: bold; font-size: 14px; color: {t['ACCENT_PURPLE']};")
            
            self.ai_analyze_btn = QPushButton(tr("analyze") if tr("analyze") != "analyze" else "تحليل")
            self.ai_analyze_btn.setObjectName("BtnOutline")
            self.ai_analyze_btn.setStyleSheet(f"background-color: {t['ACCENT_PURPLE']}; color: white; padding: 6px 16px; border-radius: 6px;")
            self.ai_analyze_btn.clicked.connect(self.analyze_risks)
            
            ai_header.addWidget(ai_title)
            ai_header.addStretch()
            ai_header.addWidget(self.ai_analyze_btn)
            self.layout.addLayout(ai_header)
            
            # AI Results Panel
            self.ai_results_frame = QFrame()
            self.ai_results_frame.setObjectName("Card")
            self.ai_results_frame.setStyleSheet(f"border-left: 3px solid {t['ACCENT_PURPLE']}; background-color: {t['BG_CARD']}; border-radius: 8px;")
            self.ai_results_layout = QVBoxLayout(self.ai_results_frame)
            self.ai_results_layout.setContentsMargins(12, 8, 12, 8)
            
            self.ai_status_lbl = QLabel("اضغط 'تحليل' للحصول على تحليل ذكي للمخاطر")
            self.ai_status_lbl.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-style: italic;")
            self.ai_results_layout.addWidget(self.ai_status_lbl)
            
            self.layout.addWidget(self.ai_results_frame)
            
            # Store project data for AI
            self.project_data = {
                'name': p[1],
                'client': p[2],
                'area': p[4],
                'price_per_m': p[5],
                'status': p[7],
                'start_date': p[6],
                'income': total_income,
                'expenses': total_expenses
            }
            self.ai_worker = None
        
        self.layout.addStretch()
        
        close_btn = QPushButton(tr("close"))
        close_btn.clicked.connect(self.close)
        self.layout.addWidget(close_btn)
        
    def mini_card(self, title, amount, color):
        frame = QFrame()
        frame.setObjectName("Card")
        
        # Get Theme
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        frame.setStyleSheet(f"""
            QFrame#Card {{
                background-color: {t['BG_CARD']};
                border-radius: 10px;
                border: 1px solid {t['BORDER']};
                border-left: 3px solid {color};
            }}
            QFrame#Card:hover {{
                border: 1px solid {color};
                border-left: 3px solid {color};
            }}
        """)
        
        l = QVBoxLayout(frame)
        l.setContentsMargins(16,12,16,12)
        l.setSpacing(4)
        
        t_lbl = QLabel(title)
        t_lbl.setStyleSheet(f"color: {t['TEXT_SECONDARY']}; font-size: 13px; font-weight: 500; border: none; background: transparent;")
        
        v = QLabel(f"{amount:,.0f}")
        v.setStyleSheet(f"color: {t['TEXT_PRIMARY']}; font-size: 20px; font-weight: bold; border: none; background: transparent;")
        
        l.addWidget(t_lbl)
        l.addWidget(v)
        return frame
    
    def analyze_risks(self):
        """Run AI risk analysis on this project."""
        if not hasattr(self, 'project_data'):
            return
        
        # Update UI
        self.ai_analyze_btn.setEnabled(False)
        self.ai_analyze_btn.setText("جاري التحليل...")
        self._clear_ai_results()
        self.ai_status_lbl.setText("🔄 جاري التحليل بواسطة الذكاء الاصطناعي...")
        self.ai_status_lbl.show()
        
        try:
            cfg = load_config()
            service = get_ollama_service(cfg)
            
            if not service.is_available():
                self._show_ai_error("خادم Ollama غير متاح")
                return
            
            # Create async worker
            self.ai_worker = OllamaWorker(service)
            self.ai_worker.response_ready.connect(self._on_risk_analysis_received)
            self.ai_worker.error_occurred.connect(self._show_ai_error)
            
            # Build prompt and generate
            prompt = build_project_risk_prompt(self.project_data)
            self.ai_worker.generate_async(
                prompt=prompt,
                system=SYSTEM_PROMPTS["projects"],
                temperature=0.7
            )
            
        except Exception as e:
            self._show_ai_error(f"خطأ: {str(e)[:50]}")
    
    def _on_risk_analysis_received(self, response: str):
        """Handle AI risk analysis response."""
        self.ai_analyze_btn.setEnabled(True)
        self.ai_analyze_btn.setText(tr("analyze") if tr("analyze") != "analyze" else "تحليل")
        self._clear_ai_results()
        self.ai_status_lbl.hide()
        
        # Parse response into sections
        parsed = format_risk_response(response)
        
        # Display risks
        if parsed.get('risks'):
            risks_title = QLabel("⚠️ المخاطر المحتملة:")
            risks_title.setStyleSheet("font-weight: bold; color: #DC2626;")
            self.ai_results_layout.addWidget(risks_title)
            
            for risk in parsed['risks'][:3]:
                lbl = QLabel(f"  • {risk}")
                lbl.setWordWrap(True)
                lbl.setStyleSheet("color: #1E293B; padding-left: 10px;")
                self.ai_results_layout.addWidget(lbl)
        
        # Display recommendations
        if parsed.get('recommendations'):
            rec_title = QLabel("💡 التوصيات:")
            rec_title.setStyleSheet("font-weight: bold; color: #059669; margin-top: 8px;")
            self.ai_results_layout.addWidget(rec_title)
            
            for rec in parsed['recommendations'][:3]:
                lbl = QLabel(f"  • {rec}")
                lbl.setWordWrap(True)
                lbl.setStyleSheet("color: #1E293B; padding-left: 10px;")
                self.ai_results_layout.addWidget(lbl)
        
        # Display next steps
        if parsed.get('next_steps'):
            steps_title = QLabel("➡️ الخطوات التالية:")
            steps_title.setStyleSheet("font-weight: bold; color: #2563EB; margin-top: 8px;")
            self.ai_results_layout.addWidget(steps_title)
            
            for step in parsed['next_steps'][:3]:
                lbl = QLabel(f"  • {step}")
                lbl.setWordWrap(True)
                lbl.setStyleSheet("color: #1E293B; padding-left: 10px;")
                self.ai_results_layout.addWidget(lbl)
        
        # If parsing failed, show raw response
        if not parsed.get('risks') and not parsed.get('recommendations'):
            raw_lbl = QLabel(response[:500])
            raw_lbl.setWordWrap(True)
            self.ai_results_layout.addWidget(raw_lbl)
    
    def _show_ai_error(self, error: str):
        """Show AI error message."""
        self.ai_analyze_btn.setEnabled(True)
        self.ai_analyze_btn.setText(tr("analyze") if tr("analyze") != "analyze" else "تحليل")
        self._clear_ai_results()
        self.ai_status_lbl.setText(f"⚠️ {error}")
        self.ai_status_lbl.setStyleSheet("color: #DC2626; font-style: italic;")
        self.ai_status_lbl.show()
    
    def _clear_ai_results(self):
        """Clear AI results panel."""
        while self.ai_results_layout.count() > 1:
            item = self.ai_results_layout.takeAt(1)
            if item.widget():
                item.widget().deleteLater()

class NewProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("add_project_title"))
        self.resize(400, 300)
        # self.setLayoutDirection(Qt.RightToLeft)
        
        layout = QVBoxLayout()
        form = QFormLayout()
        
        self.name = QLineEdit()
        self.client = QLineEdit()
        self.location = QLineEdit()
        self.area = QLineEdit()
        self.price = QLineEdit()
        self.status = QComboBox()
        self.status.addItems(["Pending", "Active", "Completed", "Paused"])
        
        form.addRow(f"{tr('project_name')}:", self.name)
        form.addRow(f"{tr('client')}:", self.client)
        form.addRow(f"{tr('location')}:", self.location)
        form.addRow(f"{tr('area')}:", self.area)
        form.addRow(f"{tr('price_per_m')}:", self.price)
        form.addRow(f"{tr('status')}:", self.status)
        
        layout.addLayout(form)
        
        btn_save = QPushButton(tr("save_project"))
        btn_save.setObjectName("BtnPrimary")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
        
        self.setLayout(layout)
        
    def save(self):
        if not self.name.text():
            QMessageBox.warning(self, tr("error"), tr("err_project_name"))
            return
            
        try:
            area_val = float(self.area.text() or 0)
            price_val = float(self.price.text() or 0)
        except ValueError:
            QMessageBox.warning(self, tr("error"), tr("err_invalid_numbers"))
            return
            
        conn = None # Safety
        db = DatabaseManager()
        try:
             db.add_project(self.name.text(), self.client.text(), self.location.text(), area_val, price_val, self.status.currentText())
        except Exception as e:
             QMessageBox.critical(self, tr("error"), f"{tr('error')}: {e}")
             return
        
        self.accept()

class ProjectsView(QWidget):
    def __init__(self):
        super().__init__()
        
        layout = QVBoxLayout()
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Header
        header = QHBoxLayout()
        title = QLabel(tr("projects_title"))
        title.setObjectName("PageTitle")
        
        add_btn = QPushButton(tr("new_project"))
        add_btn.setObjectName("BtnPrimary")
        add_btn.clicked.connect(self.add_project)
        
        export_btn = QPushButton(tr("export_projects_report"))
        export_btn.setStyleSheet("background-color: #64748B; color: white;")
        export_btn.clicked.connect(self.export_report)
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(export_btn)
        header.addWidget(add_btn)
        
        layout.addLayout(header)
        layout.addSpacing(20)
        
        # Table
        self.table = QTableView()
        self.table.setStyleSheet("border: 1px solid #E2E8F0; border-radius: 8px;")
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        self.table.doubleClicked.connect(self.open_details)
        
        layout.addWidget(self.table)
        
        layout.addWidget(self.table)
        
        hint = QLabel(tr("hint_double_click"))
        hint.setStyleSheet("color: #94A3B8; font-style: italic;")
        layout.addWidget(hint)
        
        self.setLayout(layout)
        self.load_data()

    def load_data(self):
        db = DatabaseManager()
        self.projects = db.get_all_projects()
        
        self.model = ProjectsTableModel(self.projects)
        self.table.setModel(self.model)
        
    def open_details(self, index):
        row = index.row()
        project_id = self.projects[row][0]
        
        dialog = ProjectDetailsDialog(project_id, self)
        dialog.exec()

    def add_project(self):
        dialog = NewProjectDialog(self)
        if dialog.exec() == QDialog.Accepted:
            self.load_data()

    def export_report(self):
        dlg = DateRangeDialog(self)
        if dlg.exec():
            start_date, end_date = dlg.get_dates()
            path, _ = QFileDialog.getSaveFileName(self, tr("export_projects_report"), "Projects_Report.pdf", "PDF Files (*.pdf)")
            if not path: return
            
            conn = get_connection()
            cursor = conn.cursor()
            
            # Projects active or started in period
            cursor.execute("""
                SELECT p.id, p.name, p.client_name, p.status, p.start_date, SUM(t.amount)
                FROM projects p
                LEFT JOIN transactions t ON p.id = t.project_id AND t.type='Expense' AND t.date BETWEEN ? AND ?
                WHERE (p.start_date BETWEEN ? AND ?) OR p.status = 'Active'
                GROUP BY p.id
            """, (start_date, end_date, start_date, end_date))
            
            rows = cursor.fetchall()
            conn.close()
            
            table_data = []
            active_count = 0
            
            for r in rows:
                # id, name, client, status, start, expense
                expense = r[5] or 0
                table_data.append([r[1], r[2], r[3], r[4], f"{expense:,.0f}"])
                if r[3] == "Active": active_count += 1
                
            sections = [
                {
                    'title': tr("projects_title"), 
                    'type': 'kv_grid',
                    'data': {
                        tr("projects_in_report"): str(len(rows)),
                        tr("active_projects"): str(active_count),
                        tr("period_summary"): f"{start_date} - {end_date}"
                    }
                },
                {
                    'title': tr("projects_title"),
                    'type': 'table',
                    'headers': [tr("project_name"), tr("client"), tr("status"), tr("start_date"), tr("expenses_in_period")],
                    'data': table_data
                }
            ]
            
            gen = PDFReportGenerator(path)
            gen.generate_report(tr("projects_title"), (start_date, end_date), sections)
            QMessageBox.information(self, tr("success"), tr("report_exported_success"))

    def show_context_menu(self, pos):
        index = self.table.indexAt(pos)
        if not index.isValid():
            return
            
        row = index.row()
        project_id = self.projects[row][0]
        current_status = self.projects[row][7]
        
        menu = QMenu(self)
        
        # Change Status Submenu
        status_menu = menu.addMenu(tr("change_status"))
        
        statuses = [
            ("Active", "🟢 " + tr("status_active")), 
            ("Pending", "🟡 " + tr("status_pending")), 
            ("Completed", "🔵 " + tr("status_completed")), 
            ("Paused", "⚪ " + tr("status_paused"))
        ]
        
        for status_key, status_label in statuses:
            action = QAction(status_label, self)
            if status_key == current_status:
                action.setCheckable(True)
                action.setChecked(True)
            action.triggered.connect(lambda checked, s=status_key: self.change_status(project_id, s))
            status_menu.addAction(action)
            
        menu.exec(self.table.viewport().mapToGlobal(pos))
        
    def change_status(self, project_id, new_status):
        try:
            db = DatabaseManager()
            db.update_project_status(project_id, new_status)
            self.load_data() # Refresh table
        except Exception as e:
            QMessageBox.critical(self, tr("error"), str(e))
