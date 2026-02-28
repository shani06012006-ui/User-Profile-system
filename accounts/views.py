from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User  
from django.http import HttpResponse  
from django.contrib.auth.decorators import user_passes_test 
from .forms import UserRegisterForm, UserUpdateForm, ProfileUpdateForm
from .models import Profile

def get_user_profile(user):
    """Helper function to get or create user profile"""
    try:
        return user.profile
    except Profile.DoesNotExist:
        return Profile.objects.create(user=user)

def home(request):
    return render(request, 'accounts/home.html')

def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
        
            user = form.save()
            
            Profile.objects.get_or_create(user=user)
            
            username = form.cleaned_data.get('username')
            raw_password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=raw_password)
            login(request, user)
            
            messages.success(request, f'Account created for {username}!')
            return redirect('profile')
    else:
        form = UserRegisterForm()
    
    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                
                get_user_profile(user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('profile')
    else:
        form = AuthenticationForm()
    
    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')

@login_required
def profile(request):
    profile = get_user_profile(request.user)
    return render(request, 'accounts/profile.html', {'profile': profile})

@login_required
def edit_profile(request):

    profile = get_user_profile(request.user)
    
    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)
        
        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, 'Your profile has been updated!')
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=profile)
    
    context = {
        'u_form': u_form,
        'p_form': p_form
    }
    
    return render(request, 'accounts/edit_profile.html', context)

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user) 
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'accounts/change_password.html', {'form': form})

@user_passes_test(lambda u: u.is_superuser)
def fix_profiles_now(request):
    """Create missing profiles for all users"""
    created_count = 0
    existing_count = 0
    errors = []
    
    for user in User.objects.all():
        try:
            profile, created = Profile.objects.get_or_create(user=user)
            if created:
                created_count += 1
            else:
                existing_count += 1
        except Exception as e:
            errors.append(f"Error with user {user.username}: {str(e)}")
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Profile Fix Results</title>
        <style>
            body {{ font-family: Arial; padding: 20px; }}
            .success {{ color: green; }}
            .error {{ color: red; }}
            .box {{ 
                border: 1px solid #ddd; 
                padding: 15px; 
                margin: 10px 0;
                border-radius: 5px;
            }}
        </style>
    </head>
    <body>
        <h1>Profile Fix Results</h1>
        <div class="box">
            <p class="success"> New profiles created: {created_count}</p>
            <p> Existing profiles: {existing_count}</p>
            <p> Total users processed: {created_count + existing_count}</p>
        </div>
    """
    
    if errors:
        html += "<div class='box'><h3>Errors:</h3>"
        for error in errors:
            html += f"<p class='error'>{error}</p>"
        html += "</div>"
    
    html += """
        <div class="box">
            <p><a href="/profile/">Go to Profile</a> | <a href="/admin/">Go to Admin</a></p>
        </div>
    </body>
    </html>
    """
    
    return HttpResponse(html)