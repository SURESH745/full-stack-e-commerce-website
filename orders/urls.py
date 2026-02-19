from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('success/', views.success, name='checkout_success'),
    path('webhook/', views.stripe_webhook, name='stripe-webhook'),
    path('', views.order_history, name='orders'),
]
