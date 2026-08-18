from marshmallow import fields, validate, post_load
from extensions import ma
from models import (
    User,
    Course,
    Lesson,
    Enrollment,
    Quiz,
    QuizQuestion,
    QuizSubmission,
    ProgressLog,
    Certificate,
)


class UserSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = User
        load_instance = True
        exclude = ("password_hash",)
        include_fk = True

    id = fields.Integer(dump_only=True)
    username = fields.String(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True, validate=validate.Length(min=6))
    role = fields.String(validate=validate.OneOf(["student", "instructor", "admin"]))
    created_at = fields.DateTime(dump_only=True)

    @post_load
    def hash_password(self, data, **kwargs):
        password = data.pop("password", None)
        if password:
            user = data.get("instance")
            if user:
                user.set_password(password)
            else:
                user = User(**data)
                user.set_password(password)
                return user
        return data


class CourseSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Course
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    title = fields.String(required=True, validate=validate.Length(min=1, max=200))
    description = fields.String(allow_none=True)
    instructor_id = fields.Integer(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    instructor = fields.Nested("UserSchema", only=("id", "username", "email"), dump_only=True)
    lessons = fields.List(fields.Nested("LessonSchema", exclude=("course",)), dump_only=True)


class LessonSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Lesson
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    course_id = fields.Integer(required=True)
    title = fields.String(required=True, validate=validate.Length(min=1, max=200))
    content = fields.String(allow_none=True)
    sequence_order = fields.Integer(required=True, validate=validate.Range(min=0))


class EnrollmentSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Enrollment
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    user_id = fields.Integer(dump_only=True)
    course_id = fields.Integer(required=True)
    enrolled_at = fields.DateTime(dump_only=True)
    is_completed = fields.Boolean(dump_only=True)
    course = fields.Nested("CourseSchema", only=("id", "title", "description"), dump_only=True)


class QuizSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Quiz
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    course_id = fields.Integer(required=True)
    title = fields.String(required=True, validate=validate.Length(min=1, max=200))
    passing_score = fields.Integer(required=True, validate=validate.Range(min=0, max=100))
    questions = fields.List(fields.Nested("QuizQuestionSchema", exclude=("quiz",)), dump_only=True)


class QuizQuestionSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = QuizQuestion
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    quiz_id = fields.Integer(required=True)
    question_text = fields.String(required=True)
    option_a = fields.String(required=True)
    option_b = fields.String(required=True)
    option_c = fields.String(required=True)
    option_d = fields.String(required=True)
    correct_option = fields.String(
        required=True, validate=validate.OneOf(["A", "B", "C", "D"])
    )


class QuizSubmissionSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = QuizSubmission
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    user_id = fields.Integer(dump_only=True)
    quiz_id = fields.Integer(required=True)
    score = fields.Integer(dump_only=True)
    passed = fields.Boolean(dump_only=True)
    submitted_at = fields.DateTime(dump_only=True)
    quiz = fields.Nested("QuizSchema", only=("id", "title", "passing_score"), dump_only=True)


class ProgressLogSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = ProgressLog
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    user_id = fields.Integer(dump_only=True)
    lesson_id = fields.Integer(required=True)
    completed_at = fields.DateTime(dump_only=True)
    lesson = fields.Nested("LessonSchema", only=("id", "title", "sequence_order"), dump_only=True)


class CertificateSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Certificate
        load_instance = True
        include_fk = True
        include_relationships = True

    id = fields.Integer(dump_only=True)
    user_id = fields.Integer(dump_only=True)
    course_id = fields.Integer(dump_only=True)
    issued_at = fields.DateTime(dump_only=True)
    certificate_code = fields.String(dump_only=True)
    course = fields.Nested("CourseSchema", only=("id", "title"), dump_only=True)
    user = fields.Nested("UserSchema", only=("id", "username", "email"), dump_only=True)


user_schema = UserSchema()
users_schema = UserSchema(many=True)

course_schema = CourseSchema()
courses_schema = CourseSchema(many=True)

lesson_schema = LessonSchema()
lessons_schema = LessonSchema(many=True)

enrollment_schema = EnrollmentSchema()
enrollments_schema = EnrollmentSchema(many=True)

quiz_schema = QuizSchema()
quizzes_schema = QuizSchema(many=True)

quiz_question_schema = QuizQuestionSchema()
quiz_questions_schema = QuizQuestionSchema(many=True)

quiz_submission_schema = QuizSubmissionSchema()
quiz_submissions_schema = QuizSubmissionSchema(many=True)

progress_log_schema = ProgressLogSchema()
progress_logs_schema = ProgressLogSchema(many=True)

certificate_schema = CertificateSchema()
certificates_schema = CertificateSchema(many=True)