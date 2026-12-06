from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    path('book/<int:hall_pk>/', views.book_hall, name='book'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('<int:pk>/', views.booking_detail, name='detail'),
    path('<int:pk>/cancel/', views.cancel_booking, name='cancel'),

    # Event Cart & Demo Checkout & Invoice
    path('cart/', views.cart_view, name='cart'),
    path('cart/add-vendor/<int:enquiry_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/set-hall/<int:booking_id>/', views.set_cart_booking, name='set_cart_booking'),
    path('checkout/', views.checkout, name='checkout'),
    path('checkout/pay/', views.payment_success, name='payment_success'),
    path('invoice/<int:pk>/', views.invoice_view, name='invoice'),

    # Tenant Management Views
    path('manage/', views.tenant_booking_list, name='tenant_bookings'),
    path('manage/<int:pk>/approve/', views.approve_booking, name='approve_booking'),
    path('manage/<int:pk>/reject/', views.reject_booking, name='reject_booking'),
]
