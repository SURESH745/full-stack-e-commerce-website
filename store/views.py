from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from .models import Product, Category
from .serializers import ProductSerializer


def home(request):
    featured = Product.objects.all().order_by('-rating')[:8]
    categories = Category.objects.all()
    return render(request, 'store/home.html', {'featured': featured, 'categories': categories})


def product_list(request):
    qs = Product.objects.all().order_by('-created_at')
    category = request.GET.get('category')
    q = request.GET.get('q')
    if category:
        qs = qs.filter(category__slug=category)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    paginator = Paginator(qs, 12)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    categories = Category.objects.all()
    return render(request, 'store/product_list.html', {'products': products, 'categories': categories})


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    return render(request, 'store/product_detail.html', {'product': product})


def search(request):
    q = request.GET.get('q', '')
    results = Product.objects.filter(Q(name__icontains=q) | Q(description__icontains=q))
    return render(request, 'store/search_results.html', {'results': results, 'query': q})


def search_api(request):
    # AJAX search endpoint: returns JSON filtered products
    # Query params: q (name/description), category, price_min, price_max
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')
    
    qs = Product.objects.all()
    
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        qs = qs.filter(category__slug=category)
    if price_min:
        try:
            qs = qs.filter(price__gte=float(price_min))
        except ValueError:
            pass
    if price_max:
        try:
            qs = qs.filter(price__lte=float(price_max))
        except ValueError:
            pass
    
    qs = qs.order_by('-created_at')[:50]  # limit to 50 results
    serializer = ProductSerializer(qs, many=True)
    return JsonResponse({'results': serializer.data})
