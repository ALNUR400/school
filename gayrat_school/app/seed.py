"""
Demo ma'lumotlar bilan bazani to'ldirish skripti.

Ishga tushirish:
    python -m app.seed
"""
import datetime as dt

from app.database import Base, engine, SessionLocal
from app.models import (
    User, RoleEnum, Student, Teacher, Course, Group, Lesson, WeekDayEnum,
    Attendance, AttendanceStatusEnum, Result, ResultTypeEnum, News, NewsStatusEnum,
)
from app.security import hash_password

Base.metadata.create_all(bind=engine)


def seed():
    db = SessionLocal()
    try:
        if db.query(User).filter(User.login == "admin").first():
            print("Ma'lumotlar allaqachon mavjud. Chiqilmoqda.")
            return

        # --- Super admin -----------------------------------------------------
        admin_user = User(
            login="admin",
            phone="+998901234567",
            hashed_password=hash_password("Admin123!"),
            role=RoleEnum.super_admin,
        )
        db.add(admin_user)

        # --- O'qituvchi --------------------------------------------------------
        teacher_user = User(
            login="teacher1",
            phone="+998901112233",
            hashed_password=hash_password("Teacher123!"),
            role=RoleEnum.teacher,
        )
        db.add(teacher_user)
        db.flush()

        teacher = Teacher(
            user_id=teacher_user.id,
            first_name="Dilnoza",
            last_name="Karimova",
            phone="+998901112233",
            specialty="IELTS / Ingliz tili",
            bio="8 yillik tajribaga ega IELTS instruktori (8.0 band).",
        )
        db.add(teacher)
        db.flush()

        # --- Kurs va guruh -------------------------------------------------
        course = Course(
            name="IELTS",
            description="IELTS imtihoniga tayyorlov kursi — Speaking, Writing, Listening, Reading.",
            duration_months=4,
            price=1200000,
        )
        db.add(course)
        db.flush()

        group = Group(name="IELTS-14A", course_id=course.id, teacher_id=teacher.id, room="204-xona")
        db.add(group)
        db.flush()

        # --- Dars jadvali ----------------------------------------------------
        lesson1 = Lesson(
            group_id=group.id, weekday=WeekDayEnum.mon,
            start_time=dt.time(9, 0), end_time=dt.time(10, 30), room="204-xona",
        )
        lesson2 = Lesson(
            group_id=group.id, weekday=WeekDayEnum.wed,
            start_time=dt.time(9, 0), end_time=dt.time(10, 30), room="204-xona",
        )
        db.add_all([lesson1, lesson2])
        db.flush()

        # --- O'quvchi ------------------------------------------------------
        student_user = User(
            login="student1",
            phone="+998901112200",
            hashed_password=hash_password("Student123!"),
            role=RoleEnum.student,
        )
        db.add(student_user)
        db.flush()

        student = Student(
            user_id=student_user.id,
            first_name="Aziz",
            last_name="Yusupov",
            phone="+998901112200",
            birth_date=dt.date(2006, 5, 12),
            gender="M",
            group_id=group.id,
        )
        db.add(student)
        db.flush()

        # --- Davomat namunasi ------------------------------------------------
        for i, status in enumerate([
            AttendanceStatusEnum.present, AttendanceStatusEnum.present,
            AttendanceStatusEnum.absent, AttendanceStatusEnum.present,
        ]):
            db.add(Attendance(
                student_id=student.id,
                lesson_id=lesson1.id,
                date=dt.date.today() - dt.timedelta(days=7 * i),
                status=status,
            ))

        # --- Natijalar namunasi -----------------------------------------------
        db.add(Result(
            student_id=student.id, group_id=group.id, type=ResultTypeEnum.test,
            title="Mock IELTS test #1", score=78, max_score=100, date=dt.date.today(),
        ))
        db.add(Result(
            student_id=student.id, group_id=group.id, type=ResultTypeEnum.homework,
            title="Writing Task 2 uy vazifasi", score=85, max_score=100,
            date=dt.date.today() - dt.timedelta(days=3),
        ))

        # --- Yangilik -------------------------------------------------------
        db.add(News(
            title="G'AYRAT SCHOOLda yangi o'quv guruhi ochildi!",
            short_text="Yangi o'quvchilar uchun yangi guruhlar tashkil qilindi.",
            full_text=(
                "Hurmatli o'quvchilar! G'AYRAT SCHOOL markazida IELTS va Ingliz tili "
                "yo'nalishlari bo'yicha yangi guruhlar ochildi. Batafsil ma'lumot uchun "
                "administratorga murojaat qiling."
            ),
            status=NewsStatusEnum.published,
            published_at=dt.datetime.utcnow(),
            created_by_id=admin_user.id,
        ))

        db.commit()
        print("✅ Demo ma'lumotlar muvaffaqiyatli qo'shildi.")
        print("   Admin login:   admin   / Admin123!")
        print("   Teacher login: teacher1 / Teacher123!")
        print("   Student login: student1 / Student123!")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
