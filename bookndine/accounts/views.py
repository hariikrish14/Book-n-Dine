from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth.decorators import login_required,user_passes_test
from django.conf import settings
from django.contrib.auth import authenticate, login,logout
from django.contrib import messages
from django.db import IntegrityError
from .models import User
import re



# ✅ Common Validation Patterns
password_pattern = r"^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
username_pattern = r"^[A-Za-z0-9_]{4,15}$"
email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
phone_pattern = r"^[6-9]\d{9}$"
name_pattern = r"^[A-Za-z]+$"


# ✅ Customer Registration
def user_register(request):
    if request.method == "POST":
        firstname=request.POST.get("firstname")
        lastname=request.POST.get("lastname")
        username = request.POST.get("username").strip()
        email = request.POST.get("email").strip()
        phone_number = request.POST.get("phone_number").strip()
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if not all([username, email, phone_number, password1, password2]):
            messages.error(request, "All fields are required!")
            return redirect('user_register')

        if not re.fullmatch(username_pattern, username):
            messages.error(request, "Username must be 4-15 characters (letters, numbers, underscore only).")
            return redirect('user_register')

        if not re.match(email_pattern, email):
            messages.error(request, "Invalid email format!")
            return redirect('user_register')

        if not re.fullmatch(phone_pattern, phone_number):
            messages.error(request, "Phone number must be 10 digits and start with 6-9.")
            return redirect('user_register')

        if password1 != password2:
            messages.error(request, "Passwords do not match!")
            return redirect('user_register')

        if not re.match(password_pattern, password1):
            messages.error(request, "Password must contain uppercase, lowercase, number & symbol (min 8 chars).")
            return redirect('user_register')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken!")
            return redirect('user_register')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered!")
            return redirect('user_register')

        try:
            User.objects.create_user(
                firstname=firstname,
                lastname=lastname,
                username=username,
                email=email,
                phone_number=phone_number,
                role="customer",
                password=password1
            )
            messages.success(request, "Account created successfully! Please login.")
            return redirect('login')
        except IntegrityError:
            messages.error(request, "Registration failed, try again.")
            return redirect('user_register')

    return render(request, 'accounts/user_register.html')



def owner_register(request):
    if request.method == "POST":
        first_name = request.POST.get("first_name").strip()
        last_name = request.POST.get("last_name").strip()
        username = request.POST.get("username").strip()
        email = request.POST.get("email").strip()
        phone_number = request.POST.get("phone_number").strip()
        licence_num = request.POST.get("license_number").strip()
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        # ✅ Check required fields
        if not all([first_name, last_name, username, email, phone_number, licence_num, password1, password2]):
            messages.error(request, "All fields are required!")
            return redirect('owner_register')

        # ✅ Name Validation
        if not re.fullmatch(name_pattern, first_name) or not re.fullmatch(name_pattern, last_name):
            messages.error(request, "Name should contain only alphabets.")
            return redirect('owner_register')

        # ✅ Username Validation
        if not re.fullmatch(username_pattern, username):
            messages.error(request, "Username must be 4-15 characters (letters, numbers, underscores).")
            return redirect('owner_register')

        # ✅ Email Validation
        if not re.fullmatch(email_pattern, email):
            messages.error(request, "Invalid email format!")
            return redirect('owner_register')

        # ✅ Phone Validation
        if not re.fullmatch(phone_pattern, phone_number):
            messages.error(request, "Phone number must be 10 digits and start with 6-9.")
            return redirect('owner_register')

        # ✅ Password Validation
        if password1 != password2:
            messages.error(request, "Passwords do not match!")
            return redirect('owner_register')

        if not re.fullmatch(password_pattern, password1):
            messages.error(request, "Password must contain uppercase, lowercase, number & symbol (min 8 chars).")
            return redirect('owner_register')

        # ✅ Licence Number Validation (FSSAI Standard)
        if not re.fullmatch(r"^1\d{13}$", licence_num):
            messages.error(request, "Invalid FSSAI Licence Number! It must be 14 digits and start with 1.")
            return redirect('owner_register')

        # ✅ Unique Checks
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken!")
            return redirect('owner_register')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered!")
            return redirect('owner_register')

        try:
            User.objects.create_user(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                phone_number=phone_number,
                licence_num=licence_num,
                role="restaurant_owner",
                password=password1,
                is_active=False
            )
            messages.success(request, "Registration submitted! Wait for admin approval.")
            return redirect('login')

        except IntegrityError:
            messages.error(request, "Registration failed, try again.")
            return redirect('owner_register')

    return render(request, 'accounts/owner_register.html')

# ✅ Login Validation
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username").strip()
        password = request.POST.get("password")

        if not username or not password:
            messages.error(request, "All fields are required!")
            return redirect('login')

        if not re.match(username_pattern, username):
            messages.error(request, "Invalid username format!")
            return redirect('login')

        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)

            if user.role == "admin":
                return redirect('admin_dashboard')
            elif user.role == "customer":
                return redirect('user_homepage')
            elif user.role == "restaurant_owner":
                if user.is_active:
                    return redirect('owner_dashboard')
                messages.warning(request, "Awaiting admin approval.")
                return redirect('login')

        messages.error(request, "Invalid username or password.")
        return redirect('login')

    return render(request, 'accounts/login.html')

def intro(request):
    return render(request, 'accounts/intro.html')

def intro_complete(request):
    return redirect('user_register')

def user_logout(request):
    
    logout(request)  
    messages.success(request, "You have been logged out successfully.")
    return redirect('login')
