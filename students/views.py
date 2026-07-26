from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

def dashboard_redirect(request):
    # Get the profile of the logged-in user
    try:
        profile = request.user.profile
        if profile.role == 'instructor':
            return redirect('instructor_dashboard')
        else:
            return redirect('student_dashboard')
    except Profile.DoesNotExist:
        return redirect('home')
    
@login_required
def student_dashboard(request):
    # Ensure only students can access this
    if request.user.profile.role != 'student':
        return redirect('home')
        
    return render(request, 'student_dashboard.html')
