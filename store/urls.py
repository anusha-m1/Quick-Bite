from django.urls import path

from . import views

urlpatterns = [
    path('table/<uuid:public_token>/', views.table_menu, name='table_menu'),
    path('', views.home, name='home'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/change/<int:item_id>/', views.change_cart_quantity, name='change_cart_quantity'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<int:item_id>/', views.remove_cart_item, name='remove_cart_item'),
    path('checkout/', views.checkout, name='checkout'),
    path('orders/confirmation/<uuid:public_id>/', views.order_confirmation, name='order_confirmation'),
    path('staff/orders/', views.staff_orders, name='staff_orders'),
    path('staff/kitchen/', views.kitchen_orders, name='kitchen_orders'),
    path('staff/sales/', views.SalesHistoryView.as_view(), name='sales_history'),
    path('staff/orders/<uuid:public_id>/status/', views.update_order_status, name='update_order_status'),
]
