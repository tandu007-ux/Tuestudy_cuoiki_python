import csv
from functools import wraps
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import (
    Course,
    QuizQuestion,
    UserProgress,
    QuizResult,
    UserStudyProfile,
    QuizAttempt,
)


# =====================================================================
# 0. DECORATOR KIỂM SOÁT PHÂN QUYỀN THEO VAI TRÒ
# =====================================================================
def admin_required(view_func):
    @wraps(view_func)
    @login_required(login_url="courses:login")
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.error(request, "Chỉ Quản trị viên (Admin) mới có quyền truy cập khu vực này!")
            if request.user.is_staff:
                return redirect("/workspace/?role=lecturer")
            return redirect("/workspace/?role=student")
        return view_func(request, *args, **kwargs)
    return _wrapped


# =====================================================================
# 1. ĐIỀU HƯỚNG CƠ BẢN & XÁC THỰC TÀI KHOẢN (CHỌN CHẾ ĐỘ SV / GV)
# =====================================================================
def home_view(request):
    featured_courses = Course.objects.all().order_by("-id")[:6]
    return render(request, "courses/home.html", {
        "featured_courses": featured_courses,
    })


def course_list_view(request):
    search_query = request.GET.get("q", "").strip()
    courses = Course.objects.all().order_by("-id")
    if search_query:
        courses = courses.filter(title__icontains=search_query)

    return render(request, "courses/courses_list.html", {
        "search_query": search_query,
        "courses": courses,
    })


def login_view(request):
    """Đăng nhập và vào đúng chế độ Sinh viên hoặc Giảng viên mà người dùng chọn."""
    selected_role = (request.POST.get("login_role") or request.GET.get("role") or "student").strip().lower()
    if selected_role not in ("student", "lecturer"):
        selected_role = "student"

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:
            messages.error(request, "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu!")
            return render(request, "courses/login.html", {
                "selected_role": selected_role,
                "entered_username": username,
            })

        user = authenticate(request, username=username, password=password)
        if user is None:
            messages.error(request, "Tên đăng nhập hoặc mật khẩu không chính xác!")
            return render(request, "courses/login.html", {
                "selected_role": selected_role,
                "entered_username": username,
            })

        # Chế độ Giảng viên: vào thẳng không gian Giảng viên
        if selected_role == "lecturer":
            if not (user.is_staff or user.is_superuser):
                messages.error(
                    request,
                    f"Tài khoản '{user.username}' thuộc nhóm Sinh viên, chưa được cấp quyền Giảng viên! Hãy chọn chế độ Sinh viên để đăng nhập.",
                )
                return render(request, "courses/login.html", {
                    "selected_role": "student",
                    "entered_username": username,
                })

            login(request, user)
            request.session["active_role"] = "lecturer"
            messages.success(request, f"Đăng nhập thành công với chế độ Giảng viên ({user.username})!")
            return redirect("/workspace/?role=lecturer")

        # Chế độ Sinh viên
        login(request, user)
        request.session["active_role"] = "student"
        messages.success(request, f"Đăng nhập thành công với chế độ Sinh viên ({user.username})!")
        return redirect("/workspace/?role=student")

    return render(request, "courses/login.html", {
        "selected_role": selected_role,
        "entered_username": "",
    })


def logout_view(request):
    logout(request)
    messages.info(request, "Bạn đã đăng xuất khỏi hệ thống.")
    return redirect("courses:login")


def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:
            messages.error(request, "Tên đăng nhập và mật khẩu không được để trống!")
            return render(request, "courses/register.html")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Tên tài khoản này đã tồn tại!")
            return render(request, "courses/register.html")

        user = User.objects.create_user(username=username, email=email, password=password)
        UserStudyProfile.objects.get_or_create(user=user)
        messages.success(request, "Đăng ký tài khoản thành công! Vui lòng đăng nhập.")
        return redirect("courses:login")

    return render(request, "courses/register.html")


