# Generated for Quick Bite QR tables and order-item snapshots.

import uuid
from decimal import Decimal

from django.db import migrations, models
import django.db.models.deletion


def backfill_table_and_subtotals(apps, schema_editor):
    DiningTable = apps.get_model('store', 'DiningTable')
    Order = apps.get_model('store', 'Order')
    OrderItem = apps.get_model('store', 'OrderItem')

    for order in Order.objects.all().iterator():
        legacy_number = (order.table_number or '').strip()
        if order.service_type == 'dine_in' and legacy_number:
            table, _ = DiningTable.objects.get_or_create(table_number=legacy_number)
            order.table_id = table.pk
            order.save(update_fields=('table',))
        elif order.service_type == 'dine_in':
            order.service_type = 'takeaway'
            order.save(update_fields=('service_type',))

    for item in OrderItem.objects.all().iterator():
        item.subtotal = (item.unit_price or Decimal('0.00')) * item.quantity
        item.save(update_fields=('subtotal',))


def protect_table_data_on_reverse(apps, schema_editor):
    from django.db.migrations.exceptions import IrreversibleError

    DiningTable = apps.get_model('store', 'DiningTable')
    if DiningTable.objects.exists():
        raise IrreversibleError('QR tables have been created; export or remove them before reversing this migration.')


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0003_remove_order_delivery_address_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='DiningTable',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('table_number', models.CharField(max_length=20, unique=True)),
                ('public_token', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('qr_code', models.ImageField(blank=True, upload_to='table_qr/')),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'verbose_name': 'dining table', 'verbose_name_plural': 'dining tables', 'ordering': ('table_number',)},
        ),
        migrations.AddField(
            model_name='order',
            name='table',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='orders', to='store.diningtable'),
        ),
        migrations.AddField(
            model_name='orderitem',
            name='subtotal',
            field=models.DecimalField(decimal_places=2, max_digits=10, null=True),
        ),
        migrations.RunPython(backfill_table_and_subtotals, protect_table_data_on_reverse),
        migrations.RemoveField(model_name='order', name='table_number'),
        migrations.AlterField(
            model_name='orderitem',
            name='subtotal',
            field=models.DecimalField(decimal_places=2, max_digits=10),
        ),
        migrations.AddConstraint(
            model_name='order',
            constraint=models.CheckConstraint(
                condition=models.Q(service_type='dine_in', table__isnull=False) | models.Q(service_type='takeaway', table__isnull=True),
                name='order_table_matches_service_type',
            ),
        ),
    ]
