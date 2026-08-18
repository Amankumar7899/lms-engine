from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    courses_taught = db.relationship(
        "Course", back_populates="instructor", lazy="dynamic", cascade="all, delete-orphan"
    )
    enrollments = db.relationship(
        "Enrollment", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )
    quiz_submissions = db.relationship(
        "QuizSubmission", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )
    progress_logs = db.relationship(
        "ProgressLog", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )
    certificates = db.relationship(
        "Certificate", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    instructor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    instructor = db.relationship("User", back_populates="courses_taught")
    lessons = db.relationship(
        "Lesson", back_populates="course", lazy="dynamic", cascade="all, delete-orphan", order_by="Lesson.sequence_order"
    )
    enrollments = db.relationship(
        "Enrollment", back_populates="course", lazy="dynamic", cascade="all, delete-orphan"
    )
    quizzes = db.relationship(
        "Quiz", back_populates="course", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Course {self.title}>"


class Lesson(db.Model):
    __tablename__ = "lessons"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)
    sequence_order = db.Column(db.Integer, nullable=False, default=0)

    course = db.relationship("Course", back_populates="lessons")
    progress_logs = db.relationship(
        "ProgressLog", back_populates="lesson", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Lesson {self.title} (Course {self.course_id})>"


class Enrollment(db.Model):
    __tablename__ = "enrollments"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)

    user = db.relationship("User", back_populates="enrollments")
    course = db.relationship("Course", back_populates="enrollments")

    __table_args__ = (db.UniqueConstraint("user_id", "course_id", name="unique_user_course_enrollment"),)

    def __repr__(self):
        return f"<Enrollment User:{self.user_id} Course:{self.course_id} Completed:{self.is_completed}>"


class Quiz(db.Model):
    __tablename__ = "quizzes"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    passing_score = db.Column(db.Integer, nullable=False, default=70)

    course = db.relationship("Course", back_populates="quizzes")
    questions = db.relationship(
        "QuizQuestion", back_populates="quiz", lazy="dynamic", cascade="all, delete-orphan"
    )
    submissions = db.relationship(
        "QuizSubmission", back_populates="quiz", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Quiz {self.title} (Course {self.course_id})>"


class QuizQuestion(db.Model):
    __tablename__ = "quiz_questions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(500), nullable=False)
    option_b = db.Column(db.String(500), nullable=False)
    option_c = db.Column(db.String(500), nullable=False)
    option_d = db.Column(db.String(500), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)

    quiz = db.relationship("Quiz", back_populates="questions")

    def __repr__(self):
        return f"<QuizQuestion {self.id} (Quiz {self.quiz_id})>"


class QuizSubmission(db.Model):
    __tablename__ = "quiz_submissions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    passed = db.Column(db.Boolean, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    user = db.relationship("User", back_populates="quiz_submissions")
    quiz = db.relationship("Quiz", back_populates="submissions")

    def __repr__(self):
        return f"<QuizSubmission User:{self.user_id} Quiz:{self.quiz_id} Score:{self.score}>"


class ProgressLog(db.Model):
    __tablename__ = "progress_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey("lessons.id"), nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    user = db.relationship("User", back_populates="progress_logs")
    lesson = db.relationship("Lesson", back_populates="progress_logs")

    __table_args__ = (db.UniqueConstraint("user_id", "lesson_id", name="unique_user_lesson_progress"),)

    def __repr__(self):
        return f"<ProgressLog User:{self.user_id} Lesson:{self.lesson_id}>"


class Certificate(db.Model):
    __tablename__ = "certificates"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    issued_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    certificate_code = db.Column(db.String(64), unique=True, nullable=False)

    user = db.relationship("User", back_populates="certificates")
    course = db.relationship("Course")

    __table_args__ = (db.UniqueConstraint("user_id", "course_id", name="unique_user_course_certificate"),)

    def __repr__(self):
        return f"<Certificate {self.certificate_code} (User:{self.user_id} Course:{self.course_id})>"