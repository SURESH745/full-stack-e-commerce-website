from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('success/', views.success, name='checkout_success'),
    path('', views.order_history, name='orders'),
]
