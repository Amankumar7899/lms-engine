from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import Course, Lesson, Quiz, QuizQuestion
from schemas import (
    course_schema,
    courses_schema,
    lesson_schema,
    lessons_schema,
    quiz_schema,
    quizzes_schema,
    quiz_question_schema,
    quiz_questions_schema,
)
from decorators import instructor_required

instructor_bp = Blueprint("instructor", __name__, url_prefix="/api/instructor")


@instructor_bp.route("/courses", methods=["POST"])
@instructor_required
def create_course():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    errors = course_schema.validate(data)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    course = Course(
        title=data["title"],
        description=data.get("description", ""),
        instructor_id=current_user_id,
    )
    db.session.add(course)
    db.session.commit()
    return jsonify(course_schema.dump(course)), 201


@instructor_bp.route("/courses", methods=["GET"])
@instructor_required
def list_my_courses():
    current_user_id = get_jwt_identity()
    courses = Course.query.filter_by(instructor_id=current_user_id).all()
    return jsonify(courses_schema.dump(courses)), 200


@instructor_bp.route("/courses/<int:course_id>", methods=["GET"])
@instructor_required
def get_course(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.filter_by(id=course_id, instructor_id=current_user_id).first()
    if not course:
        return jsonify({"error": "Course not found"}), 404
    return jsonify(course_schema.dump(course)), 200


@instructor_bp.route("/courses/<int:course_id>", methods=["PUT"])
@instructor_required
def update_course(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.filter_by(id=course_id, instructor_id=current_user_id).first()
    if not course:
        return jsonify({"error": "Course not found"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    errors = course_schema.validate(data, partial=True)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    course.title = data.get("title", course.title)
    course.description = data.get("description", course.description)
    db.session.commit()
    return jsonify(course_schema.dump(course)), 200


@instructor_bp.route("/courses/<int:course_id>", methods=["DELETE"])
@instructor_required
def delete_course(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.filter_by(id=course_id, instructor_id=current_user_id).first()
    if not course:
        return jsonify({"error": "Course not found"}), 404
    db.session.delete(course)
    db.session.commit()
    return jsonify({"message": "Course deleted"}), 200


@instructor_bp.route("/courses/<int:course_id>/lessons", methods=["POST"])
@instructor_required
def create_lesson(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.filter_by(id=course_id, instructor_id=current_user_id).first()
    if not course:
        return jsonify({"error": "Course not found"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    data["course_id"] = course_id

    errors = lesson_schema.validate(data)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    lesson = Lesson(
        course_id=course_id,
        title=data["title"],
        content=data.get("content", ""),
        sequence_order=data["sequence_order"],
    )
    db.session.add(lesson)
    db.session.commit()
    return jsonify(lesson_schema.dump(lesson)), 201


@instructor_bp.route("/courses/<int:course_id>/lessons", methods=["GET"])
@instructor_required
def list_lessons(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.filter_by(id=course_id, instructor_id=current_user_id).first()
    if not course:
        return jsonify({"error": "Course not found"}), 404
    lessons = Lesson.query.filter_by(course_id=course_id).order_by(Lesson.sequence_order).all()
    return jsonify(lessons_schema.dump(lessons)), 200


@instructor_bp.route("/lessons/<int:lesson_id>", methods=["PUT"])
@instructor_required
def update_lesson(lesson_id):
    current_user_id = get_jwt_identity()
    lesson = Lesson.query.join(Course).filter(
        Lesson.id == lesson_id, Course.instructor_id == current_user_id
    ).first()
    if not lesson:
        return jsonify({"error": "Lesson not found"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    errors = lesson_schema.validate(data, partial=True)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    lesson.title = data.get("title", lesson.title)
    lesson.content = data.get("content", lesson.content)
    lesson.sequence_order = data.get("sequence_order", lesson.sequence_order)
    db.session.commit()
    return jsonify(lesson_schema.dump(lesson)), 200


@instructor_bp.route("/lessons/<int:lesson_id>", methods=["DELETE"])
@instructor_required
def delete_lesson(lesson_id):
    current_user_id = get_jwt_identity()
    lesson = Lesson.query.join(Course).filter(
        Lesson.id == lesson_id, Course.instructor_id == current_user_id
    ).first()
    if not lesson:
        return jsonify({"error": "Lesson not found"}), 404
    db.session.delete(lesson)
    db.session.commit()
    return jsonify({"message": "Lesson deleted"}), 200


@instructor_bp.route("/courses/<int:course_id>/quizzes", methods=["POST"])
@instructor_required
def create_quiz(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.filter_by(id=course_id, instructor_id=current_user_id).first()
    if not course:
        return jsonify({"error": "Course not found"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    data["course_id"] = course_id

    errors = quiz_schema.validate(data)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    quiz = Quiz(
        course_id=course_id,
        title=data["title"],
        passing_score=data.get("passing_score", 70),
    )
    db.session.add(quiz)
    db.session.commit()
    return jsonify(quiz_schema.dump(quiz)), 201


@instructor_bp.route("/courses/<int:course_id>/quizzes", methods=["GET"])
@instructor_required
def list_quizzes(course_id):
    current_user_id = get_jwt_identity()
    course = Course.query.filter_by(id=course_id, instructor_id=current_user_id).first()
    if not course:
        return jsonify({"error": "Course not found"}), 404
    quizzes = Quiz.query.filter_by(course_id=course_id).all()
    return jsonify(quizzes_schema.dump(quizzes)), 200


@instructor_bp.route("/quizzes/<int:quiz_id>/questions", methods=["POST"])
@instructor_required
def create_quiz_question(quiz_id):
    current_user_id = get_jwt_identity()
    quiz = Quiz.query.join(Course).filter(
        Quiz.id == quiz_id, Course.instructor_id == current_user_id
    ).first()
    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    data["quiz_id"] = quiz_id

    errors = quiz_question_schema.validate(data)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    question = QuizQuestion(
        quiz_id=quiz_id,
        question_text=data["question_text"],
        option_a=data["option_a"],
        option_b=data["option_b"],
        option_c=data["option_c"],
        option_d=data["option_d"],
        correct_option=data["correct_option"],
    )
    db.session.add(question)
    db.session.commit()
    return jsonify(quiz_question_schema.dump(question)), 201


@instructor_bp.route("/quizzes/<int:quiz_id>/questions", methods=["GET"])
@instructor_required
def list_quiz_questions(quiz_id):
    current_user_id = get_jwt_identity()
    quiz = Quiz.query.join(Course).filter(
        Quiz.id == quiz_id, Course.instructor_id == current_user_id
    ).first()
    if not quiz:
        return jsonify({"error": "Quiz not found"}), 404
    questions = QuizQuestion.query.filter_by(quiz_id=quiz_id).all()
    return jsonify(quiz_questions_schema.dump(questions)), 200


@instructor_bp.route("/questions/<int:question_id>", methods=["PUT"])
@instructor_required
def update_quiz_question(question_id):
    current_user_id = get_jwt_identity()
    question = QuizQuestion.query.join(Quiz).join(Course).filter(
        QuizQuestion.id == question_id, Course.instructor_id == current_user_id
    ).first()
    if not question:
        return jsonify({"error": "Question not found"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400

    errors = quiz_question_schema.validate(data, partial=True)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    question.question_text = data.get("question_text", question.question_text)
    question.option_a = data.get("option_a", question.option_a)
    question.option_b = data.get("option_b", question.option_b)
    question.option_c = data.get("option_c", question.option_c)
    question.option_d = data.get("option_d", question.option_d)
    question.correct_option = data.get("correct_option", question.correct_option)
    db.session.commit()
    return jsonify(quiz_question_schema.dump(question)), 200


@instructor_bp.route("/questions/<int:question_id>", methods=["DELETE"])
@instructor_required
def delete_quiz_question(question_id):
    current_user_id = get_jwt_identity()
    question = QuizQuestion.query.join(Quiz).join(Course).filter(
        QuizQuestion.id == question_id, Course.instructor_id == current_user_id
    ).first()
    if not question:
        return jsonify({"error": "Question not found"}), 404
    db.session.delete(question)
    db.session.commit()
    return jsonify({"message": "Question deleted"}), 200