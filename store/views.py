from decimal import Decimal
from datetime import timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView
from django.db.models.functions import TruncDate

from .forms import CheckoutForm
from .models import Category, DiningTable, MenuItem, Order, OrderItem


ORDER_TRANSITIONS = {
    Order.Status.NEW: {Order.Status.ACCEPTED, Order.Status.CANCELLED, Order.Status.SERVED},
    Order.Status.ACCEPTED: {Order.Status.PREPARING, Order.Status.CANCELLED, Order.Status.SERVED},
    Order.Status.PREPARING: {Order.Status.READY, Order.Status.CANCELLED, Order.Status.SERVED},
    Order.Status.READY: {Order.Status.SERVED},
}


def _cart(request):
    return request.session.get('cart', {})


def _cart_count(request):
    return sum(int(quantity) for quantity in _cart(request).values())


def _cart_lines(request):
    cart = _cart(request)
    items = MenuItem.objects.filter(pk__in=cart.keys(), is_available=True)
    lines = []
    total = Decimal('0.00')
    for item in items:
        try:
            quantity = int(cart.get(str(item.pk), 0))
        except (TypeError, ValueError):
            quantity = 0
        if quantity < 1:
            continue
        line_total = item.price * quantity
        total += line_total
        lines.append({'item': item, 'quantity': quantity, 'line_total': line_total})
    return lines, total


def _current_table(request):
    table_id = request.session.get('dining_table_id')
    if not table_id:
        return None
    try:
        return DiningTable.objects.get(pk=table_id, is_active=True)
    except DiningTable.DoesNotExist:
        request.session.pop('dining_table_id', None)
        return None


def _notify_kitchen(event_type, order_id):
    channel_layer = get_channel_layer()
    if channel_layer is not None:
        async_to_sync(channel_layer.group_send)(
            'kitchen_orders',
            {'type': 'kitchen.order_update', 'event': event_type, 'order_id': str(order_id)},
        )


def table_menu(request, public_token):
    table = get_object_or_404(DiningTable, public_token=public_token, is_active=True)
    old_table_id = request.session.get('dining_table_id')
    if old_table_id and old_table_id != table.pk and _cart(request):
        request.session['cart'] = {}
        messages.info(request, 'Your table changed, so we cleared the previous table’s cart.')
    request.session['dining_table_id'] = table.pk
    return redirect('home')


def home(request):
    items = MenuItem.objects.filter(is_available=True).select_related('category')
    categories = Category.objects.filter(is_active=True, menu_items__is_available=True).distinct()
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    sort = request.GET.get('sort', 'popular')

    if query:
        items = items.filter(Q(name__icontains=query) | Q(description__icontains=query) | Q(category__name__icontains=query))
    if category_slug:
        items = items.filter(category__slug=category_slug)
    if sort == 'price_low':
        items = items.order_by('price', 'name')
    elif sort == 'price_high':
        items = items.order_by('-price', 'name')
    else:
        items = items.order_by('category__name', 'name')

    cart = _cart(request)
    items = list(items)
    for item in items:
        item.cart_quantity = int(cart.get(str(item.pk), 0))
    cart_lines, cart_total = _cart_lines(request)
    return render(request, 'store/home.html', {
        'items': items,
        'categories': categories,
        'query': query,
        'selected_category': category_slug,
        'sort': sort,
        'cart_count': _cart_count(request),
        'cart_lines': cart_lines,
        'cart_total': cart_total,
        'dining_table': _current_table(request),
    })


@require_POST
def add_to_cart(request, item_id):
    item = get_object_or_404(MenuItem, pk=item_id, is_available=True)
    cart = _cart(request).copy()
    try:
        current_quantity = int(cart.get(str(item.pk), 0))
    except (TypeError, ValueError):
        current_quantity = 0
    cart[str(item.pk)] = min(current_quantity + 1, 99)
    request.session['cart'] = cart
    if request.headers.get('Accept') == 'application/json':
        lines, total = _cart_lines(request)
        html = render_to_string('store/order_preview.html', {
            'cart_lines': lines, 'cart_total': total, 'cart_count': _cart_count(request),
        }, request=request)
        return JsonResponse({'html': html, 'name': item.name})
    messages.success(request, f'{item.name} added to your order.')
    next_url = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect('home')


@require_POST
def change_cart_quantity(request, item_id):
    item = get_object_or_404(MenuItem, pk=item_id, is_available=True)
    delta = request.POST.get('delta')
    if delta not in ('-1', '1'):
        return HttpResponseForbidden('Invalid quantity change.')
    cart = _cart(request).copy()
    key = str(item.pk)
    quantity = max(0, min(99, int(cart.get(key, 0)) + int(delta)))
    if quantity:
        cart[key] = quantity
    else:
        cart.pop(key, None)
    request.session['cart'] = cart
    if request.headers.get('Accept') == 'application/json':
        lines, total = _cart_lines(request)
        html = render_to_string('store/order_preview.html', {
            'cart_lines': lines, 'cart_total': total, 'cart_count': _cart_count(request),
        }, request=request)
        return JsonResponse({'html': html, 'quantity': quantity, 'name': item.name})
    next_url = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect('home')


def cart_view(request):
    lines, total = _cart_lines(request)
    return render(request, 'store/cart.html', {'lines': lines, 'total': total, 'cart_count': _cart_count(request), 'dining_table': _current_table(request)})


