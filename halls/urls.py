from django.urls import path
from . import views

app_name = 'halls'

urlpatterns = [
    path('', views.hall_list, name='list'),
    path('<int:pk>/', views.hall_detail, name='detail'),
    path('compare/', views.hall_compare, name='compare'),
    path('<int:pk>/save/', views.save_hall, name='save'),
    path('saved/', views.saved_halls, name='saved'),
    path('<int:pk>/review/', views.submit_review, name='submit_review'),
    path('review/<int:review_pk>/edit/', views.edit_review, name='edit_review'),
]
