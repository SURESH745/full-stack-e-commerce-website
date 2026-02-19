from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from .models import Cart, CartItem
from store.models import Product


def _get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key)
    return cart


def cart_view(request):
    cart = _get_cart(request)
    return render(request, 'cart/cart.html', {'cart': cart})


def add_to_cart(request, id):
    product = get_object_or_404(Product, pk=id)
    cart = _get_cart(request)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        item.quantity += 1
        item.save()
    return JsonResponse({'success': True, 'cart_total': cart.total()})


def update_cart(request, id):
    if request.method == 'POST':
        qty = int(request.POST.get('quantity', 1))
        cart = _get_cart(request)
        try:
            item = CartItem.objects.get(pk=id, cart=cart)
            if qty <= 0:
                item.delete()
            else:
                item.quantity = qty
                item.save()
            return JsonResponse({'success': True, 'cart_total': cart.total()})
        except CartItem.DoesNotExist:
            return JsonResponse({'success': False}, status=404)
    return JsonResponse({'success': False}, status=400)


def remove_from_cart(request, id):
    cart = _get_cart(request)
    try:
        item = CartItem.objects.get(pk=id, cart=cart)
        item.delete()
        return JsonResponse({'success': True, 'cart_total': cart.total()})
    except CartItem.DoesNotExist:
        return JsonResponse({'success': False}, status=404)
