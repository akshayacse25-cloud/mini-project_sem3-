from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_choice, name='register_choice'),
    path('register/customer/', views.register_customer, name='register_customer'),
    path('register/vendor/', views.register_vendor, name='register_vendor'),
    path('register/tenant/', views.register_tenant_owner, name='register_tenant_owner'),
    path('dashboard/', views.dashboard_redirect, name='dashboard'),
    path('profile/', views.profile_settings, name='profile_settings'),
    path('preferences/', views.match_preferences, name='match_preferences'),
]
