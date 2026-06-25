# backend/attendance.py

from backend.database import Database


class AttendanceManager:

    def __init__(self,db):

        self.db = db

        # Prevent repeated marking while person
        # remains in front of camera
        self.session_marked = set()

    def mark_if_valid(
        self,
        student_id,
        student_name,
        liveness_verified
    ):

        if not liveness_verified:
            return {
                "success": False,
                "message": "Liveness not verified"
            }

        if student_id in self.session_marked:
            return {
                "success": False,
                "message": "Already marked in this session"
            }

        success = self.db.mark_attendance(student_id)

        if success:

            self.session_marked.add(student_id)

            return {
                "success": True,
                "message":
                    f"{student_name} attendance marked"
            }

        return {
            "success": False,
            "message":
                f"{student_name} already marked today"
        }

    def reset_session(self):

        self.session_marked.clear()

    def today_records(self):

        return self.db.get_today_attendance()

    def statistics(self):

        total = self.db.total_students()

        present = self.db.present_today()

        absent = self.db.absent_today()

        percentage = 0

        if total > 0:
            percentage = round(
                (present / total) * 100,
                2
            )

        return {
            "total_students": total,
            "present": present,
            "absent": absent,
            "attendance_percentage":
                percentage
        }