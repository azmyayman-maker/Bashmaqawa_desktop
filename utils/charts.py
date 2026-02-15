"""
Matplotlib chart utilities for PySide6 integration.
Charts for the Bashmaqawal ERP Dashboard.
Fixed Arabic text rendering.
"""

import matplotlib
matplotlib.use('QtAgg')

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtWidgets import QSizePolicy
from config import load_config

# Try to import Arabic reshaper for proper RTL text
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_SUPPORT = True
except ImportError:
    ARABIC_SUPPORT = False

def fix_arabic(text):
    """Fix Arabic text for Matplotlib display."""
    if ARABIC_SUPPORT:
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    else:
        # Manual reverse for basic fix
        return text[::-1] if any('\u0600' <= c <= '\u06FF' for c in text) else text

# Arabic month names
ARABIC_MONTHS = {
    '01': 'يناير', '02': 'فبراير', '03': 'مارس', '04': 'أبريل',
    '05': 'مايو', '06': 'يونيو', '07': 'يوليو', '08': 'أغسطس',
    '09': 'سبتمبر', '10': 'أكتوبر', '11': 'نوفمبر', '12': 'ديسمبر'
}

def get_chart_colors(is_dark=False):
    """Midnight Sapphire Theme."""
    if is_dark:
        return {
            'bg': '#0F172A',
            'card_bg': '#1E293B',
            'text': '#F8FAFC',
            'text_muted': '#94A3B8',
            'grid': '#334155',
            'border': '#475569',
            'income': '#06D6A0',
            'expense': '#EF476F',
        }
    else:
        return {
            'bg': '#FFFFFF',
            'card_bg': '#F8FAFC',
            'text': '#0F172A',
            'text_muted': '#475569',
            'grid': '#E2E8F0',
            'border': '#CBD5E1',
            'income': '#059669',
            'expense': '#DC2626',
        }


class CashFlowChart(FigureCanvas):
    """Bar Chart with proper Arabic text support."""
    
    def __init__(self, parent=None, width=6, height=3, dpi=100):
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.colors = get_chart_colors(self.is_dark)
        
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor=self.colors['bg'])
        self.axes = self.fig.add_subplot(111)
        
        super().__init__(self.fig)
        self.setParent(parent)
        
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.updateGeometry()
        
    def update_chart(self, data):
        """Update chart with fixed Arabic text."""
        self.axes.clear()
        self.axes.set_facecolor(self.colors['bg'])
        
        if not data:
            self.axes.text(0.5, 0.5, fix_arabic('لا توجد بيانات'), 
                          ha='center', va='center', 
                          fontsize=14, color=self.colors['text_muted'])
            self.draw()
            return
        
        months = []
        incomes = []
        expenses = []
        
        for row in data:
            month_str = row[0]
            if month_str:
                month_num = month_str.split('-')[1] if '-' in month_str else month_str
                month_name = ARABIC_MONTHS.get(month_num, month_str)
                # Take first 3 chars for short name
                months.append(fix_arabic(month_name[:3]))
            else:
                months.append('?')
            incomes.append(row[1] or 0)
            expenses.append(row[2] or 0)
        
        x = np.arange(len(months))
        width = 0.35
        
        # Create bars
        bars1 = self.axes.bar(x - width/2, incomes, width, 
                              label=fix_arabic('الإيرادات'),
                              color=self.colors['income'], 
                              edgecolor='none', alpha=0.9)
        
        bars2 = self.axes.bar(x + width/2, expenses, width, 
                              label=fix_arabic('المصروفات'),
                              color=self.colors['expense'], 
                              edgecolor='none', alpha=0.9)
        
        # Styling
        self.axes.set_xticks(x)
        self.axes.set_xticklabels(months, fontsize=10, color=self.colors['text'])
        self.axes.tick_params(axis='y', colors=self.colors['text_muted'], labelsize=9)
        
        # Y-axis formatter
        self.axes.yaxis.set_major_formatter(
            matplotlib.ticker.FuncFormatter(lambda val, p: f'{val/1000:.0f}k' if val >= 1000 else f'{val:.0f}')
        )
        
        # Grid
        self.axes.yaxis.grid(True, color=self.colors['grid'], linestyle='--', alpha=0.5)
        self.axes.xaxis.grid(False)
        self.axes.set_axisbelow(True)
        
        # Remove spines
        for spine in self.axes.spines.values():
            spine.set_visible(False)
        
        # Legend with fixed Arabic
        legend = self.axes.legend(
            loc='upper right',
            frameon=True,
            facecolor=self.colors['card_bg'],
            edgecolor=self.colors['border'],
            labelcolor=self.colors['text'],
            fontsize=10
        )
        legend.get_frame().set_alpha(0.95)
        
        # Padding
        max_val = max(max(incomes) if incomes else 0, max(expenses) if expenses else 0)
        self.axes.set_ylim(0, max_val * 1.15 if max_val > 0 else 100)
        
        self.fig.tight_layout(pad=1.0)
        self.draw()


