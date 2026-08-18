import enum
import datetime as dt

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Date, Time, Text,
    ForeignKey, Enum, Float, UniqueConstraint
)
from sqlalchemy.orm import relationship

from app.database import Base


# ---------------------------------------------------------------------------
# Rollar
# ---------------------------------------------------------------------------
class RoleEnum(str, enum.Enum):
    super_admin = "super_admin"
    admin = "admin"
    teacher = "teacher"
    student = "student"


class NewsStatusEnum(str, enum.Enum):
    draft = "draft"
    published = "published"


class AttendanceStatusEnum(str, enum.Enum):
    present = "present"      # Kelgan
    absent = "absent"        # Kelmagan
    late = "late"             # Kechikkan
    excused = "excused"       # Sababli


# ---------------------------------------------------------------------------
# Foydalanuvchi (login qiluvchi barcha shaxslar: admin/teacher/student)
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    login = Column(String(64), unique=True, index=True, nullable=False)
    phone = Column(String(20), unique=True, index=True, nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.student)
    is_active = Column(Boolean, default=True)
    telegram_chat_id = Column(String(64), unique=True, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    student_profile = relationship("Student", back_populates="user", uselist=False, cascade="all, delete-orphan")
    teacher_profile = relationship("Teacher", back_populates="user", uselist=False, cascade="all, delete-orphan")
    otp_codes = relationship("OTPCode", back_populates="user", cascade="all, delete-orphan")


class OTPCode(Base):
    """Parolni tiklash / login tasdiqlash uchun bir martalik kodlar."""
    __tablename__ = "otp_codes"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    code = Column(String(10), nullable=False)
    purpose = Column(String(32), default="password_reset")  # password_reset | login_verify
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False)

    user = relationship("User", back_populates="otp_codes")


# ---------------------------------------------------------------------------
# Kurs / Guruh
# ---------------------------------------------------------------------------
class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)          # Masalan: "IELTS"
    description = Column(Text, nullable=True)
    image_url = Column(String(255), nullable=True)
    duration_months = Column(Integer, default=3)
    price = Column(Float, default=0)
    is_active = Column(Boolean, default=True)

    groups = relationship("Group", back_populates="course", cascade="all, delete-orphan")


class Teacher(Base):
    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    first_name = Column(String(80), nullable=False)
    last_name = Column(String(80), nullable=False)
    phone = Column(String(20), nullable=True)
    photo_url = Column(String(255), nullable=True)
    bio = Column(Text, nullable=True)
    specialty = Column(String(120), nullable=True)

    user = relationship("User", back_populates="teacher_profile")
    groups = relationship("Group", back_populates="teacher")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False)            # Masalan: "IELTS-14A"
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=True)
    room = Column(String(40), nullable=True)
    is_active = Column(Boolean, default=True)

    course = relationship("Course", back_populates="groups")
    teacher = relationship("Teacher", back_populates="groups")
    students = relationship("Student", back_populates="group")
    lessons = relationship("Lesson", back_populates="group", cascade="all, delete-orphan")


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    first_name = Column(String(80), nullable=False)
    last_name = Column(String(80), nullable=False)
    phone = Column(String(20), nullable=True)
    birth_date = Column(Date, nullable=True)
    gender = Column(String(10), nullable=True)           # "M" / "F"
    photo_url = Column(String(255), nullable=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    user = relationship("User", back_populates="student_profile")
    group = relationship("Group", back_populates="students")
    attendances = relationship("Attendance", back_populates="student", cascade="all, delete-orphan")
    results = relationship("Result", back_populates="student", cascade="all, delete-orphan")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


# ---------------------------------------------------------------------------
# Dars jadvali
# ---------------------------------------------------------------------------
class WeekDayEnum(str, enum.Enum):
    mon = "Dushanba"
    tue = "Seshanba"
    wed = "Chorshanba"
    thu = "Payshanba"
    fri = "Juma"
    sat = "Shanba"
    sun = "Yakshanba"


class Lesson(Base):
    """Haftalik takrorlanuvchi dars jadvali yozuvi."""
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    weekday = Column(Enum(WeekDayEnum), nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    room = Column(String(40), nullable=True)

    group = relationship("Group", back_populates="lessons")
    attendances = relationship("Attendance", back_populates="lesson", cascade="all, delete-orphan")


class Attendance(Base):
    __tablename__ = "attendances"
    __table_args__ = (UniqueConstraint("student_id", "lesson_id", "date", name="uix_attendance"),)

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    date = Column(Date, nullable=False, default=dt.date.today)
    status = Column(Enum(AttendanceStatusEnum), nullable=False, default=AttendanceStatusEnum.present)
    marked_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    student = relationship("Student", back_populates="attendances")
    lesson = relationship("Lesson", back_populates="attendances")


class ResultTypeEnum(str, enum.Enum):
    test = "test"
    homework = "homework"
    exam = "exam"


class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=True)
    type = Column(Enum(ResultTypeEnum), default=ResultTypeEnum.test)
    title = Column(String(150), nullable=False)
    score = Column(Float, nullable=False)         # 0-100 shkala
    max_score = Column(Float, default=100)
    date = Column(Date, default=dt.date.today)
    comment = Column(Text, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    student = relationship("Student", back_populates="results")


# ---------------------------------------------------------------------------
# Yangiliklar
# ---------------------------------------------------------------------------
class News(Base):
    __tablename__ = "news"

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    image_url = Column(String(255), nullable=True)
    short_text = Column(String(500), nullable=True)
    full_text = Column(Text, nullable=False)
    audience = Column(String(20), default="all")   # all | students | teachers
    status = Column(Enum(NewsStatusEnum), default=NewsStatusEnum.draft)
    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)


# ---------------------------------------------------------------------------
# Bildirishnomalar
# ---------------------------------------------------------------------------
class NotificationTypeEnum(str, enum.Enum):
    news = "news"
    lesson = "lesson"
    lesson_reminder = "lesson_reminder"
    grade = "grade"
    attendance = "attendance"
    homework = "homework"
    announcement = "announcement"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(Enum(NotificationTypeEnum), default=NotificationTypeEnum.announcement)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=True)
    is_read = Column(Boolean, default=False)
    is_sent_to_telegram = Column(Boolean, default=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