@require_POST
def update_cart_item(request, item_id):
    cart = _cart(request).copy()
    key = str(item_id)
    try:
        quantity = int(request.POST.get('quantity', '1'))
    except (TypeError, ValueError):
        quantity = 0
    if quantity < 1:
        cart.pop(key, None)
        messages.info(request, 'Dish removed from your order.')
    else:
        cart[key] = min(quantity, 99)
        messages.success(request, 'Quantity updated.')
    request.session['cart'] = cart
    return redirect('cart')


@require_POST
def remove_cart_item(request, item_id):
    cart = _cart(request).copy()
    cart.pop(str(item_id), None)
    request.session['cart'] = cart
    messages.info(request, 'Dish removed from your order.')
    return redirect('cart')


def checkout(request):
    lines, total = _cart_lines(request)
    if not lines:
        messages.info(request, 'Add at least one available dish before checking out.')
        return redirect('cart')
    table = _current_table(request)
    form = CheckoutForm(request.POST or None, table=table)
    if request.method == 'POST' and form.is_valid():
        requested_ids = {str(item_id) for item_id in _cart(request)}
        available_ids = {str(line['item'].pk) for line in lines}
        if requested_ids != available_ids:
            messages.error(request, 'A dish in your order is no longer available. Please review your cart.')
            request.session['cart'] = {key: value for key, value in _cart(request).items() if key in available_ids}
            return redirect('cart')
        with transaction.atomic():
            order = Order.objects.create(
                customer_name=form.cleaned_data['customer_name'],
                phone=form.cleaned_data['phone'],
                service_type=form.cleaned_data['service_type'],
                table=(table or form.cleaned_data.get('dining_table')) if form.cleaned_data['service_type'] == Order.ServiceType.DINE_IN else None,
                total=total,
            )
            OrderItem.objects.bulk_create([
                OrderItem(order=order, menu_item=line['item'], item_name=line['item'].name,
                          unit_price=line['item'].price, quantity=line['quantity'], subtotal=line['line_total'])
                for line in lines
            ])
            transaction.on_commit(lambda: _notify_kitchen('new_order', order.public_id))
        request.session['cart'] = {}
        request.session['last_order_public_id'] = str(order.public_id)
        return redirect('order_confirmation', public_id=order.public_id)
    return render(request, 'store/checkout.html', {'form': form, 'lines': lines, 'total': total, 'dining_table': table})


def order_confirmation(request, public_id):
    if request.session.get('last_order_public_id') != str(public_id):
        return HttpResponseForbidden('This order confirmation belongs to another customer session.')
    order = get_object_or_404(Order.objects.prefetch_related('items'), public_id=public_id)
    return render(request, 'store/order_confirmation.html', {'order': order})


@staff_member_required(login_url='/admin/login/')
def staff_orders(request):
    orders = Order.objects.select_related('table').prefetch_related('items').order_by('-created_at')[:100]
    return render(request, 'store/staff_orders.html', {
        'orders': orders,
        'orders_today': Order.objects.filter(created_at__date=timezone.localdate()).count(),
        'served_today': Order.objects.filter(status=Order.Status.SERVED, created_at__date=timezone.localdate()).count(),
        'status_choices': Order.Status.choices,
    })


@staff_member_required(login_url='/admin/login/')
def kitchen_orders(request):
    active_statuses = (Order.Status.NEW, Order.Status.ACCEPTED, Order.Status.PREPARING, Order.Status.READY)
    orders = Order.objects.filter(status__in=active_statuses).select_related('table').prefetch_related('items').order_by('created_at')
    return render(request, 'store/kitchen_orders.html', {
        'orders': orders,
        'orders_today': Order.objects.filter(created_at__date=timezone.localdate()).count(),
        'served_today': Order.objects.filter(status=Order.Status.SERVED, created_at__date=timezone.localdate()).count(),
        'status_choices': Order.Status.choices,
    })


@staff_member_required(login_url='/admin/login/')
@require_POST
def update_order_status(request, public_id):
    order = get_object_or_404(Order, public_id=public_id)
    new_status = request.POST.get('status')
    if new_status == order.status:
        return redirect('kitchen_orders' if request.POST.get('return_to') == 'kitchen' else 'staff_orders')
    if new_status not in ORDER_TRANSITIONS.get(order.status, set()):
        messages.error(request, 'That status change is not allowed.')
    else:
        order.status = new_status
        order.save(update_fields=('status', 'updated_at'))
        transaction.on_commit(lambda: _notify_kitchen('order_updated', order.public_id))
        messages.success(request, f'Order updated to {order.get_status_display()}.')
    return redirect('kitchen_orders' if request.POST.get('return_to') == 'kitchen' else 'staff_orders')


class SalesHistoryView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'store/sales_history.html'
    login_url = '/admin/login/'

    def test_func(self):
        return self.request.user.is_staff

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        start_date = today - timedelta(days=29)
        paid_orders = Order.objects.filter(
            payment_status=Order.PaymentStatus.PAID,
            status=Order.Status.SERVED,
            created_at__date__gte=start_date,
            created_at__date__lte=today,
        )
        context.update({
            'start_date': start_date,
            'end_date': today,
            'paid_order_count': paid_orders.count(),
            'total_sales': paid_orders.aggregate(value=Sum('total'))['value'] or Decimal('0.00'),
            'daily_sales': paid_orders.annotate(sale_date=TruncDate('created_at')).values('sale_date').annotate(
                order_count=Count('id'), amount=Sum('total'),
            ).order_by('-sale_date'),
            'top_items': OrderItem.objects.filter(order__in=paid_orders).values('item_name').annotate(
                quantity_sold=Sum('quantity'), amount=Sum('subtotal'),
            ).order_by('-quantity_sold')[:10],
        })
        return context
