from django.db import models
from django.contrib.auth.models import User

class Exam(models.Model):
    """Đề thi trắc nghiệm / đánh giá năng lực"""
    title = models.CharField(max_length=200, verbose_name="Tiêu đề bài thi")
    description = models.TextField(blank=True, null=True, verbose_name="Mô tả")
    duration_minutes = models.IntegerField(default=30, verbose_name="Thời gian (phút)")

    def __str__(self):
        return self.title

class Question(models.Model):
    """Câu hỏi trắc nghiệm 4 đáp án"""
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions', verbose_name="Đề thi")
    text = models.TextField(verbose_name="Nội dung câu hỏi")
    option_a = models.CharField(max_length=250, verbose_name="Đáp án A")
    option_b = models.CharField(max_length=250, verbose_name="Đáp án B")
    option_c = models.CharField(max_length=250, verbose_name="Đáp án C")
    option_d = models.CharField(max_length=250, verbose_name="Đáp án D")
    correct_answer = models.CharField(max_length=1, choices=[('A','A'), ('B','B'), ('C','C'), ('D','D')], verbose_name="Đáp án đúng")

    def __str__(self):
        return f"Câu hỏi - {self.exam.title}"

class CodeExercise(models.Model):
    """Bài tập luyện code / thuật toán cơ bản"""
    title = models.CharField(max_length=200, verbose_name="Tên bài tập")
    language = models.CharField(max_length=50, default="Python", verbose_name="Ngôn ngữ")
    problem_statement = models.TextField(verbose_name="Đề bài & yêu cầu thuật toán")
    sample_code = models.TextField(blank=True, null=True, verbose_name="Mã nguồn mẫu")

    def __str__(self):
        return self.title
