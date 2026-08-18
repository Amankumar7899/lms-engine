from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import Course, Lesson, Enrollment, Quiz, QuizQuestion, QuizSubmission, ProgressLog, Certificate
from schemas import (
    enrollment_schema,
    enrollments_schema,
    progress_log_schema,
    progress_logs_schema,
    quiz_submission_schema,
    quiz_submissions_schema,
    certificate_schema,
    certificates_schema,
    lesson_schema,
    lessons_schema,
    course_schema,
)
from decorators import student_required
from tasks import check_course_completion_task

student_bp = Blueprint("student", __name__, url_prefix="/api/student")


@student_bp.route("/courses", methods=["GET"])
@student_required
def list_available_courses():
    courses = Course.query.all()
    return jsonify([{"id": c.id, "title": c.title, "description": c.description, "instructor_id": c.instructor_id} for c in courses]), 200


@student_bp.route("/enroll/<int:course_id>", methods=["POST"])
@student_required
def enroll_in_course(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.get(course_id)
    if not course:
        return jsonify({"error": "Course not found"}), 404

    existing = Enrollment.query.filter_by(user_id=current_user_id, course_id=course_id).first()
    if existing:
        return jsonify({"error": "Already enrolled in this course"}), 409

    enrollment = Enrollment(user_id=current_user_id, course_id=course_id)
    db.session.add(enrollment)
    db.session.commit()
    return jsonify(enrollment_schema.dump(enrollment)), 201


@student_bp.route("/enrollments", methods=["GET"])
@student_required
def list_my_enrollments():
    current_user_id = get_jwt_identity()
    enrollments = Enrollment.query.filter_by(user_id=current_user_id).all()
    return jsonify(enrollments_schema.dump(enrollments)), 200


@student_bp.route("/courses/<int:course_id>/lessons", methods=["GET"])
@student_required
def list_course_lessons(course_id):
    current_user_id = get_jwt_identity()
    enrollment = Enrollment.query.filter_by(user_id=current_user_id, course_id=course_id).first()
    if not enrollment:
        return jsonify({"error": "Not enrolled in this course"}), 403

    lessons = Lesson.query.filter_by(course_id=course_id).order_by(Lesson.sequence_order).all()
    return jsonify(lessons_schema.dump(lessons)), 200


@student_bp.route("/lessons/<int:lesson_id>/complete", methods=["POST"])
@student_required
def mark_lesson_complete(lesson_id):
    current_user_id = get_jwt_identity()
    lesson = Lesson.query.get(lesson_id)
    if not lesson:
        return jsonify({"error": "Lesson not found"}), 404

    enrollment = Enrollment.query.filter_by(user_id=current_user_id, course_id=lesson.course_id).first()
    if not enrollment:
        return jsonify({"error": "Not enrolled in this course"}), 403

    existing = ProgressLog.query.filter_by(user_id=current_user_id, lesson_id=lesson_id).first()
    if existing:
        return jsonify({"error": "Lesson already completed"}), 409

    progress = ProgressLog(user_id=current_user_id, lesson_id=lesson_id)
    db.session.add(progress)
    db.session.commit()

    check_course_completion_task.delay(current_user_id, lesson.course_id)

    return jsonify(progress_log_schema.dump(progress)), 201


@student_bp.route("/progress", methods=["GET"])
@student_required
def get_progress():
    current_user_id = get_jwt_identity()
    progress_logs = ProgressLog.query.filter_by(user_id=current_user_id).all()
    return jsonify(progress_logs_schema.dump(progress_logs)), 200


@student_bp.route("/courses/<int:course_id>/quizzes", methods=["GET"])
@student_required
def list_course_quizzes(course_id):
    current_user_id = get_jwt_identity()
    enrollment = Enrollment.query.filter_by(user_id=current_user_id, course_id=course_id).first()
    if not enrollment:
        return jsonify({"error": "Not enrolled in this course"}), 403

    quizzes = Quiz.query.filter_by(course_id=course_id).all()
    result = []
    for quiz in quizzes:
        quiz_data = {"id": quiz.id, "title": quiz.title, "passing_score": quiz.passing_score}
        questions = QuizQuestion.query.filter_by(quiz_id=quiz.id).all()
        quiz_data["questions"] = [
            {
                "id": q.id,
                "question_text": q.question_text,
                "option_a": q.option_a,
                "option_b": q.option_b,
                "option_c": q.option_c,
                "option_d": q.option_d,
            }
            for q in questions
        ]
        result.append(quiz_data)
    return jsonify(result), 200


@student_bp.route("/quizzes/<int:quiz_id>/submit", methods=["POST"])
@student_required
def submit_quiz(quiz_id):
    current_user_id = get_jwt_identity()
    quiz = Quiz.query.get(quiz_id)
    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404

    enrollment = Enrollment.query.filter_by(user_id=current_user_id, course_id=quiz.course_id).first()
    if not enrollment:
        return jsonify({"error": "Not enrolled in this course"}), 403

    existing = QuizSubmission.query.filter_by(user_id=current_user_id, quiz_id=quiz_id).first()
    if existing:
        return jsonify({"error": "Quiz already submitted"}), 409

    data = request.get_json()
    if not data or "answers" not in data:
        return jsonify({"error": "Answers required"}), 400

    answers = data["answers"]
    questions = QuizQuestion.query.filter_by(quiz_id=quiz_id).all()
    if not questions:
        return jsonify({"error": "Quiz has no questions"}), 400

    correct_count = 0
    for question in questions:
        student_answer = answers.get(str(question.id))
        if student_answer and student_answer.upper() == question.correct_option:
            correct_count += 1

    score = int((correct_count / len(questions)) * 100)
    passed = score >= quiz.passing_score

    submission = QuizSubmission(
        user_id=current_user_id,
        quiz_id=quiz_id,
        score=score,
        passed=passed,
    )
    db.session.add(submission)
    db.session.commit()

    return jsonify(
        {
            "submission": quiz_submission_schema.dump(submission),
            "correct_answers": correct_count,
            "total_questions": len(questions),
        }
    ), 201


@student_bp.route("/quiz-submissions", methods=["GET"])
@student_required
def list_my_submissions():
    current_user_id = get_jwt_identity()
    submissions = QuizSubmission.query.filter_by(user_id=current_user_id).all()
    return jsonify(quiz_submissions_schema.dump(submissions)), 200


@student_bp.route("/certificates", methods=["GET"])
@student_required
def list_my_certificates():
    current_user_id = get_jwt_identity()
    certificates = Certificate.query.filter_by(user_id=current_user_id).all()
    return jsonify(certificates_schema.dump(certificates)), 200


@student_bp.route("/certificates/<int:course_id>", methods=["GET"])
@student_required
def get_certificate(course_id):
    current_user_id = get_jwt_identity()
    certificate = Certificate.query.filter_by(user_id=current_user_id, course_id=course_id).first()
    if not certificate:
        return jsonify({"error": "Certificate not found"}), 404
    return jsonify(certificate_schema.dump(certificate)), 200