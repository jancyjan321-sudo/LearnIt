# learnit_core/urls.py
from django.contrib import admin
from django.urls import path

from .views import (
    home_view, 
    signup_view, 
    login_view, 
    student_dashboard, 
    logout_view, 
    instructor_dashboard, 
    add_course,
    take_quiz,
    add_quiz_question,
    delete_course,
    delete_question,
    edit_question,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('signup/', signup_view, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),

    path('dashboard/', student_dashboard, name='student_dashboard'),
    path('console/', instructor_dashboard, name='instructor_dashboard'),

    path('add-course/', add_course, name='add_course'), 
    path('quiz/<int:quiz_id>/', take_quiz, name='take_quiz'),  

    path('add-quiz-question/', add_quiz_question, name='add_quiz_question'),

    path('delete-course/<int:course_id>/', delete_course, name='delete_course'),
    path('delete-question/<int:qid>/', delete_question, name='delete_question'),
    path('edit-question/<int:qid>/', edit_question, name='edit_question'),
]