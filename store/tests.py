from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, DiningTable, MenuItem, Order


@override_settings(STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})
class OrderingWorkflowTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Mains')
        self.item = MenuItem.objects.create(category=self.category, name='Paneer Bowl', price=Decimal('120.00'))
        self.table = DiningTable.objects.create(table_number='7')

    def test_qr_table_orders_reach_kitchen_with_table_and_subtotal(self):
        response = self.client.get(reverse('table_menu', args=[self.table.public_token]))
        self.assertRedirects(response, reverse('home'))
        self.client.post(reverse('add_to_cart', args=[self.item.pk]))
        self.client.post(reverse('add_to_cart', args=[self.item.pk]))
        response = self.client.post(reverse('checkout'), {'customer_name': 'Alex', 'phone': 'any text', 'service_type': Order.ServiceType.DINE_IN})
        order = Order.objects.get()
        self.assertRedirects(response, reverse('order_confirmation', args=[order.public_id]))
        self.assertEqual(order.table, self.table)
        self.assertEqual(order.status, Order.Status.NEW)
        self.assertEqual(order.items.get().subtotal, Decimal('240.00'))
        self.client.force_login(get_user_model().objects.create_user(username='chef', password='pass', is_staff=True))
        kitchen = self.client.get(reverse('kitchen_orders'))
        self.assertContains(kitchen, 'Table 7')
        self.assertContains(kitchen, 'Orders taken today')

    def test_general_menu_order_is_takeaway_without_table(self):
        self.client.post(reverse('add_to_cart', args=[self.item.pk]))
        self.client.post(reverse('checkout'), {'customer_name': 'Sam', 'phone': '', 'service_type': Order.ServiceType.TAKEAWAY})
        order = Order.objects.get()
        self.assertEqual(order.service_type, Order.ServiceType.TAKEAWAY)
        self.assertIsNone(order.table)

    def test_customer_cannot_open_kitchen_or_update_status(self):
        order = Order.objects.create(customer_name='Pat', service_type=Order.ServiceType.DINE_IN,
                                     table=self.table, total=Decimal('120.00'))
        self.assertEqual(self.client.get(reverse('kitchen_orders')).status_code, 302)
        response = self.client.post(reverse('update_order_status', args=[order.public_id]), {'status': Order.Status.ACCEPTED})
        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.NEW)

    def test_staff_status_transition_and_sales_report_access(self):
        order = Order.objects.create(customer_name='Pat', service_type=Order.ServiceType.DINE_IN,
                                     table=self.table, total=Decimal('120.00'))
        staff = get_user_model().objects.create_user(username='owner', password='pass', is_staff=True)
        self.client.force_login(staff)
        response = self.client.post(reverse('update_order_status', args=[order.public_id]),
                                    {'status': Order.Status.ACCEPTED, 'return_to': 'kitchen'})
        self.assertRedirects(response, reverse('kitchen_orders'))
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.ACCEPTED)
        self.assertEqual(self.client.get(reverse('sales_history')).status_code, 200)

    def test_menu_quantity_controls_add_and_remove(self):
        url = reverse('change_cart_quantity', args=[self.item.pk])
        for delta, expected in [('1', 1), ('1', 2), ('-1', 1), ('-1', 0)]:
            response = self.client.post(url, {'delta': delta}, HTTP_ACCEPT='application/json')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['quantity'], expected)
        self.assertNotIn(str(self.item.pk), self.client.session.get('cart', {}))

    def test_kitchen_can_mark_pending_order_served(self):
        order = Order.objects.create(customer_name='Pat', service_type=Order.ServiceType.DINE_IN,
                                     table=self.table, total=Decimal('120.00'))
        staff = get_user_model().objects.create_user(username='chef', password='pass', is_staff=True)
        self.client.force_login(staff)
        response = self.client.post(reverse('update_order_status', args=[order.public_id]),
                                    {'status': Order.Status.SERVED, 'return_to': 'kitchen'})
        self.assertRedirects(response, reverse('kitchen_orders'))
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.SERVED)
        self.assertNotContains(self.client.get(reverse('kitchen_orders')), str(order.public_id)[:8])