# =====================================================================
# 2. CHỌN BỘ ĐỀ THEO MÔN & CHẤM ĐIỂM TRẮC NGHIỆM (30 CÂU)
# =====================================================================
EXAM_BANKS = {
    "all": "Tổng hợp tất cả các môn (30 câu)",
    "python_django": "Bộ đề Python & Django",
    "dsa": "Bộ đề Cấu trúc dữ liệu & Giải thuật",
    "oop_java": "Bộ đề Lập trình hướng đối tượng (OOP / Java)",
    "database": "Bộ đề Cơ sở dữ liệu & SQL",
    "networking": "Bộ đề Mạng máy tính & Web",
}

BANK_TOPIC_MAP = {
    "python_django": "Python & Django",
    "dsa": "DSA & Thuật toán",
    "oop_java": "OOP Java",
    "database": "Cơ sở dữ liệu",
    "networking": "Web & HTTP",
}


def _get_available_banks():
    banks = dict(EXAM_BANKS)
    for c in Course.objects.filter(title__startswith="[Đề thi]").order_by("-id"):
        key = f"course_{c.id}"
        banks[key] = c.title.replace("[Đề thi]", "", 1).strip()[:90] or f"Đề thi #{c.id}"
    return banks


def _generate_30_questions(selected_bank="all", bank_label=""):
    sample_bank = [
        ("Python & Django", "Trong kiến trúc MVT của Django, thành phần nào làm việc với CSDL?", "Model (ORM)", "View", "Template", "URLconf", "A"),
        ("OOP Java", "Đặc tính nào của OOP giúp che giấu dữ liệu nội bộ của đối tượng?", "Tính kế thừa", "Tính đóng gói", "Tính đa hình", "Tính trừu tượng", "B"),
        ("DSA & Thuật toán", "Độ phức tạp thời gian trung bình của tìm kiếm nhị phân là gì?", "O(n)", "O(n log n)", "O(log n)", "O(1)", "C"),
        ("Cơ sở dữ liệu", "Khóa ngoại (Foreign Key) dùng để làm gì trong CSDL quan hệ?", "Tăng tốc độ tìm kiếm", "Đảm bảo toàn vẹn tham chiếu", "Mã hóa dữ liệu", "Tự động tạo khóa chính", "B"),
        ("Web & HTTP", "Mã trạng thái HTTP nào biểu thị yêu cầu thành công?", "404", "500", "403", "200", "D"),
    ]

    questions = []
    db_qs = QuizQuestion.objects.order_by("-id")
    if selected_bank != "all":
        db_qs = db_qs.filter(bank_key=selected_bank)

    for item in db_qs[:30]:
        q_num = len(questions) + 1
        questions.append({
            "id": q_num,
            "topic": item.topic or bank_label or "Tổng hợp",
            "text": f"[Câu {q_num}] {item.question_text}",
            "option_a": item.option_a,
            "option_b": item.option_b,
            "option_c": item.option_c,
            "option_d": item.option_d,
            "correct": item.correct_answer,
        })

    topic_filter = BANK_TOPIC_MAP.get(selected_bank)
    if topic_filter:
        pool = [row for row in sample_bank if row[0] == topic_filter] or sample_bank
        display_topic = topic_filter
    elif selected_bank.startswith("course_") and bank_label:
        pool = sample_bank
        display_topic = bank_label
    else:
        pool = sample_bank
        display_topic = None

    while len(questions) < 30:
        idx = len(questions) + 1
        raw_topic, stem, a, b, c, d, ans = pool[(idx - 1) % len(pool)]
        questions.append({
            "id": idx,
            "topic": display_topic or raw_topic,
            "text": f"[Câu {idx}] {stem}",
            "option_a": a,
            "option_b": b,
            "option_c": c,
            "option_d": d,
            "correct": ans,
        })

    return questions


