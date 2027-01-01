"""
ASGI config for config project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_asgi_application()

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from django.urls import path
from store.consumers import KitchenOrdersConsumer

application = ProtocolTypeRouter({
    'http': application,
    'websocket': AuthMiddlewareStack(URLRouter([
        path('ws/kitchen/', KitchenOrdersConsumer.as_asgi()),
    ])),
})
