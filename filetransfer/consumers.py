import json
from channels.generic.websocket import AsyncWebsocketConsumer

class SignalingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get("user")
        
        # Check if the user is authenticated
        if not self.user or not self.user.is_authenticated:
            await self.close()
            return
            
        self.user_id = self.user.id
        self.room_group_name = f"user_{self.user_id}"

        # Join user-specific group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        # Leave user-specific group
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    # Receive message from WebSocket client
    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return

        # Broadcast the message to the user group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "signal_message",
                "message": data
            }
        )

    # Receive message from user group
    async def signal_message(self, event):
        message = event["message"]
        # Send message to WebSocket client
        await self.send(text_data=json.dumps(message))
