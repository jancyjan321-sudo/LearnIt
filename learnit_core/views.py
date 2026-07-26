from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from students.models import Profile, Score, Course, Quiz, Question, Recommendation
from django.db.models import Avg
from django.utils import timezone
from collections import defaultdict


# ---------------- HOME ----------------
def home_view(request):
    return render(request, 'landing.html')


# ---------------- SIGNUP ----------------
def signup_view(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')

        if not email or not password or not role:
            return render(request, 'signup.html', {'error': 'All fields required'})

        if User.objects.filter(username=email).exists():
            return render(request, 'signup.html', {'error': 'Email already exists'})

        user = User.objects.create_user(username=email, email=email, password=password)
        user.first_name = fullname
        user.save()

        Profile.objects.create(user=user, role=role)

        login(request, user)

        if role == 'instructor':
            return redirect('instructor_dashboard')
        else:
            return redirect('student_dashboard')

    return render(request, 'signup.html')


# ---------------- LOGIN ----------------
def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=email, password=password)

        if user:
            login(request, user)

            if user.profile.role == 'instructor':
                return redirect('instructor_dashboard')
            else:
                return redirect('student_dashboard')

        return render(request, 'login.html', {'error': 'Invalid credentials'})

    return render(request, 'login.html')


# ---------------- STUDENT DASHBOARD ----------------
@login_required
def student_dashboard(request):
    courses = Course.objects.all()
    user_scores = Score.objects.filter(user=request.user)

    avg_score = user_scores.aggregate(Avg('score'))['score__avg'] or 0
    total_quiz = user_scores.count()

    # -------- GAP ANALYSIS --------
    category_performance = defaultdict(list)

    # take latest attempt per quiz
    latest_scores = {}
    for s in user_scores.order_by('-completed_at'):
        if s.quiz.id not in latest_scores:
            latest_scores[s.quiz.id] = s

    for score in latest_scores.values():
        category = score.quiz.course.category
        category_performance[category].append(score.score)

    gaps = []

    for category, scores in category_performance.items():
        avg = sum(scores) / len(scores)

        if avg < 60:
            gaps.append({
                'category': category,
                'avg_score': round(avg, 2)
            })

    # AI MESSAGE
    if gaps:
        ai_message = "AI detected weak areas. Focus on improving low-scoring subjects."
    else:
        ai_message = "Great performance! No major gaps detected."

    return render(request, 'student_dashboard.html', {
        'courses': courses,
        'avg_score': avg_score,
        'quizzes_completed': total_quiz,
        'gaps': gaps,
        'ai_message': ai_message
    })


# ---------------- INSTRUCTOR ----------------
@login_required
def instructor_dashboard(request):
    if request.user.profile.role != 'instructor':
        return redirect('student_dashboard')

    courses = Course.objects.all().prefetch_related('quizzes__questions')
    questions = Question.objects.all().order_by('-id')

    return render(request, 'instructor_dashboard.html', {
        'courses': courses,
        'all_questions': questions[:10]
    })


# ---------------- ADD COURSE ----------------
@login_required
def add_course(request):
    if request.method == 'POST':
        Course.objects.create(
            title=request.POST.get('title'),
            category=request.POST.get('category'),
            difficulty=request.POST.get('difficulty'),
            description=request.POST.get('description')
        )
        return redirect('instructor_dashboard')

    return redirect('home')


# ---------------- TAKE QUIZ (FIXED MAIN LOGIC) ----------------
@login_required
def take_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = quiz.questions.all()

    if request.method == 'POST':
        correct = 0
        total = questions.count()

        for question in questions:
            selected = request.POST.get(f"question_{question.id}")

            # DEBUG
            print("Selected:", selected, "Correct:", question.correct_answer)

            if selected and selected == question.correct_answer:
                correct += 1

        score = round((correct / total) * 100, 2) if total > 0 else 0

        # SAVE SCORE
        Score.objects.create(
            user=request.user,
            quiz=quiz,
            score=score,
            completed_at=timezone.now()
        )

        # AI recommendation
        category = quiz.course.category
        level = "basic" if score < 60 else "advanced"

        recommendations = Recommendation.objects.filter(
            category__iexact=category,
            level=level
        )

        return render(request, 'quiz_result.html', {
            'quiz': quiz,
            'score': score,
            'correct': correct,
            'total': total,
            'recommendations': recommendations
        })

    return render(request, 'take_quiz.html', {
        'quiz': quiz,
        'questions': questions
    })


# ---------------- ADD QUESTION ----------------
@login_required
def add_quiz_question(request):
    if request.method == 'POST':
        course = get_object_or_404(Course, id=request.POST.get('course_id'))

        quiz, created = Quiz.objects.get_or_create(
            course=course,
            title=request.POST.get('quiz_title')
        )

        Question.objects.create(
            quiz=quiz,
            text=request.POST.get('question_text'),
            option1=request.POST.get('opt1'),
            option2=request.POST.get('opt2'),
            option3=request.POST.get('opt3'),
            option4=request.POST.get('opt4'),
            correct_answer=request.POST.get('correct_answer')
        )

        return redirect('instructor_dashboard')

    return redirect('home')

@login_required
def delete_course(request, course_id):
    if request.user.profile.role != 'instructor':
        return redirect('student_dashboard')

    course = get_object_or_404(Course, id=course_id)
    course.delete()

    return redirect('instructor_dashboard')

@login_required
def delete_question(request, qid):
    if request.user.profile.role != 'instructor':
        return redirect('student_dashboard')

    question = get_object_or_404(Question, id=qid)
    question.delete()

    return redirect('instructor_dashboard')

@login_required
def edit_question(request, qid):
    question = get_object_or_404(Question, id=qid)

    if request.method == 'POST':
        question.text = request.POST.get('question_text')
        question.option1 = request.POST.get('opt1')
        question.option2 = request.POST.get('opt2')
        question.option3 = request.POST.get('opt3')
        question.option4 = request.POST.get('opt4')
        question.correct_answer = request.POST.get('correct_answer')

        question.save()
        return redirect('instructor_dashboard')

    return render(request, 'edit_question.html', {'question': question})


# ---------------- LOGOUT ----------------
def logout_view(request):
    logout(request)
    return redirect('home')