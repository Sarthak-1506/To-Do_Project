import random
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.db.models import Q
from django.http import Http404

from .models import Todo, Profile
from .forms import (
    RegisterForm, LoginForm, UserUpdateForm, 
    ProfileUpdateForm, TodoForm
)

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'todo_app/home.html')

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
        
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            messages.success(request, "Registration successful! You can now log in.")
            return redirect('login')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = RegisterForm()
    return render(request, 'todo_app/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
        
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username_or_email = form.cleaned_data['username']
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data['remember_me']
            
            # Allow logging in with email as well
            user = None
            if '@' in username_or_email:
                try:
                    user_obj = User.objects.get(email=username_or_email)
                    user = authenticate(username=user_obj.username, password=password)
                except User.DoesNotExist:
                    pass
            
            if user is None:
                user = authenticate(username=username_or_email, password=password)
                
            if user is not None:
                login(request, user)
                if remember_me:
                    request.session.set_expiry(1209600) # 2 weeks
                else:
                    request.session.set_expiry(0) # on browser close
                messages.success(request, f"Welcome back, {user.username}!")
                return redirect('dashboard')
            else:
                messages.error(request, "Invalid username/email or password.")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = LoginForm()
    return render(request, 'todo_app/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('home')

def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            otp = f"{random.randint(100000, 999999)}"
            profile = user.profile
            profile.otp = otp
            profile.otp_created_at = timezone.now()
            profile.save()
            
            # Send OTP via console email
            send_mail(
                subject='Password Reset OTP Code',
                message=f'Hello {user.username},\n\nYour 6-digit OTP code for password reset is: {otp}\nIt is valid for 10 minutes.\n\nBest regards,\nTo-Do Management System Team',
                from_email='noreply@todoapp.com',
                recipient_list=[email],
                fail_silently=False,
            )
            
            request.session['reset_user_id'] = user.id
            messages.success(request, f"An OTP code has been sent to {email}. Check your email (or terminal console).")
            return redirect('verify_otp')
        except User.DoesNotExist:
            messages.error(request, "No registered user found with that email address.")
            
    return render(request, 'todo_app/forgot_password.html')

def verify_otp(request):
    user_id = request.session.get('reset_user_id')
    if not user_id:
        messages.error(request, "Session expired or invalid. Please request OTP again.")
        return redirect('forgot_password')
        
    if request.method == 'POST':
        otp_entered = request.POST.get('otp')
        user = get_object_or_404(User, id=user_id)
        profile = user.profile
        
        # Check OTP and validity (10 minutes)
        if profile.otp == otp_entered and profile.otp_created_at:
            time_difference = timezone.now() - profile.otp_created_at
            if time_difference.total_seconds() < 600:
                request.session['otp_verified'] = True
                messages.success(request, "OTP verified! Please choose a new password.")
                return redirect('reset_password')
            else:
                messages.error(request, "This OTP has expired. Please request a new one.")
        else:
            messages.error(request, "Invalid OTP code. Please check and try again.")
            
    return render(request, 'todo_app/verify_otp.html')

def reset_password(request):
    user_id = request.session.get('reset_user_id')
    otp_verified = request.session.get('otp_verified')
    
    if not user_id or not otp_verified:
        messages.error(request, "Access denied. Please start the password reset flow again.")
        return redirect('forgot_password')
        
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if len(password) < 8:
            messages.error(request, "Password must be at least 8 characters long.")
        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")
        else:
            user.set_password(password)
            user.save()
            
            # Clear OTP fields from profile
            profile = user.profile
            profile.otp = None
            profile.otp_created_at = None
            profile.save()
            
            # Clear session keys
            del request.session['reset_user_id']
            del request.session['otp_verified']
            
            messages.success(request, "Your password has been reset successfully! You can now log in.")
            return redirect('login')
            
    return render(request, 'todo_app/reset_password.html')

@login_required
def dashboard(request):
    today = timezone.localdate()
    all_user_todos = Todo.objects.filter(user=request.user)
    
    # Calculate stats before filtering
    total_tasks = all_user_todos.count()
    completed_tasks = all_user_todos.filter(status='Completed').count()
    pending_tasks = all_user_todos.filter(status='Pending').count()
    overdue_tasks = all_user_todos.filter(status='Pending', due_date__lt=today).count()
    today_tasks = all_user_todos.filter(due_date=today).count()
    
    completion_rate = 0
    if total_tasks > 0:
        completion_rate = round((completed_tasks / total_tasks) * 100)
        
    # Search and Filter
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', 'All')
    priority_filter = request.GET.get('priority', 'All')
    
    filtered_todos = all_user_todos
    
    if search_query:
        filtered_todos = filtered_todos.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )
        
    if status_filter != 'All':
        filtered_todos = filtered_todos.filter(status=status_filter)
        
    if priority_filter != 'All':
        filtered_todos = filtered_todos.filter(priority=priority_filter)
        
    # Order by status pending first, then by due date ascending
    filtered_todos = filtered_todos.order_index = filtered_todos.order_by('-created_at')
    
    # Pagination
    paginator = Paginator(filtered_todos, 6) # 6 tasks per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'todos': page_obj,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'pending_tasks': pending_tasks,
        'overdue_tasks': overdue_tasks,
        'today_tasks': today_tasks,
        'completion_rate': completion_rate,
        'search_query': search_query,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'today': today,
    }
    return render(request, 'todo_app/dashboard.html', context)

