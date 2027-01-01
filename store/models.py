from django.conf import settings
from django.db import models
from django.utils.text import slugify
import uuid


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    description = models.CharField(max_length=180, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('name',)
        verbose_name_plural = 'categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    class DietaryType(models.TextChoices):
        ANY = 'any', 'Any'
        VEGETARIAN = 'vegetarian', 'Vegetarian'
        VEGAN = 'vegan', 'Vegan'

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='menu_items')
    name = models.CharField(max_length=120)
    description = models.TextField(max_length=500, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    image = models.ImageField(upload_to='menu/', blank=True)
    dietary_type = models.CharField(max_length=12, choices=DietaryType.choices, default=DietaryType.ANY)
    is_available = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='menu_items_created')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='menu_items_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('category__name', 'name')
        constraints = [models.CheckConstraint(check=models.Q(price__gte=0), name='menu_item_price_nonnegative')]

    def __str__(self):
        return self.name


class DiningTable(models.Model):
    table_number = models.CharField(max_length=20, unique=True)
    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    qr_code = models.ImageField(upload_to='table_qr/', blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('table_number',)
        verbose_name = 'dining table'
        verbose_name_plural = 'dining tables'

    def __str__(self):
        return f'Table {self.table_number}'


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = 'new', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        PREPARING = 'preparing', 'Preparing'
        READY = 'ready', 'Ready for waiter'
        SERVED = 'served', 'Served / completed'
        CANCELLED = 'cancelled', 'Cancelled'

    class ServiceType(models.TextChoices):
        DINE_IN = 'dine_in', 'Dine in'
        TAKEAWAY = 'takeaway', 'Takeaway'

    class PaymentMethod(models.TextChoices):
        PAY_IN_PERSON = 'pay_in_person', 'Pay in person'

    class PaymentStatus(models.TextChoices):
        UNPAID = 'unpaid', 'Unpaid'
        PAID = 'paid', 'Paid'

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    customer_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=64, blank=True)
    service_type = models.CharField(max_length=12, choices=ServiceType.choices)
    table = models.ForeignKey(DiningTable, null=True, blank=True, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW, db_index=True)
    payment_method = models.CharField(max_length=24, choices=PaymentMethod.choices, default=PaymentMethod.PAY_IN_PERSON)
    payment_status = models.CharField(max_length=12, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        constraints = [
            models.CheckConstraint(
                check=(models.Q(service_type='dine_in', table__isnull=False) | models.Q(service_type='takeaway', table__isnull=True)),
                name='order_table_matches_service_type',
            ),
        ]

    def __str__(self):
        return f'Order {str(self.public_id)[:8]} — {self.customer_name}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, null=True, blank=True, on_delete=models.SET_NULL, related_name='order_items')
    item_name = models.CharField(max_length=120)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.quantity} × {self.item_name}'
