from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.homepage, name='homepage'),
    path('dashboard/customer/', views.customer_dashboard, name='customer_dashboard'),
    path('dashboard/tenant/', views.tenant_dashboard, name='tenant_dashboard'),
    path('dashboard/tenant/halls/', views.tenant_halls, name='tenant_halls'),
    path('dashboard/tenant/halls/new/', views.tenant_hall_create, name='tenant_hall_create'),
    path('dashboard/tenant/halls/<int:pk>/edit/', views.tenant_hall_edit, name='tenant_hall_edit'),
    path('dashboard/tenant/halls/<int:pk>/toggle/', views.tenant_hall_toggle_status, name='tenant_hall_toggle'),
    path('dashboard/tenant/locations/', views.tenant_locations, name='tenant_locations'),

    # Admin routes
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/admin/tenants/<int:pk>/toggle/', views.admin_toggle_tenant, name='admin_toggle_tenant'),
]
