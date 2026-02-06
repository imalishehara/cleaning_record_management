from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)

            # ✅ Check superuser (Superadmin)
            if user.is_superuser:
                return redirect('/admin/')  # Django's admin interface

            # ✅ Custom role-based routing
            if hasattr(user, 'role'):
                if user.role == 'admin':
                    return redirect('admin_module:dashboard')  # System admin dashboard
                elif user.role == 'ma':
                    return redirect('MA:dashboard')

            # ✅ Default fallback (if no role)
            return redirect('user_management:login')

        else:
            return render(request, 'user_management/login.html', {'error': 'Invalid credentials'})

    return render(request, 'user_management/login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out successfully. Thank you!')
    return redirect('user_management:login')