@login_required(login_url="courses:login")
def take_quiz_view(request):
    banks = _get_available_banks()
    selected_bank = (request.GET.get("bank") or request.POST.get("bank") or "all").strip()
    if selected_bank not in banks:
        selected_bank = "all"

    bank_label = banks[selected_bank]
    questions = _generate_30_questions(selected_bank=selected_bank, bank_label=bank_label)
    quiz_title = f"{bank_label}"[:200] if selected_bank != "all" else "Bài thi đánh giá năng lực CNTT (30 câu)"

    if request.method == "POST":
        correct_count = 0
        topic_stats = {}

        try:
            duration_seconds = max(0, int(request.POST.get("duration_seconds", 0)))
        except (TypeError, ValueError):
            duration_seconds = 0

        for q in questions:
            topic = q["topic"]
            stat = topic_stats.setdefault(topic, {"correct": 0, "total": 0})
            stat["total"] += 1

            if request.POST.get(f"question_{q['id']}") == q["correct"]:
                correct_count += 1
                stat["correct"] += 1

        total_q = len(questions)
        score = round((correct_count / total_q) * 10, 2)

        weakest_topic = "Chưa xác định"
        if topic_stats:
            weakest_topic = min(
                topic_stats.items(),
                key=lambda item: (item[1]["correct"] / item[1]["total"]) if item[1]["total"] else 0,
            )[0][:200]

        QuizResult.objects.create(
            user=request.user,
            quiz_title=quiz_title,
            score=score,
            total_questions=total_q,
            duration_seconds=duration_seconds,
        )

        QuizAttempt.objects.create(
            user=request.user,
            subject_name=bank_label[:100],
            score=score,
            weak_topic=weakest_topic,
        )

        profile, _ = UserStudyProfile.objects.get_or_create(user=request.user)
        profile.total_score = round((profile.total_score or 0) + score, 2)
        profile.total_study_hours = round((profile.total_study_hours or 0) + (duration_seconds / 3600), 2)
        profile.save()

        messages.success(
            request,
            f"Đã lưu kết quả [{bank_label}]! Đúng {correct_count}/{total_q} câu — Điểm: {score}/10.",
        )
        return redirect("courses:study_stats")

    return render(request, "courses/take_quiz.html", {
        "course_name": quiz_title,
        "questions": questions,
        "selected_bank": selected_bank,
        "selected_bank_name": bank_label,
        "exam_banks": [{"key": k, "label": v} for k, v in banks.items()],
    })


def _export_scores_csv():
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="TueStudy_BangDiem.csv"'
    writer = csv.writer(response)
    writer.writerow(["STT", "Tài khoản", "Bài thi", "Điểm số", "Số câu", "Thời gian (giây)", "Ngày nộp"])
    for idx, r in enumerate(QuizResult.objects.select_related("user").order_by("-submitted_at"), 1):
        writer.writerow([
            idx,
            r.user.username,
            r.quiz_title,
            r.score,
            r.total_questions,
            r.duration_seconds,
            r.submitted_at.strftime("%d/%m/%Y %H:%M"),
        ])
    return response


