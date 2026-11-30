from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('courses.urls')),       # Định tuyến trang chủ về app courses
    path('exams/', include('exams.urls')),   # Định tuyến và đăng ký namespace 'exams'
]