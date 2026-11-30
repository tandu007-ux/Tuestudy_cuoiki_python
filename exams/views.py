from django.shortcuts import render, get_object_or_404
from .models import Exam

def exam_list_view(request):
    """Hiển thị danh sách đề thi và bài tập code"""
    exams = Exam.objects.all()
    return render(request, 'exams/exam_list.html', {'exams': exams})
