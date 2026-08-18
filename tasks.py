import uuid
from extensions import celery, db
from models import Certificate, Enrollment, Course, User


@celery.task(bind=True, max_retries=3, default_retry_delay=60)
def generate_certificate_task(self, user_id, course_id):
    try:
        user = User.query.get(user_id)
        course = Course.query.get(course_id)

        if not user:
            return {"status": "error", "message": f"User {user_id} not found"}
        if not course:
            return {"status": "error", "message": f"Course {course_id} not found"}

        existing = Certificate.query.filter_by(user_id=user_id, course_id=course_id).first()
        if existing:
            return {
                "status": "success",
                "message": "Certificate already exists",
                "certificate_code": existing.certificate_code,
            }

        certificate_code = f"CERT-{uuid.uuid4().hex[:12].upper()}"

        certificate = Certificate(
            user_id=user_id,
            course_id=course_id,
            certificate_code=certificate_code,
        )
        db.session.add(certificate)

        enrollment = Enrollment.query.filter_by(user_id=user_id, course_id=course_id).first()
        if enrollment:
            enrollment.is_completed = True

        db.session.commit()

        return {
            "status": "success",
            "message": "Certificate generated successfully",
            "certificate_code": certificate_code,
        }

    except Exception as exc:
        db.session.rollback()
        raise self.retry(exc=exc)


@celery.task(bind=True, max_retries=3, default_retry_delay=30)
def check_course_completion_task(self, user_id, course_id):
    try:
        from models import Lesson, ProgressLog

        total_lessons = Lesson.query.filter_by(course_id=course_id).count()
        if total_lessons == 0:
            return {"status": "skipped", "message": "Course has no lessons"}

        completed_lessons = ProgressLog.query.join(Lesson).filter(
            ProgressLog.user_id == user_id, Lesson.course_id == course_id
        ).count()

        if completed_lessons >= total_lessons:
            enrollment = Enrollment.query.filter_by(
                user_id=user_id, course_id=course_id
            ).first()
            if enrollment and not enrollment.is_completed:
                enrollment.is_completed = True
                db.session.commit()
                generate_certificate_task.delay(user_id, course_id)
                return {
                    "status": "completed",
                    "message": "Course completed, certificate generation triggered",
                }

        return {
            "status": "in_progress",
            "completed": completed_lessons,
            "total": total_lessons,
        }

    except Exception as exc:
        db.session.rollback()
        raise self.retry(exc=exc)