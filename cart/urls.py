from django.urls import path
from . import views

urlpatterns = [
    path('', views.cart_view, name='cart'),
    path('add/<int:id>/', views.add_to_cart, name='cart_add'),
    path('update/<int:id>/', views.update_cart, name='cart_update'),
    path('remove/<int:id>/', views.remove_from_cart, name='cart_remove'),
]
