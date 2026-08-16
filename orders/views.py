from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import FoodItem, Cart, Order
import json
import stripe 
from django.conf import settings

import os
import stripe

import os
import stripe

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
def home(request):
    food_items = FoodItem.objects.all()
    food_item = food_items.filter(id=1).first()  # Safely get the first matching object
    if food_item:
        print(food_item.image.url)  # Access the image URL only if the object exists
    return render(request, 'home.html', {'food_items': food_items})

@csrf_exempt  # Temporarily disable CSRF for testing (use CSRF token in production)
def add_to_cart(request, food_id):
    if request.method == 'POST':
        try:
            food_item = FoodItem.objects.get(id=food_id)
            cart_item, created = Cart.objects.get_or_create(
                food_item=food_item,
                defaults={'quantity': 1}  # Ensure quantity is set for new items
            )
            if not created:
                cart_item.quantity += 1
                cart_item.save()
            return JsonResponse({'message': 'Item added to cart!'})
        except FoodItem.DoesNotExist:
            return JsonResponse({'message': 'Food item not found!'}, status=404)
    return JsonResponse({'message': 'Invalid request method!'}, status=400)

def view_cart(request):
    cart_items = Cart.objects.all()
    for item in cart_items:
        item.total_price = item.food_item.price * item.quantity
    total_price = sum(item.total_price for item in cart_items)
    return render(request, 'cart.html', {'cart_items': cart_items, 'total_price': total_price})

def place_order(request):
    cart_items = Cart.objects.all()
    if not cart_items:
        return JsonResponse({'message': 'Cart is empty!'}, status=400)
    total_price = sum(item.food_item.price * item.quantity for item in cart_items)
    order = Order.objects.create(total_price=total_price)
    order.food_items.set(cart_items)
    cart_items.delete()
    return JsonResponse({'message': 'Order placed successfully!', 'order_id': order.id})

@csrf_exempt
def update_cart_quantity(request, cart_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            quantity = int(data.get('quantity', 1))
            if quantity < 1:
                return JsonResponse({'message': 'Quantity must be at least 1.'}, status=400)
            cart_item = Cart.objects.get(id=cart_id)
            cart_item.quantity = quantity
            cart_item.save()
            return JsonResponse({'message': 'Quantity updated!'})
        except Cart.DoesNotExist:
            return JsonResponse({'message': 'Cart item not found!'}, status=404)
        except Exception as e:
            return JsonResponse({'message': str(e)}, status=400)
    return JsonResponse({'message': 'Invalid request method!'}, status=400)

@csrf_exempt
def delete_cart_item(request, cart_id):
    if request.method == 'POST':
        try:
            cart_item = Cart.objects.get(id=cart_id)
            cart_item.delete()
            return JsonResponse({'message': 'Item removed from cart!'})
        except Cart.DoesNotExist:
            return JsonResponse({'message': 'Cart item not found!'}, status=404)
    return JsonResponse({'message': 'Invalid request method!'}, status=400)

def my_orders(request):
    orders = Order.objects.all().order_by('-created_at')
    return render(request, 'my_orders.html', {'orders': orders})

@csrf_exempt
def delete_order(request, order_id):
    if request.method == 'POST':
        try:
            order = Order.objects.get(id=order_id)
            order.delete()
            return JsonResponse({'message': 'Order deleted successfully!'})
        except Order.DoesNotExist:
            return JsonResponse({'message': 'Order not found!'}, status=404)
    return JsonResponse({'message': 'Invalid request method!'}, status=400)

@csrf_exempt
def create_stripe_session(request):
    if request.method == 'POST':
        cart_items = Cart.objects.all()
        if not cart_items:
            return JsonResponse({'message': 'Cart is empty!'}, status=400)
        line_items = []
        for item in cart_items:
            line_items.append({
                'price_data': {
                    'currency': 'inr',
                    'product_data': {
                        'name': item.food_item.name,
                    },
                    'unit_amount': int(item.food_item.price * 100),
                },
                'quantity': item.quantity,
            })
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=line_items,
                mode='payment',
                success_url=request.build_absolute_uri('/cart/'),
                cancel_url=request.build_absolute_uri('/cart/'),
            )
            return JsonResponse({'session_url': session.url})
        except Exception as e:
            return JsonResponse({'message': str(e)}, status=400)
    return JsonResponse({'message': 'Invalid request method!'}, status=400)



