import json
from django.contrib.auth.models import User
from .models import Course, QuizQuestion, QuizResult, UserStudyProfile, QuizAttempt


def role_and_sidebar_stats(request):
    """Xác định vai trò theo phiên đăng nhập, lấy số liệu thực từ CSDL và dữ liệu Flashcard."""
    user = getattr(request, "user", None)
    role = "guest"
    role_label = "Khách"
    can_switch_mode = False

    if user and user.is_authenticated:
        can_switch_mode = bool(user.is_staff or user.is_superuser)
        session_role = request.session.get("active_role", "")

        if session_role == "student":
            role = "student"
            role_label = "Sinh viên"
        elif session_role == "lecturer" and (user.is_staff or user.is_superuser):
            role = "lecturer"
            role_label = "Giảng viên"
        elif session_role == "admin" and user.is_superuser:
            role = "admin"
            role_label = "Quản trị viên"
        elif user.is_superuser:
            role = "admin"
            role_label = "Quản trị viên"
        elif user.is_staff:
            role = "lecturer"
            role_label = "Giảng viên"
        else:
            role = "student"
            role_label = "Sinh viên"

    stats = {
        "role": role,
        "role_label": role_label,
        "can_switch_mode": can_switch_mode,
        "courses": 0,
        "exams": 6,
        "questions": 0,
        "users": 0,
        "students": 0,
        "lecturers": 0,
        "total_results": 0,
        "sys_avg_score": 0.0,
        "my_attempts": 0,
        "my_avg_score": 0.0,
        "my_streak": 0,
        "my_weak_count": 0,
        "weak_topics_list": [],
        "flashcards_json": "[]",
    }

    fallback_cards = [
        {
            "topic": "Python & Django",
            "front": "Trong kiến trúc MVT của Django, thành phần nào chịu trách nhiệm làm việc với CSDL?",
            "back": "Đáp án A: Model (ORM)",
        },
        {
            "topic": "OOP Java",
            "front": "Đặc tính nào của OOP giúp che giấu dữ liệu nội bộ của đối tượng?",
            "back": "Đáp án B: Tính đóng gói (Encapsulation)",
        },
        {
            "topic": "DSA & Thuật toán",
            "front": "Độ phức tạp thời gian trung bình của thuật toán tìm kiếm nhị phân là gì?",
            "back": "Đáp án C: O(log n)",
        },
        {
            "topic": "Cơ sở dữ liệu",
            "front": "Khóa ngoại (Foreign Key) dùng để làm gì trong CSDL quan hệ?",
            "back": "Đáp án B: Đảm bảo toàn vẹn tham chiếu giữa các bảng",
        },
        {
            "topic": "Web & HTTP",
            "front": "Mã trạng thái HTTP nào biểu thị yêu cầu đã được xử lý thành công?",
            "back": "Đáp án D: 200 OK",
        },
    ]

    try:
        stats["courses"] = Course.objects.count()
        custom_exams = Course.objects.filter(title__startswith="[Đề thi]").count()
        stats["exams"] = 6 + custom_exams
        stats["questions"] = QuizQuestion.objects.count()
        stats["users"] = User.objects.count()
        stats["lecturers"] = User.objects.filter(is_staff=True, is_superuser=False).count()
        stats["students"] = User.objects.filter(is_staff=False, is_superuser=False).count()

        all_results = QuizResult.objects.all()
        total_res_cnt = all_results.count()
        stats["total_results"] = total_res_cnt
        if total_res_cnt:
            stats["sys_avg_score"] = round(sum(r.score for r in all_results) / total_res_cnt, 1)

        if user and user.is_authenticated:
            my_res = QuizResult.objects.filter(user=user)
            cnt = my_res.count()
            stats["my_attempts"] = cnt
            if cnt:
                stats["my_avg_score"] = round(sum(r.score for r in my_res) / cnt, 1)

            profile = UserStudyProfile.objects.filter(user=user).first()
            if profile:
                stats["my_streak"] = profile.streak_days or 0

            weak_topics = list({
                a.weak_topic
                for a in QuizAttempt.objects.filter(user=user)
                if a.weak_topic and a.weak_topic != "Chưa xác định"
            })
            stats["my_weak_count"] = len(weak_topics)
            stats["weak_topics_list"] = weak_topics[:4]

        cards = []
        opt_fields = {"A": "option_a", "B": "option_b", "C": "option_c", "D": "option_d"}
        for q in QuizQuestion.objects.order_by("-id")[:25]:
            ans_key = q.correct_answer if q.correct_answer in opt_fields else "A"
            ans_val = getattr(q, opt_fields[ans_key], "")
            cards.append({
                "topic": q.topic or "Ngân hàng đề",
                "front": q.question_text,
                "back": f"Đáp án {ans_key}: {ans_val}",
            })
        stats["flashcards_json"] = json.dumps(cards or fallback_cards, ensure_ascii=False)
    except Exception:
        stats["flashcards_json"] = json.dumps(fallback_cards, ensure_ascii=False)

    return {"role_ctx": stats}