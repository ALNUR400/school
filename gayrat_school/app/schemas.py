import datetime as dt
from typing import Optional, List

from pydantic import BaseModel, ConfigDict

from app.models import RoleEnum, NewsStatusEnum, AttendanceStatusEnum, ResultTypeEnum, WeekDayEnum


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    login: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: RoleEnum


class ForgotPasswordRequest(BaseModel):
    phone: str


class VerifyOTPRequest(BaseModel):
    phone: str
    code: str


class ResetPasswordRequest(BaseModel):
    phone: str
    code: str
    new_password: str


# ---------------------------------------------------------------------------
# Student
# ---------------------------------------------------------------------------
class StudentCreate(BaseModel):
    first_name: str
    last_name: str
    phone: Optional[str] = None
    birth_date: Optional[dt.date] = None
    gender: Optional[str] = None
    photo_url: Optional[str] = None
    group_id: Optional[int] = None
    login: str
    password: str


class StudentUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    birth_date: Optional[dt.date] = None
    gender: Optional[str] = None
    photo_url: Optional[str] = None
    group_id: Optional[int] = None
    is_active: Optional[bool] = None


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str
    phone: Optional[str] = None
    photo_url: Optional[str] = None
    group_id: Optional[int] = None
    is_active: bool


class StudentDashboardOut(BaseModel):
    full_name: str
    group_name: Optional[str] = None
    course_name: Optional[str] = None
    teacher_name: Optional[str] = None
    attendance_percent: float
    average_score: float
    courses_count: int
    pending_homeworks: int
    next_lesson: Optional[str] = None
    photo_url: Optional[str] = None


# ---------------------------------------------------------------------------
# Teacher
# ---------------------------------------------------------------------------
class TeacherCreate(BaseModel):
    first_name: str
    last_name: str
    phone: Optional[str] = None
    photo_url: Optional[str] = None
    bio: Optional[str] = None
    specialty: Optional[str] = None
    login: str
    password: str


class TeacherOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str
    phone: Optional[str] = None
    photo_url: Optional[str] = None
    specialty: Optional[str] = None


# ---------------------------------------------------------------------------
# Course / Group
# ---------------------------------------------------------------------------
class CourseCreate(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    duration_months: int = 3
    price: float = 0


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    duration_months: int
    price: float
    is_active: bool


class GroupCreate(BaseModel):
    name: str
    course_id: int
    teacher_id: Optional[int] = None
    room: Optional[str] = None


class GroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    course_id: int
    teacher_id: Optional[int] = None
    room: Optional[str] = None
    is_active: bool


# ---------------------------------------------------------------------------
# Lesson / Schedule
# ---------------------------------------------------------------------------
class LessonCreate(BaseModel):
    group_id: int
    weekday: WeekDayEnum
    start_time: dt.time
    end_time: dt.time
    room: Optional[str] = None


class LessonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    group_id: int
    weekday: WeekDayEnum
    start_time: dt.time
    end_time: dt.time
    room: Optional[str] = None


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------
class AttendanceMark(BaseModel):
    student_id: int
    lesson_id: int
    date: dt.date
    status: AttendanceStatusEnum


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    lesson_id: int
    date: dt.date
    status: AttendanceStatusEnum


# ---------------------------------------------------------------------------
# Result
# ---------------------------------------------------------------------------
class ResultCreate(BaseModel):
    student_id: int
    group_id: Optional[int] = None
    type: ResultTypeEnum = ResultTypeEnum.test
    title: str
    score: float
    max_score: float = 100
    date: Optional[dt.date] = None
    comment: Optional[str] = None


class ResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    type: ResultTypeEnum
    title: str
    score: float
    max_score: float
    date: dt.date
    comment: Optional[str] = None


# ---------------------------------------------------------------------------
# News
# ---------------------------------------------------------------------------
class NewsCreate(BaseModel):
    title: str
    image_url: Optional[str] = None
    short_text: Optional[str] = None
    full_text: str
    audience: str = "all"
    status: NewsStatusEnum = NewsStatusEnum.draft


class NewsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    image_url: Optional[str] = None
    short_text: Optional[str] = None
    full_text: str
    status: NewsStatusEnum
    published_at: Optional[dt.datetime] = None


# ---------------------------------------------------------------------------
# Notification
# ---------------------------------------------------------------------------
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type: str
    title: str
    body: Optional[str] = None
    is_read: bool
    created_at: dt.datetime


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------
class AdminDashboardOut(BaseModel):
    total_students: int
    total_teachers: int
    total_courses: int
    total_groups: int
    todays_lessons: int
    average_attendance: float
