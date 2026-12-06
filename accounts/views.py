from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.contrib import messages

from .forms import (
    LoginForm,
    CustomerRegistrationForm,
    VendorRegistrationForm,
    TenantOwnerRegistrationForm,
    ProfileUpdateForm,
    CustomerPreferenceForm,
)
from .models import Profile, CustomerPreference


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    next_url = request.GET.get('next', '')
    form = LoginForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        raw_username = form.cleaned_data['username'].strip()
        password = form.cleaned_data['password']

        # Allow logging in via email or username
        user_obj = None
        if '@' in raw_username:
            user_obj = User.objects.filter(email__iexact=raw_username).first()
        if not user_obj:
            user_obj = User.objects.filter(username__iexact=raw_username).first()

        username_to_auth = user_obj.username if user_obj else raw_username
        user = authenticate(request, username=username_to_auth, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            if next_url:
                return redirect(next_url)
            return redirect('accounts:dashboard')
        else:
            messages.error(request, "Invalid email/username or password. Please try again.")

    return render(request, 'accounts/login.html', {
        'form': form,
        'next': next_url,
    })


def logout_view(request):
    logout(request)
    messages.info(request, "You have been safely signed out.")
    return redirect('core:homepage')


def register_choice(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    next_url = request.GET.get('next', '')
    return render(request, 'accounts/register_choice.html', {'next': next_url})


def register_customer(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    next_url = request.GET.get('next', '')
    form = CustomerRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to Community Hall Booking App, {user.first_name}! Your customer account is ready.")
        if next_url:
            return redirect(next_url)
        return redirect('core:customer_dashboard')

    return render(request, 'accounts/register_customer.html', {
        'form': form,
        'next': next_url,
    })


def register_vendor(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = VendorRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome, {user.first_name}! Your vendor profile is live.")
        return redirect('accounts:dashboard')

    return render(request, 'accounts/register_vendor.html', {'form': form})


def register_tenant_owner(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = TenantOwnerRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Congratulations {user.first_name}! Your venue organisation is created.")
        return redirect('accounts:dashboard')

    return render(request, 'accounts/register_tenant.html', {'form': form})


@login_required
def dashboard_redirect(request):
    role = getattr(request.user.profile, 'role', 'customer')
    if role == 'admin':
        return redirect('core:admin_dashboard')
    elif role in ['tenant_owner', 'tenant_manager']:
        return redirect('core:tenant_dashboard')
    elif role == 'vendor':
        return redirect('vendors:dashboard')
    else:
        return redirect('core:customer_dashboard')


@login_required
def profile_settings(request):
    profile = request.user.profile
    form = ProfileUpdateForm(instance=profile, initial={
        'first_name': request.user.first_name,
        'last_name': request.user.last_name,
        'email': request.user.email,
    })
    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_profile':
            form = ProfileUpdateForm(request.POST, instance=profile)
            if form.is_valid():
                form.save()
                request.user.first_name = form.cleaned_data['first_name']
                request.user.last_name = form.cleaned_data['last_name']
                request.user.email = form.cleaned_data['email']
                request.user.save()
                messages.success(request, "Your profile details have been successfully updated.")
                return redirect('accounts:profile_settings')
        elif action == 'change_password':
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Your password was successfully updated!")
                return redirect('accounts:profile_settings')
            else:
                messages.error(request, "Please correct the error below.")

    return render(request, 'accounts/profile_settings.html', {
        'form': form,
        'password_form': password_form,
        'user': request.user,
        'profile': profile,
    })


@login_required
def match_preferences(request):
    if request.user.profile.role != 'customer':
        messages.warning(request, "Preferences configuration is tailored for customers.")
        return redirect('accounts:dashboard')

    pref, _ = CustomerPreference.objects.get_or_create(customer=request.user)
    form = CustomerPreferenceForm(request.POST or None, instance=pref)

    if request.method == 'POST' and form.is_valid():
        pref = form.save(commit=False)
        pref.customer = request.user
        pref.save()
        messages.success(request, "Your matching weights and preferences have been updated.")
        return redirect('accounts:match_preferences')

    return render(request, 'accounts/match_preferences.html', {
        'form': form,
        'pref': pref,
    })
