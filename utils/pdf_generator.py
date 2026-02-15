from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import arabic_reshaper
from bidi.algorithm import get_display
import os
from config import load_config
from utils.translation import tr

class PDFReportGenerator:
    def __init__(self, filename):
        self.filename = filename
        self.styles = getSampleStyleSheet()
        self.config = load_config()
        self.lang = self.config.get("language", "ar")
        
        # Register Font for Arabic support
        # Trying common Windows fonts usually works if path is correct, or skip if not found
        # Ideally we'd have a local font. For now, we assume 'Arial' or similar is accessible or mapped.
        # If this fails in user env, they might see squares, but we'll try to use a standard one.
        try:
            pdfmetrics.registerFont(TTFont('ArabicFont', 'arial.ttf')) 
            self.font_name = 'ArabicFont'
        except:
            # Fallback
            self.font_name = 'Helvetica'
            
        if self.lang == 'en':
            self.font_name = 'Helvetica'

    def _process_text(self, text):
        if self.lang == 'en':
            return text
        
        # Arabic Processing
        try:
            reshaped_text = arabic_reshaper.reshape(str(text))
            bidi_text = get_display(reshaped_text)
            return bidi_text
        except:
            return str(text)

    def generate_report(self, title, date_range, sections):
        doc = SimpleDocTemplate(self.filename, pagesize=A4)
        elements = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontName=self.font_name,
            fontSize=18,
            alignment=1, # Center
            spaceAfter=20
        )
        elements.append(Paragraph(self._process_text(title), title_style))
        
        # Date
        date_text = f"{self._process_text(tr('period_summary'))}: {date_range[0]} - {date_range[1]}"
        elements.append(Paragraph(date_text, ParagraphStyle('Normal', fontName=self.font_name, alignment=1)))
        elements.append(Spacer(1, 20))
        
        for section in sections:
            # Section Title
            sec_title = section.get('title')
            if sec_title:
                h2 = ParagraphStyle('H2', parent=self.styles['Heading2'], fontName=self.font_name, alignment=2 if self.lang=='ar' else 0)
                elements.append(Paragraph(self._process_text(sec_title), h2))
                elements.append(Spacer(1, 10))
            
            # Content
            if section['type'] == 'kv_grid':
                # Key Value Grid
                data = section['data']
                table_data = []
                # For Arabic, keys on right. For English, keys on left.
                # Just listing them simply
                for k, v in data.items():
                    k_txt = self._process_text(k)
                    v_txt = self._process_text(str(v))
                    if self.lang == 'ar':
                        table_data.append([v_txt, k_txt])
                    else:
                        table_data.append([k_txt, v_txt])
                        
                t = Table(table_data, colWidths=[300, 150])
                t.setStyle(TableStyle([
                    ('FONTNAME', (0,0), (-1,-1), self.font_name),
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                    ('GRID', (0,0), (-1,-1), 1, colors.grey),
                    ('BACKGROUND', (0,0), (-1,0), colors.whitesmoke),
                ]))
                elements.append(t)
                
            elif section['type'] == 'table':
                headers = [self._process_text(h) for h in section['headers']]
                # Data
                # Note: Table data usually comes as list of lists.
                # We need to process text in all cells
                data = section['data']
                processed_data = []
                processed_data.append(headers)
                
                for row in data:
                    processed_row = [self._process_text(str(cell)) for cell in row]
                    # If Arabic, reverse row? No, usually columns have fixed order.
                    # Use table direction or just rely on column order.
                    # But if the UI is RTL, the columns might be visually ordered RTL.
                    # In PDF, we usually print LTR order of columns defined in code (Date, Desc, Amount...).
                    # So we process text content but keep index.
                    processed_data.append(processed_row)
                    
                t = Table(processed_data)
                t.setStyle(TableStyle([
                    ('FONTNAME', (0,0), (-1,-1), self.font_name),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
                    ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ]))
                elements.append(t)
            
            elements.append(Spacer(1, 20))
            
        doc.build(elements)