# =====================================================================
# 3. KHÔNG GIAN SINH VIÊN & GIẢNG VIÊN (/workspace/)
# =====================================================================
@login_required(login_url="courses:login")
def role_workspace_view(request):
    is_lecturer = request.user.is_staff or request.user.is_superuser

    if request.GET.get("export") == "csv":
        if not is_lecturer:
            messages.error(request, "Bạn không có quyền xuất bảng điểm!")
            return redirect("/workspace/?role=student")
        return _export_scores_csv()

    banks = _get_available_banks()
    requested_role = request.GET.get("role", "").strip().lower()

    if requested_role == "lecturer" and not is_lecturer:
        messages.warning(request, "Tài khoản Sinh viên không có quyền truy cập Khu vực Giảng viên.")
        return redirect("/workspace/?role=student")

    if requested_role in ("student", "lecturer"):
        role = requested_role
        request.session["active_role"] = role
    else:
        session_r = request.session.get("active_role", "")
        if session_r == "student":
            role = "student"
        elif is_lecturer:
            role = "lecturer"
        else:
            role = "student"

    if request.method == "POST":
        if not is_lecturer:
            messages.error(request, "Bạn không có quyền thực hiện thao tác giảng dạy!")
            return redirect("/workspace/?role=student")

        action = request.POST.get("action", "").strip()

        if action == "create_course":
            title = request.POST.get("title", "").strip()
            description = request.POST.get("description", "").strip() or "Khóa học trên hệ thống TueStudy"
            category = request.POST.get("category", "").strip() or "Tổng hợp"
            is_exam = request.POST.get("is_exam") == "1"

            if title:
                final_title = f"[Đề thi] {title}" if is_exam and not title.startswith("[Đề thi]") else title
                Course.objects.create(
                    title=final_title[:200],
                    description=description,
                    category=category[:100],
                )
                messages.success(request, f"Đã lưu vào hệ thống: {final_title}")
            else:
                messages.error(request, "Vui lòng nhập tên khóa học hoặc đề thi!")

        elif action == "create_question":
            bank_key = request.POST.get("bank_key", "all").strip()
            topic = request.POST.get("topic", "").strip() or banks.get(bank_key, "Tổng hợp")
            q_text = request.POST.get("question_text", "").strip()
            opt_a = request.POST.get("option_a", "").strip()
            opt_b = request.POST.get("option_b", "").strip()
            opt_c = request.POST.get("option_c", "").strip()
            opt_d = request.POST.get("option_d", "").strip()
            correct = request.POST.get("correct_answer", "A").strip()

            if q_text and opt_a and opt_b and opt_c and opt_d:
                QuizQuestion.objects.create(
                    bank_key=bank_key if bank_key in banks else "all",
                    topic=topic[:120],
                    question_text=q_text,
                    option_a=opt_a[:255],
                    option_b=opt_b[:255],
                    option_c=opt_c[:255],
                    option_d=opt_d[:255],
                    correct_answer=correct if correct in ("A", "B", "C", "D") else "A",
                    created_by=request.user,
                )
                messages.success(request, "Đã thêm câu hỏi trắc nghiệm vào CSDL!")
            else:
                messages.error(request, "Vui lòng nhập đủ nội dung câu hỏi và 4 đáp án A, B, C, D!")

        elif action == "delete_question":
            qid = request.POST.get("question_id")
            if qid:
                QuizQuestion.objects.filter(id=qid).delete()
                messages.success(request, "Đã xóa câu hỏi khỏi ngân hàng đề!")

        elif action == "delete_course":
            cid = request.POST.get("course_id")
            if cid:
                Course.objects.filter(id=cid).delete()
                messages.success(request, "Đã xóa khóa học / đề thi!")

        return redirect("/workspace/?role=lecturer")

    selected_bank = request.GET.get("bank", "all").strip()
    if selected_bank not in banks:
        selected_bank = "all"

    courses = Course.objects.all().order_by("-id")
    questions_db = QuizQuestion.objects.order_by("-id")[:25]

    student_rows = []
    if is_lecturer:
        for u in User.objects.filter(is_staff=False, is_superuser=False).order_by("username"):
            u_results = QuizResult.objects.filter(user=u)
            count = u_results.count()
            total_sec = sum(r.duration_seconds or 0 for r in u_results)
            minutes = round(total_sec / 60, 1) if total_sec else count * 2
            avg_score = round(sum(r.score for r in u_results) / count, 2) if count else 0.0
            student_rows.append({
                "username": u.username,
                "is_staff": False,
                "attempts": count,
                "minutes": minutes,
                "avg_score": avg_score,
            })

    return render(request, "courses/role_workspace.html", {
        "active_role": role,
        "selected_bank": selected_bank,
        "selected_bank_name": banks[selected_bank],
        "exam_banks": [{"key": k, "label": v} for k, v in banks.items()],
        "courses": courses,
        "questions_db": questions_db,
        "student_rows": student_rows,
    })


