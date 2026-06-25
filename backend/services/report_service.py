import os
import pandas as pd
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from backend.database import get_db

EXPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "exports")
os.makedirs(EXPORTS_DIR, exist_ok=True)

class ReportService:
    def __init__(self):
        pass

    @property
    def db(self):
        return get_db()
        
    def generate_report(self, report_format="csv"):
        query = """
            SELECT a.date, a.time, s.name 
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            ORDER BY a.date DESC, a.time DESC
        """
        data = self.db.fetch_all(query)
        df = pd.DataFrame(data)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if df.empty:
            df = pd.DataFrame(columns=["date", "time", "name"])

        if report_format == "csv":
            filename = f"attendance_report_{timestamp}.csv"
            filepath = os.path.join(EXPORTS_DIR, filename)
            df.to_csv(filepath, index=False)
            
        elif report_format == "excel":
            filename = f"attendance_report_{timestamp}.xlsx"
            filepath = os.path.join(EXPORTS_DIR, filename)
            df.to_excel(filepath, index=False)
            
        elif report_format == "pdf":
            filename = f"attendance_report_{timestamp}.pdf"
            filepath = os.path.join(EXPORTS_DIR, filename)
            self._generate_pdf(df, filepath)
        else:
            raise ValueError("Unsupported format")

        # Log report in database
        self.db.execute_query(
            "INSERT INTO reports (report_type, generated_date, file_path) VALUES (?, ?, ?)",
            (report_format.upper(), datetime.now().strftime("%Y-%m-%d"), filename)
        )
        
        return filename

    def _generate_pdf(self, df, filepath):
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        elements = []
        
        styles = getSampleStyleSheet()
        elements.append(Paragraph("Attendance Report", styles['Title']))
        
        # Table Header
        data = [["Date", "Time", "Student Name"]]
        
        # Table Data
        for _, row in df.iterrows():
            data.append([str(row['date']), str(row['time']), str(row['name'])])
            
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        doc.build(elements)

report_service = ReportService()

def get_report_service():
    return report_service