class MiniBarChart(FigureCanvas):
    """Compact sparkline chart."""
    
    def __init__(self, parent=None, width=3, height=1.5, dpi=100):
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.colors = get_chart_colors(self.is_dark)
        
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor='none')
        self.axes = self.fig.add_subplot(111)
        
        super().__init__(self.fig)
        self.setParent(parent)
        
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMaximumHeight(int(height * dpi))
        
    def update_chart(self, values, color=None):
        self.axes.clear()
        self.axes.set_facecolor('none')
        
        if not values:
            return
        
        bar_color = color or self.colors['income']
        x = range(len(values))
        
        self.axes.bar(x, values, color=bar_color, edgecolor='none', alpha=0.85)
        self.axes.set_xticks([])
        self.axes.set_yticks([])
        for spine in self.axes.spines.values():
            spine.set_visible(False)
        
        self.fig.tight_layout(pad=0)
        self.draw()


class ProjectProgressChart(FigureCanvas):
    """Horizontal Bar Chart for Project Financial Progress."""
    
    def __init__(self, parent=None, width=5, height=3, dpi=100):
        cfg = load_config()
        self.is_dark = cfg.get("theme") == "dark"
        self.colors = get_chart_colors(self.is_dark)
        
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor=self.colors['bg'])
        self.axes = self.fig.add_subplot(111)
        
        super().__init__(self.fig)
        self.setParent(parent)
        
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.updateGeometry()
        
    def update_chart(self, projects):
        """
        Update chart.
        projects: list of dicts {'name': str, 'progress': float}
        """
        self.axes.clear()
        self.axes.set_facecolor(self.colors['bg'])
        
        if not projects:
            self.axes.text(0.5, 0.5, fix_arabic('لا توجد مشاريع نشطة'), 
                          ha='center', va='center', 
                          fontsize=12, color=self.colors['text_muted'])
            self.draw()
            return
        
        names = [fix_arabic(p['name']) for p in projects]
        progressor = [p['progress'] for p in projects]
        
        y_pos = np.arange(len(names))
        
        # Horizontal bars
        bars = self.axes.barh(y_pos, progressor, align='center', 
                             color=self.colors['income'], alpha=0.8, height=0.6)
        
        self.axes.set_yticks(y_pos)
        self.axes.set_yticklabels(names, fontsize=10, color=self.colors['text'])
        self.axes.invert_yaxis()  # labels read top-to-bottom
        
        # X-axis
        self.axes.set_xlim(0, 100)
        self.axes.set_xlabel(fix_arabic('نسبة التحصيل (%)'), fontsize=9, color=self.colors['text_muted'])
        
        # Add value labels
        for i, v in enumerate(progressor):
            self.axes.text(v + 1, i, f"{v:.1f}%", color=self.colors['text'], va='center', fontsize=9)
        
        # Style
        self.axes.xaxis.grid(True, color=self.colors['grid'], linestyle='--', alpha=0.5)
        self.axes.yaxis.grid(False)
        
        for spine in self.axes.spines.values():
            spine.set_visible(False)
            
        self.fig.tight_layout(pad=1.0)
        self.draw()