@login_required
def profile(request):
    user = request.user
    profile_obj = user.profile
    
    if request.method == 'POST':
        # Check if updating profile details or password
        action = request.POST.get('action')
        if action == 'update_profile':
            u_form = UserUpdateForm(request.POST, instance=user)
            p_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile_obj)
            
            if u_form.is_valid() and p_form.is_valid():
                u_form.save()
                p_form.save()
                messages.success(request, "Your profile has been updated successfully!")
                return redirect('profile')
            else:
                messages.error(request, "Failed to update profile. Please check the errors.")
        elif action == 'change_password':
            old_password = request.POST.get('old_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')
            
            if not user.check_password(old_password):
                messages.error(request, "Your current password was entered incorrectly.")
            elif len(new_password) < 8:
                messages.error(request, "The new password must be at least 8 characters long.")
            elif new_password != confirm_password:
                messages.error(request, "The passwords do not match.")
            else:
                user.set_password(new_password)
                user.save()
                login(request, user) # keep user logged in
                messages.success(request, "Your password has been changed successfully!")
                return redirect('profile')
    
    # If GET, initialize forms
    u_form = UserUpdateForm(instance=user)
    p_form = ProfileUpdateForm(instance=profile_obj)
    
    context = {
        'u_form': u_form,
        'p_form': p_form,
    }
    return render(request, 'todo_app/profile.html', context)

@login_required
def add_task(request):
    if request.method == 'POST':
        form = TodoForm(request.POST)
        if form.is_valid():
            todo = form.save(commit=False)
            todo.user = request.user
            todo.save()
            messages.success(request, "Task created successfully!")
            return redirect('dashboard')
        else:
            messages.error(request, "Failed to create task. Check the errors.")
    else:
        form = TodoForm()
    return render(request, 'todo_app/add_task.html', {'form': form})

@login_required
def edit_task(request, task_id):
    todo = get_object_or_404(Todo, id=task_id)
    if todo.user != request.user:
        raise Http404("You do not have permission to edit this task.")
        
    if request.method == 'POST':
        form = TodoForm(request.POST, instance=todo)
        if form.is_valid():
            form.save()
            messages.success(request, "Task updated successfully!")
            return redirect('dashboard')
        else:
            messages.error(request, "Failed to update task. Check the errors.")
    else:
        form = TodoForm(instance=todo)
    return render(request, 'todo_app/edit_task.html', {'form': form, 'todo': todo})

@login_required
def delete_task(request, task_id):
    todo = get_object_or_404(Todo, id=task_id)
    if todo.user != request.user:
        raise Http404("You do not have permission to delete this task.")
        
    todo.delete()
    messages.success(request, "Task deleted successfully.")
    return redirect('dashboard')

@login_required
def complete_task(request, task_id):
    todo = get_object_or_404(Todo, id=task_id)
    if todo.user != request.user:
        raise Http404("You do not have permission to modify this task.")
        
    todo.status = 'Completed'
    todo.save()
    messages.success(request, f"Task '{todo.title}' marked as completed.")
    return redirect('dashboard')

@login_required
def pending_task(request, task_id):
    todo = get_object_or_404(Todo, id=task_id)
    if todo.user != request.user:
        raise Http404("You do not have permission to modify this task.")
        
    todo.status = 'Pending'
    todo.save()
    messages.success(request, f"Task '{todo.title}' marked as pending.")
    return redirect('dashboard')