# =====================================================================
# 4. ADMIN STUDIO CAO CẤP (/quan-tri/) — CHỈ QUẢN TRỊ VIÊN
# =====================================================================
@admin_required
def admin_studio_view(request):
    """Bảng điều khiển quản trị cấp cao dành riêng cho Admin."""
    request.session["active_role"] = "admin"
    if request.method == "POST":
        action = request.POST.get("action", "").strip()

        if action == "create_user":
            uname = request.POST.get("new_username", "").strip()
            pwd = request.POST.get("new_password", "").strip()
            make_staff = request.POST.get("make_staff") == "1"
            if uname and pwd:
                if User.objects.filter(username=uname).exists():
                    messages.error(request, f"Tài khoản '{uname}' đã tồn tại!")
                else:
                    u = User.objects.create_user(username=uname, password=pwd, is_staff=make_staff)
                    UserStudyProfile.objects.get_or_create(user=u)
                    messages.success(request, f"Đã tạo tài khoản '{uname}' thành công!")
            else:
                messages.error(request, "Vui lòng nhập tên tài khoản và mật khẩu.")

        elif action == "toggle_staff":
            uid = request.POST.get("user_id")
            target = User.objects.filter(id=uid).first()
            if target and target.id != request.user.id and not target.is_superuser:
                target.is_staff = not target.is_staff
                target.save()
                messages.success(request, f"Đã cập nhật quyền Giảng viên cho '{target.username}'.")

        elif action == "delete_result":
            rid = request.POST.get("result_id")
            if rid:
                QuizResult.objects.filter(id=rid).delete()
                messages.success(request, "Đã xóa bản ghi kết quả thi.")

        elif action == "delete_course":
            cid = request.POST.get("course_id")
            if cid:
                Course.objects.filter(id=cid).delete()
                messages.success(request, "Đã xóa khóa học/đề thi.")

        return redirect("courses:admin_studio")

    users_qs = User.objects.all().order_by("-is_superuser", "-is_staff", "username")
    all_results = QuizResult.objects.select_related("user").order_by("-submitted_at")[:30]
    all_courses = Course.objects.all().order_by("-id")

    total_users = User.objects.count()
    total_courses = Course.objects.count()
    total_questions = QuizQuestion.objects.count()
    total_results = QuizResult.objects.count()
    avg_system_score = round(sum(r.score for r in QuizResult.objects.all()) / total_results, 2) if total_results else 0.0

    return render(request, "courses/admin_studio.html", {
        "users_list": users_qs,
        "results_list": all_results,
        "courses_list": all_courses,
        "total_users": total_users,
        "total_courses": total_courses,
        "total_questions": total_questions,
        "total_results": total_results,
        "avg_system_score": avg_system_score,
    })


# =====================================================================
# 5. THỐNG KÊ & CÁC TRANG PHỤ
# =====================================================================
@login_required(login_url="courses:login")
def study_stats_view(request):
    results = QuizResult.objects.filter(user=request.user).order_by("-submitted_at")
    attempts_db = QuizAttempt.objects.filter(user=request.user).order_by("-submitted_at")
    profile, _ = UserStudyProfile.objects.get_or_create(user=request.user)

    total_attempts = results.count()
    avg_score = round(sum(r.score for r in results) / total_attempts, 2) if total_attempts else 0.0
    total_minutes = round(sum(r.duration_seconds or 0 for r in results) / 60, 1)

    return render(request, "courses/study_stats.html", {
        "results": results,
        "attempts_db": attempts_db,
        "profile": profile,
        "total_attempts": total_attempts,
        "avg_score": avg_score,
        "total_minutes": total_minutes,
    })


def book_list_view(request):
    return render(request, "courses/books.html")


def community_view(request):
    return render(request, "courses/community.html")


@login_required(login_url="courses:login")
def profile_dashboard_view(request):
    profile, _ = UserStudyProfile.objects.get_or_create(user=request.user)
    progress_list = UserProgress.objects.filter(user=request.user).order_by("-id")
    user_results = QuizResult.objects.filter(user=request.user).order_by("-submitted_at")
    total_attempts = user_results.count()
    avg_score = round(sum(r.score for r in user_results) / total_attempts, 2) if total_attempts else 0.0

    return render(request, "courses/profile.html", {
        "profile": profile,
        "progress_list": progress_list,
        "recent_results": user_results[:10],
        "total_attempts": total_attempts,
        "avg_score": avg_score,
    })


def leaderboard_view(request):
    profiles = UserStudyProfile.objects.select_related("user").order_by("-total_score")
    return render(request, "courses/leaderboard.html", {"profiles": profiles})


@login_required(login_url="courses:login")
def smart_recommendation_view(request):
    attempts = QuizAttempt.objects.filter(user=request.user).order_by("-submitted_at")
    weak_topics = [a.weak_topic for a in attempts if a.weak_topic and a.weak_topic != "Chưa xác định"]
    return render(request, "courses/recommendations.html", {
        "attempts": attempts,
        "weak_topics": weak_topics,
    })