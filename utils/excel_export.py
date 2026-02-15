"""
Excel Export Utility for Bashmaqawal ERP.
Provides advanced Excel export with formatting for all modules.
"""
import os
from datetime import datetime

# Try to import openpyxl, provide fallback
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Fill, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False


class ExcelExporter:
    """Export data to Excel with professional formatting."""
    
    def __init__(self, filename):
        """Initialize exporter with output filename."""
        if not EXCEL_AVAILABLE:
            raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")
        
        self.filename = filename
        self.wb = Workbook()
        self.ws = self.wb.active
        
        # Styles
        self.header_font = Font(bold=True, color="FFFFFF", size=12)
        self.header_fill = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
        self.alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
        self.border = Border(
            left=Side(style='thin', color="E2E8F0"),
            right=Side(style='thin', color="E2E8F0"),
            top=Side(style='thin', color="E2E8F0"),
            bottom=Side(style='thin', color="E2E8F0")
        )
        self.center_align = Alignment(horizontal='center', vertical='center')
        self.right_align = Alignment(horizontal='right', vertical='center')
    
    def set_title(self, title, subtitle=None):
        """Set worksheet title."""
        self.ws.title = title[:31]  # Excel sheet name limit
        
        # Add title row
        self.ws.merge_cells('A1:G1')
        self.ws['A1'] = title
        self.ws['A1'].font = Font(bold=True, size=18, color="1E293B")
        self.ws['A1'].alignment = Alignment(horizontal='center')
        self.ws.row_dimensions[1].height = 30
        
        if subtitle:
            self.ws.merge_cells('A2:G2')
            self.ws['A2'] = subtitle
            self.ws['A2'].font = Font(size=12, color="64748B")
            self.ws['A2'].alignment = Alignment(horizontal='center')
        
        return 3 if subtitle else 2  # Return next row number
    
    def add_headers(self, headers, start_row):
        """Add header row with styling."""
        for col, header in enumerate(headers, 1):
            cell = self.ws.cell(row=start_row, column=col, value=header)
            cell.font = self.header_font
            cell.fill = self.header_fill
            cell.alignment = self.center_align
            cell.border = self.border
        
        self.ws.row_dimensions[start_row].height = 25
        return start_row + 1
    
    def add_data_rows(self, data, start_row, number_columns=None):
        """
        Add data rows with alternating colors.
        
        Args:
            data: List of tuples/lists containing row data
            start_row: Starting row number
            number_columns: List of column indices (0-based) that should be formatted as numbers
        """
        number_columns = number_columns or []
        
        for row_idx, row_data in enumerate(data):
            for col_idx, value in enumerate(row_data):
                cell = self.ws.cell(row=start_row + row_idx, column=col_idx + 1, value=value)
                cell.border = self.border
                
                # Alternating row colors
                if row_idx % 2 == 1:
                    cell.fill = self.alt_fill
                
                # Number formatting
                if col_idx in number_columns:
                    cell.alignment = self.right_align
                    if isinstance(value, (int, float)):
                        cell.number_format = '#,##0.00'
                else:
                    cell.alignment = self.center_align
        
        return start_row + len(data)
    
    def add_summary_row(self, label, value, start_row, col_start=1, col_end=None):
        """Add a summary row (e.g., totals)."""
        if col_end:
            self.ws.merge_cells(start_row=start_row, start_column=col_start, 
                               end_row=start_row, end_column=col_end - 1)
        
        cell = self.ws.cell(row=start_row, column=col_start, value=label)
        cell.font = Font(bold=True)
        cell.alignment = self.right_align
        
        value_cell = self.ws.cell(row=start_row, column=col_end or col_start + 1, value=value)
        value_cell.font = Font(bold=True, color="10B981")
        value_cell.alignment = self.right_align
        if isinstance(value, (int, float)):
            value_cell.number_format = '#,##0.00'
        
        return start_row + 1
    
    def auto_column_width(self):
        """Auto-adjust column widths based on content."""
        for column in self.ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            
            for cell in column:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except Exception:
                    pass
            
            adjusted_width = min(max_length + 2, 50)  # Max width 50
            self.ws.column_dimensions[column_letter].width = adjusted_width
    
    def save(self):
        """Save the workbook."""
        self.auto_column_width()
        self.wb.save(self.filename)
        return self.filename


def export_projects_to_excel(projects, filename):
    """Export projects list to Excel."""
    exporter = ExcelExporter(filename)
    
    row = exporter.set_title("تقرير المشاريع", f"تاريخ التصدير: {datetime.now().strftime('%Y-%m-%d')}")
    
    headers = ["م", "اسم المشروع", "العميل", "الموقع", "المساحة (م²)", "السعر/م", "الحالة"]
    row = exporter.add_headers(headers, row)
    
    data = []
    for i, p in enumerate(projects, 1):
        data.append([i, p[1], p[2], p[3], p[4], p[5], p[7]])
    
    exporter.add_data_rows(data, row, number_columns=[4, 5])
    exporter.save()
    return filename


