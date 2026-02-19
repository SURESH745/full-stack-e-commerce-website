from django.shortcuts import render, redirect
from django.conf import settings
from cart.models import Cart, CartItem
from .models import Order, OrderItem
import stripe
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse, JsonResponse
import json
import logging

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
        # Link Stripe session to order and mark as processing/pending until webhook confirms payment
        order.stripe_payment_id = session.id
        order.payment_status = 'pending'
        order.status = 'processing'
        order.save()
        return redirect(session.url)

    return render(request, 'orders/checkout.html', {'cart': cart})


def success(request):
    return render(request, 'orders/order_confirm.html')


def order_history(request):
    orders = Order.objects.filter(user=request.user) if request.user.is_authenticated else []
    return render(request, 'orders/order_history.html', {'orders': orders})


@csrf_exempt
def stripe_webhook(request):
    # Verifies incoming Stripe webhook signatures and updates Order status
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')
    endpoint_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', '')

    if not endpoint_secret:
        logging.getLogger(__name__).warning('Stripe webhook received but STRIPE_WEBHOOK_SECRET not configured.')
        return HttpResponse(status=400)

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except ValueError:
        # Invalid payload
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        # Invalid signature
        return HttpResponse(status=400)

    # Handle the checkout.session.completed event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        stripe_id = session.get('id')
        try:
            order = Order.objects.filter(stripe_payment_id=stripe_id).first()
            if order:
                order.payment_status = 'paid'
                order.status = 'completed'
                order.save()
                # TODO: send confirmation email here
        except Exception as e:
            logging.getLogger(__name__).exception('Error updating order for stripe session: %s', e)

    # You can handle other event types (payment_intent.succeeded, invoice.payment_succeeded, etc.)

    return JsonResponse({'status': 'received'})
