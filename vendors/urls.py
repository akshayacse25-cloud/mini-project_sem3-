from django.urls import path
from . import views

app_name = 'vendors'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('services/', views.my_services, name='my_services'),
    path('services/new/', views.package_create, name='package_create'),
    path('services/<int:pk>/edit/', views.package_edit, name='package_edit'),
    path('services/<int:pk>/toggle/', views.package_toggle, name='package_toggle'),
    path('enquiries/', views.enquiries, name='enquiries'),
    path('enquiries/<int:pk>/', views.enquiry_detail, name='enquiry_detail'),

    # Customer enquiry workflow
    path('enquire/submit/', views.submit_enquiry, name='submit_enquiry'),
    path('my-enquiries/', views.customer_enquiries, name='customer_enquiries'),
    path('quotation/<int:pk>/respond/', views.respond_quotation, name='respond_quotation'),
]
