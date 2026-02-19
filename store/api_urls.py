from django.urls import path
from rest_framework import routers
from . import serializers, views as store_views
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(['GET'])
def products_api(request):
    qs = store_views.Product.objects.all() if hasattr(store_views, 'Product') else []
    # fallback to serializer directly from models
    from .models import Product
    serializer = serializers.ProductSerializer(Product.objects.all(), many=True)
    return Response(serializer.data)

urlpatterns = [
    path('products/', products_api, name='api_products'),
]
