from django.contrib import admin
from .models import (
    Course,
    QuizQuestion,
    UserProgress,
    QuizResult,
    UserStudyProfile,
    QuizAttempt,
)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Quản lý danh sách khóa học và đề thi trên trang Admin."""
    list_display = ("id", "title", "category", "created_at")
    list_filter = ("category", "created_at")
    search_fields = ("title", "description", "category")


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    """Quản lý ngân hàng câu hỏi trắc nghiệm theo bộ đề môn."""
    list_display = ("id", "bank_key", "topic", "question_text", "correct_answer", "created_by", "created_at")
    list_filter = ("bank_key", "correct_answer")
    search_fields = ("question_text", "topic", "bank_key")


@admin.register(QuizResult)
class QuizResultAdmin(admin.ModelAdmin):
    """Quản lý điểm thi và thời gian làm bài (giây) của sinh viên."""
    list_display = ("id", "user", "quiz_title", "score", "total_questions", "duration_seconds", "submitted_at")
    list_filter = ("user", "submitted_at")


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    """Quản lý lịch sử làm bài và chuyên đề yếu cần cải thiện."""
    list_display = ("id", "user", "subject_name", "score", "weak_topic", "submitted_at")
    list_filter = ("subject_name", "submitted_at")


@admin.register(UserStudyProfile)
class UserStudyProfileAdmin(admin.ModelAdmin):
    """Quản lý hồ sơ học tập, giờ học, điểm tích lũy và chuỗi ngày học."""
    list_display = ("user", "total_study_hours", "total_score", "streak_days")


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    """Quản lý tiến độ hoàn thành khóa học của từng sinh viên."""
    list_display = ("user", "course", "progress_percent", "is_completed")
    list_filter = ("is_completed",)