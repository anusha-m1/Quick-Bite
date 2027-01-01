from django.contrib import admin
from django.utils.html import format_html

from .models import Category, DiningTable, MenuItem, Order, OrderItem
from .services.qr_codes import generate_table_qr


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'dietary_type', 'is_available', 'created_by', 'updated_by', 'updated_at')
    list_filter = ('category', 'is_available', 'dietary_type')
    search_fields = ('name', 'description')
    readonly_fields = ('created_by', 'updated_by', 'created_at', 'updated_at')

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(DiningTable)
class DiningTableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'is_active', 'qr_preview')
    list_filter = ('is_active',)
    search_fields = ('table_number',)
    readonly_fields = ('public_token', 'created_at', 'qr_preview')
    fields = ('table_number', 'is_active', 'qr_preview', 'public_token', 'created_at')
    actions = ('regenerate_qr_codes',)

    @admin.display(description='QR code')
    def qr_preview(self, obj):
        if not obj or not obj.qr_code:
            return 'Save the table to generate its QR code.'
        return format_html('<img src="{}" alt="QR code for table {}" width="110" height="110">', obj.qr_code.url, obj.table_number)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        generate_table_qr(obj)

    @admin.action(description='Regenerate QR codes for selected tables')
    def regenerate_qr_codes(self, request, queryset):
        for table in queryset:
            generate_table_qr(table)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ('menu_item', 'item_name', 'unit_price', 'quantity', 'subtotal')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'customer_name', 'service_type', 'status', 'payment_status', 'total')
    list_filter = ('status', 'service_type', 'payment_status', 'created_at')
    search_fields = ('customer_name', 'phone', 'table__table_number', 'public_id')
    readonly_fields = ('public_id', 'customer_name', 'phone', 'service_type', 'table', 'status', 'payment_method', 'total', 'created_at', 'updated_at')
    inlines = (OrderItemInline,)
    list_editable = ('payment_status',)
