from django.shortcuts import render, redirect
from django.conf import settings
from cart.models import Cart, CartItem
from .models import Order, OrderItem
import stripe

stripe.api_key = settings.STRIPE_SECRET_KEY


def checkout(request):
    cart = None
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
    else:
        session_key = request.session.session_key
        cart = Cart.objects.filter(session_key=session_key).first()

    if request.method == 'POST':
        # Create order
        total = cart.total() if cart else 0
        order = Order.objects.create(user=request.user if request.user.is_authenticated else None,
                                     total_price=total,
                                     shipping_address=request.POST.get('shipping_address', ''))
        for item in cart.items.all():
            OrderItem.objects.create(order=order, product=item.product, quantity=item.quantity, price=item.product.get_price())

        # Create Stripe Checkout Session
        line_items = []
        for item in cart.items.all():
            line_items.append({
                'price_data': {
                    'currency': 'usd',
                    'product_data': {'name': item.product.name},
                    'unit_amount': int(item.product.get_price() * 100),
                },
                'quantity': item.quantity,
            })

        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            success_url=request.build_absolute_uri('/orders/success/'),
            cancel_url=request.build_absolute_uri('/orders/cancel/'),
        )
        order.stripe_payment_id = session.id
        order.save()
        return redirect(session.url)

    return render(request, 'orders/checkout.html', {'cart': cart})


def success(request):
    return render(request, 'orders/order_confirm.html')


def order_history(request):
    orders = Order.objects.filter(user=request.user) if request.user.is_authenticated else []
    return render(request, 'orders/order_history.html', {'orders': orders})
