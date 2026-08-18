#!/usr/bin/env python
"""
Database initialization and seeding script for LMS.
Run with: python init_db.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from extensions import db
from models import User, Course, Lesson, Enrollment, Quiz, QuizQuestion


def seed_database():
    app = create_app()

    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("Tables created successfully.")

        print("Seeding default users...")

        admin = User.query.filter_by(username="admin").first()
        if not admin:
            admin = User(username="admin", email="admin@lms.local", role="admin")
            admin.set_password("admin123")
            db.session.add(admin)
            print("Created admin user: admin / admin123")
        else:
            print("Admin user already exists.")

        instructor = User.query.filter_by(username="instructor").first()
        if not instructor:
            instructor = User(username="instructor", email="instructor@lms.local", role="instructor")
            instructor.set_password("instructor123")
            db.session.add(instructor)
            print("Created instructor user: instructor / instructor123")
        else:
            print("Instructor user already exists.")

        student = User.query.filter_by(username="student").first()
        if not student:
            student = User(username="student", email="student@lms.local", role="student")
            student.set_password("student123")
            db.session.add(student)
            print("Created student user: student / student123")
        else:
            print("Student user already exists.")

        db.session.commit()
        print("Default users seeded successfully.")

        print("\n--- Database Initialization Complete ---")
        print("Test credentials:")
        print("  Admin:      admin / admin123")
        print("  Instructor: instructor / instructor123")
        print("  Student:    student / student123")
        print("\nAPI Base URL: http://localhost:5000/api")
        print("Health Check: http://localhost:5000/health")


if __name__ == "__main__":
    seed_database()