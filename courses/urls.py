from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    # 1. CÁC TRANG NỘI DUNG & HỌC TẬP CHÍNH
    path('', views.home_view, name='home'),
    path('courses/', views.course_list_view, name='course_list'),
    path('books/', views.book_list_view, name='book_list'),
    path('community/', views.community_view, name='community'),
    path('profile/', views.profile_dashboard_view, name='profile'),
    path('workspace/', views.role_workspace_view, name='role_workspace'),

    # 2. XÁC THỰC TÀI KHOẢN
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    # 3. THI TRẮC NGHIỆM, THỐNG KÊ, GỢI Ý & ADMIN STUDIO
    path('quiz/', views.take_quiz_view, name='take_quiz'),
    path('quiz/', views.take_quiz_view, name='quiz'),
    path('study-stats/', views.study_stats_view, name='study_stats'),
    path('leaderboard/', views.leaderboard_view, name='leaderboard'),
    path('recommendations/', views.smart_recommendation_view, name='recommendations'),
    path('quan-tri/', views.admin_studio_view, name='admin_studio'),
]