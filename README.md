# Large-Scale Learning Management System (LMS) REST API

A production-ready Flask REST API for a Learning Management System with role-based access control, asynchronous certificate generation, and comprehensive course management.

---

## Features

- **Authentication & Authorization**: JWT-based auth with role claims (student, instructor, admin)
- **Course Management**: Instructors create courses, lessons (with sequencing), and quizzes
- **Student Experience**: Enrollment, lesson progress tracking, quiz submission with auto-grading
- **Certificates**: Automatic certificate generation upon course completion (Celery async task)
- **Database**: SQLAlchemy with SQLite default, PostgreSQL override via env var
- **Zero-Config Startup**: Runs out-of-the-box with sensible defaults

---

## Requirements

- Python 3.10+
- Redis (optional - Celery runs in eager mode by default)

---

## Quick Start (PowerShell)

```powershell
# 1. Clone/navigate to project directory
cd C:\path\to\your\project

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
.\venv\Scripts\Activate.ps1

# 4. Install dependencies
pip install -r requirements.txt

# 5. Initialize database & seed default users
python init_db.py

# 6. Start the server
python app.py
```

Server runs at: **http://localhost:5000**

Health check: **http://localhost:5000/health**

---

## Default Test Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Instructor | `instructor` | `instructor123` |
| Student | `student` | `student123` |

---

## API Endpoints

### Authentication (`/api/auth`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/register` | Register new user (username, email, password, role) |
| POST | `/login` | Login, returns JWT access token |
| GET | `/me` | Get current user profile (requires auth) |

### Instructor Routes (`/api/instructor`) - Requires `instructor` or `admin` role

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/courses` | Create course |
| GET | `/courses` | List instructor's courses |
| GET | `/courses/<id>` | Get course details |
| PUT | `/courses/<id>` | Update course |
| DELETE | `/courses/<id>` | Delete course |
| POST | `/courses/<id>/lessons` | Create lesson |
| GET | `/courses/<id>/lessons` | List lessons (ordered) |
| PUT | `/lessons/<id>` | Update lesson |
| DELETE | `/lessons/<id>` | Delete lesson |
| POST | `/courses/<id>/quizzes` | Create quiz |
| GET | `/courses/<id>/quizzes` | List quizzes |
| POST | `/quizzes/<id>/questions` | Add question to quiz |
| GET | `/quizzes/<id>/questions` | List quiz questions |
| PUT | `/questions/<id>` | Update question |
| DELETE | `/questions/<id>` | Delete question |

### Student Routes (`/api/student`) - Requires `student`, `instructor`, or `admin` role

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/courses` | List all available courses |
| POST | `/enroll/<course_id>` | Enroll in a course |
| GET | `/enrollments` | List my enrollments |
| GET | `/courses/<id>/lessons` | List course lessons (enrolled only) |
| POST | `/lessons/<id>/complete` | Mark lesson complete |
| GET | `/progress` | View lesson progress |
| GET | `/courses/<id>/quizzes` | List course quizzes with questions |
| POST | `/quizzes/<id>/submit` | Submit quiz answers |
| GET | `/quiz-submissions` | List my quiz submissions |
| GET | `/certificates` | List my certificates |
| GET | `/certificates/<course_id>` | Get specific certificate |

---

## Example API Usage

### Login
```powershell
$body = @{ username = "admin"; password = "admin123" } | ConvertTo-Json
$response = Invoke-RestMethod -Uri "http://localhost:5000/api/auth/login" -Method Post -Body $body -ContentType "application/json"
$token = $response.access_token
$headers = @{ Authorization = "Bearer $token" }
```

### Create Course (Instructor)
```powershell
$body = @{ title = "Python Fundamentals"; description = "Learn Python from scratch" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:5000/api/instructor/courses" -Method Post -Headers $headers -Body $body -ContentType "application/json"
```

### Enroll in Course (Student)
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/student/enroll/1" -Method Post -Headers $headers
```

### Mark Lesson Complete (Student)
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/student/lessons/1/complete" -Method Post -Headers $headers
```

### Submit Quiz (Student)
```powershell
$body = @{ answers = @{ "1" = "A"; "2" = "C"; "3" = "B" } } | ConvertTo-Json -Depth 3
Invoke-RestMethod -Uri "http://localhost:5000/api/student/quizzes/1/submit" -Method Post -Headers $headers -Body $body -ContentType "application/json"
```

---

## Environment Variables (Optional)

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///lms.db` | Database connection string |
| `JWT_SECRET_KEY` | `jwt-secret-key-change-in-production` | JWT signing key |
| `SECRET_KEY` | `dev-secret-key-change-in-production` | Flask secret key |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Celery broker (Redis) |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/0` | Celery result backend |
| `CELERY_TASK_ALWAYS_EAGER` | `true` | Run tasks synchronously (no Redis needed) |
| `FLASK_ENV` | `development` | Flask environment |

**To use PostgreSQL:**
```powershell
$env:DATABASE_URL = "postgresql://user:pass@localhost/lms"
$env:JWT_SECRET_KEY = "your-secure-jwt-secret"
$env:SECRET_KEY = "your-secure-flask-secret"
$env:CELERY_TASK_ALWAYS_EAGER = "false"
# Ensure Redis is running
```

---

## Project Structure

```
.
├── app.py                 # Application factory
├── config.py              # Configuration classes
├── extensions.py          # Extension instances (db, ma, jwt, celery)
├── models.py              # SQLAlchemy models (9 models)
├── schemas.py             # Marshmallow schemas
├── decorators.py          # JWT role decorators
├── tasks.py               # Celery background tasks
├── init_db.py             # Database initialization & seeding
├── requirements.txt       # Python dependencies
├── routes/
│   ├── __init__.py
│   ├── auth.py           # Auth endpoints
│   ├── instructor.py     # Instructor endpoints
│   └── student.py        # Student endpoints
└── README.md
```

---

## Business Logic Highlights

1. **Auto-Certificate Generation**: When a student completes all lessons in an enrolled course, the enrollment is marked complete and `generate_certificate_task` is triggered via Celery.

2. **Quiz Auto-Grading**: Quiz submissions are automatically scored against correct answers. Score percentage compared to quiz `passing_score` determines pass/fail.

3. **Role-Based Access**: JWT tokens contain `role` claim. Decorators enforce permissions:
   - `@instructor_required` → instructor or admin
   - `@student_required` → student, instructor, or admin
   - `@admin_required` → admin only
   - `@role_required("admin", "instructor")` → custom

4. **Celery Eager Mode**: By default, `CELERY_TASK_ALWAYS_EAGER=true` runs tasks synchronously in-process. No Redis required for development.

---

## Running with Redis (Production)

1. Start Redis: `redis-server`
2. Set env vars:
   ```powershell
   $env:CELERY_TASK_ALWAYS_EAGER = "false"
   $env:CELERY_BROKER_URL = "redis://localhost:6379/0"
   ```
3. Start Celery worker (separate terminal):
   ```powershell
   .\venv\Scripts\Activate.ps1
   celery -A app.celery worker --loglevel=info
   ```
4. Start Flask app: `python app.py`

---

## Testing

```powershell
# Run health check
Invoke-RestMethod -Uri "http://localhost:5000/health" -Method Get
```

---

## License

MIT License - Feel free to use for learning or production.