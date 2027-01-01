from channels.generic.websocket import AsyncJsonWebsocketConsumer


class KitchenOrdersConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope['user']
        if not user.is_authenticated or not user.is_staff:
            await self.close(code=4403)
            return
        await self.channel_layer.group_add('kitchen_orders', self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard('kitchen_orders', self.channel_name)

    async def kitchen_order_update(self, event):
        await self.send_json({'event': event['event'], 'order_id': event['order_id']})