def export_transactions_to_excel(transactions, filename, title="تقرير المعاملات المالية"):
    """Export transactions to Excel."""
    exporter = ExcelExporter(filename)
    
    row = exporter.set_title(title, f"تاريخ التصدير: {datetime.now().strftime('%Y-%m-%d')}")
    
    headers = ["التاريخ", "الحساب", "البيان", "التصنيف", "المبلغ", "النوع"]
    row = exporter.add_headers(headers, row)
    
    data = []
    total_income = 0
    total_expense = 0
    
    for t in transactions:
        # (id, desc, amt, type, date, cat, acc_name)
        data.append([t[4], t[6], t[1], t[5], t[2], "دخل" if t[3] == "Income" else "صرف"])
        if t[3] == "Income":
            total_income += t[2]
        else:
            total_expense += t[2]
    
    row = exporter.add_data_rows(data, row, number_columns=[4])
    
    row += 1  # Empty row
    row = exporter.add_summary_row("إجمالي الدخل:", total_income, row, 4, 5)
    row = exporter.add_summary_row("إجمالي المصروفات:", total_expense, row, 4, 5)
    row = exporter.add_summary_row("الصافي:", total_income - total_expense, row, 4, 5)
    
    exporter.save()
    return filename


def export_workers_to_excel(workers, filename):
    """Export workers list to Excel."""
    exporter = ExcelExporter(filename)
    
    row = exporter.set_title("تقرير العمالة", f"تاريخ التصدير: {datetime.now().strftime('%Y-%m-%d')}")
    
    headers = ["م", "الاسم", "التخصص", "اليومية", "الهاتف", "مستوى المهارة", "الحالة"]
    row = exporter.add_headers(headers, row)
    
    data = []
    for i, w in enumerate(workers, 1):
        # (id, name, role, rate, phone, national_id, skill, status, cat_id)
        data.append([i, w[1], w[2], w[3], w[4] or "-", w[6], w[7]])
    
    exporter.add_data_rows(data, row, number_columns=[3])
    exporter.save()
    return filename


def export_inventory_to_excel(items, filename):
    """Export inventory items to Excel."""
    exporter = ExcelExporter(filename)
    
    row = exporter.set_title("تقرير المخزون", f"تاريخ التصدير: {datetime.now().strftime('%Y-%m-%d')}")
    
    headers = ["م", "اسم المادة", "الوحدة", "الكمية", "سعر الوحدة", "القيمة الإجمالية", "الحالة"]
    row = exporter.add_headers(headers, row)
    
    data = []
    total_value = 0
    
    for i, item in enumerate(items, 1):
        # (id, name, unit, quantity, unit_price, category, min_stock, supplier)
        value = item[3] * item[4]
        total_value += value
        
        status = "متوفر"
        if item[3] <= 0:
            status = "نفذ"
        elif item[3] <= item[6]:
            status = "منخفض"
        
        data.append([i, item[1], item[2], item[3], item[4], value, status])
    
    row = exporter.add_data_rows(data, row, number_columns=[3, 4, 5])
    
    row += 1
    exporter.add_summary_row("إجمالي قيمة المخزون:", total_value, row, 5, 6)
    
    exporter.save()
    return filename


def export_contracts_to_excel(contracts, filename):
    """Export contracts to Excel."""
    exporter = ExcelExporter(filename)
    
    row = exporter.set_title("تقرير العقود", f"تاريخ التصدير: {datetime.now().strftime('%Y-%m-%d')}")
    
    headers = ["رقم العقد", "العميل", "المشروع", "القيمة", "المدفوع", "المتبقي", "الحالة"]
    row = exporter.add_headers(headers, row)
    
    data = []
    total_value = 0
    total_paid = 0
    
    for c in contracts:
        # (id, contract_no, client, project, total, paid, status, start, end)
        remaining = c[4] - c[5]
        data.append([c[1], c[2], c[3], c[4], c[5], remaining, c[6]])
        total_value += c[4]
        total_paid += c[5]
    
    row = exporter.add_data_rows(data, row, number_columns=[3, 4, 5])
    
    row += 1
    row = exporter.add_summary_row("إجمالي قيمة العقود:", total_value, row, 3, 4)
    row = exporter.add_summary_row("إجمالي المحصل:", total_paid, row, 3, 4)
    exporter.add_summary_row("إجمالي المتبقي:", total_value - total_paid, row, 3, 4)
    
    exporter.save()
    return filename


def export_invoices_to_excel(invoices, filename):
    """Export invoices to Excel."""
    exporter = ExcelExporter(filename)
    
    row = exporter.set_title("تقرير الفواتير", f"تاريخ التصدير: {datetime.now().strftime('%Y-%m-%d')}")
    
    headers = ["رقم الفاتورة", "العميل", "التاريخ", "المبلغ", "الضريبة", "الإجمالي", "الحالة"]
    row = exporter.add_headers(headers, row)
    
    data = []
    total = 0
    
    for inv in invoices:
        # (id, invoice_no, client, date, subtotal, tax, total, status, due_date)
        data.append([inv[1], inv[2], inv[3], inv[4], inv[5], inv[6], inv[7]])
        total += inv[6]
    
    row = exporter.add_data_rows(data, row, number_columns=[3, 4, 5])
    
    row += 1
    exporter.add_summary_row("إجمالي الفواتير:", total, row, 5, 6)
    
    exporter.save()
    return filename


def export_audit_log_to_excel(logs, filename):
    """Export audit log to Excel."""
    exporter = ExcelExporter(filename)
    
    row = exporter.set_title("سجل المراجعة", f"تاريخ التصدير: {datetime.now().strftime('%Y-%m-%d')}")
    
    headers = ["التاريخ/الوقت", "المستخدم", "الإجراء", "النوع", "الوصف"]
    row = exporter.add_headers(headers, row)
    
    data = []
    for log in logs:
        # (id, timestamp, user_id, username, action, entity_type, entity_id, old, new, desc, ip)
        data.append([log[1], log[3], log[4], log[5] or "-", log[9] or "-"])
    
    exporter.add_data_rows(data, row)
    exporter.save()
    return filename
