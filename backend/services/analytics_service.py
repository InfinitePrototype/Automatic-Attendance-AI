from backend.database import get_db
from datetime import datetime, timedelta

class AnalyticsService:
    def __init__(self):
        pass
        
    @property
    def db(self):
        return get_db()

    def get_dashboard_stats(self):
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Total Students
        total_students_res = self.db.fetch_one("SELECT COUNT(id) as count FROM students")
        total_students = total_students_res["count"] if total_students_res else 0

        # Present Today
        present_today_res = self.db.fetch_one(
            "SELECT COUNT(DISTINCT student_id) as count FROM attendance WHERE date = ?",
            (today,)
        )
        present_today = present_today_res["count"] if present_today_res else 0

        # Absent Today
        absent_today = max(0, total_students - present_today)

        # Unknown Visitors Today
        unknown_res = self.db.fetch_one(
            "SELECT COUNT(id) as count FROM unknown_visitors WHERE date(timestamp) = ?",
            (today,)
        )
        unknown_today = unknown_res["count"] if unknown_res else 0

        return {
            "total_students": total_students,
            "present_today": present_today,
            "absent_today": absent_today,
            "unknown_visitors": unknown_today,
            "attendance_percentage": round((present_today / total_students * 100) if total_students > 0 else 0, 1)
        }

    def get_weekly_attendance_data(self):
        data = []
        labels = []
        
        for i in range(6, -1, -1):
            date_obj = datetime.now() - timedelta(days=i)
            date_str = date_obj.strftime("%Y-%m-%d")
            
            res = self.db.fetch_one(
                "SELECT COUNT(DISTINCT student_id) as count FROM attendance WHERE date = ?",
                (date_str,)
            )
            count = res["count"] if res else 0
            
            labels.append(date_obj.strftime("%b %d"))
            data.append(count)
            
        return {
            "labels": labels,
            "data": data
        }

    def get_attendance_by_student(self):
        """Returns attendance percentage per student for a bar chart."""
        query = """
            SELECT s.name, COUNT(a.id) as attendance_count
            FROM students s
            LEFT JOIN attendance a ON s.id = a.student_id
            GROUP BY s.id
            ORDER BY attendance_count DESC
            LIMIT 10
        """
        results = self.db.fetch_all(query)
        labels = [r["name"] for r in results]
        data = [r["attendance_count"] for r in results]
        return {
            "labels": labels,
            "data": data
        }

analytics_service = AnalyticsService()

def get_analytics_service():
    return analytics_service
