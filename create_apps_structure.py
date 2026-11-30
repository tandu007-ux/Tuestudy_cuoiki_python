import os

# Định nghĩa nội dung chi tiết cho từng file nhỏ trong các app
files_map = {
    # --- APP COURSES ---
    "courses/models.py": '''from django.db import models

class CourseCategoryGroup(models.Model):
    """Quản lý 3 nhóm môn học chính (Toán, CNTT, Tiếng Anh)"""
    name = models.CharField(max_length=200, verbose_name="Tên nhóm môn học")
    description = models.TextField(blank=True, null=True, verbose_name="Mô tả mục tiêu")
    order = models.IntegerField(default=0, verbose_name="Thứ tự")

    def __str__(self):
        return self.name

class CourseItem(models.Model):
    """Chi tiết các môn học thuộc từng nhóm"""
    group = models.ForeignKey(CourseCategoryGroup, on_delete=models.CASCADE, related_name='courses', verbose_name="Nhóm")
    title = models.CharField(max_length=200, verbose_name="Tên môn học")
    slug = models.SlugField(unique=True, verbose_name="Slug URL")
    summary = models.TextField(blank=True, null=True, verbose_name="Tóm tắt mục tiêu")
    icon_class = models.CharField(max_length=50, default='bi-code-slash', verbose_name="Icon")

    def __str__(self):
        return self.title

class SampleBook(models.Model):
    """Tính năng đọc sách mẫu / tài liệu"""
    title = models.CharField(max_length=250, verbose_name="Tiêu đề sách")
    author = models.CharField(max_length=150, blank=True, null=True, verbose_name="Tác giả")
    pdf_file = models.FileField(upload_to='books/', blank=True, null=True, verbose_name="File PDF")
    external_link = models.URLField(blank=True, null=True, verbose_name="Link online")

    def __str__(self):
        return self.title

class StudentNote(models.Model):
    """Ghi chú nhanh / Canvas cá nhân"""
    title = models.CharField(max_length=200, verbose_name="Tiêu đề")
    content = models.TextField(verbose_name="Nội dung ghi chú")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Cập nhật")

    def __str__(self):
        return self.title
''',

    "courses/views.py": '''from django.shortcuts import render
from .models import CourseCategoryGroup, SampleBook

def home_view(request):
    """Trang chủ hiển thị mục tiêu, 3 nhóm môn và link cộng đồng"""
    groups = CourseCategoryGroup.objects.prefetch_related('courses').order_by('order')
    books = SampleBook.objects.all()[:5]
    
    social_links = {
        'github': 'https://github.com/',
        'discord': 'https://discord.com/',
        'facebook': 'https://facebook.com/',
        'tiktok': 'https://tiktok.com/',
        'instagram': 'https://instagram.com/'
    }
    
    context = {
        'groups': groups,
        'books': books,
        'social_links': social_links,
    }
    return render(request, 'courses/home.html', context)
''',

    "courses/urls.py": '''from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    path('', views.home_view, name='home'),
]
''',

    # --- APP EXAMS ---
    "exams/models.py": '''from django.db import models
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
''',

    "exams/views.py": '''from django.shortcuts import render, get_object_or_404
from .models import Exam

def exam_list_view(request):
    """Hiển thị danh sách đề thi và bài tập code"""
    exams = Exam.objects.all()
    return render(request, 'exams/exam_list.html', {'exams': exams})
''',

    "exams/urls.py": '''from django.urls import path
from . import views

app_name = 'exams'

urlpatterns = [
    path('', views.exam_list_view, name='exam_list'),
]
'''
}

# Tiến hành tạo thư mục và ghi file tự động
for path, content in files_map.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"-> Đã tạo thành công: {path}")

print("\nHOÀN TẤT! Đã thiết lập xong tất cả các file chức năng nhỏ bên trong.")