from urllib.parse import parse_qs
import json
from channels.generic.websocket import AsyncWebsocketConsumer

class SignalingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get("user")
        
        # Parse query string to check for a room parameter
        query_string = self.scope.get("query_string", b"").decode("utf-8")
        query_params = parse_qs(query_string)
        room_list = query_params.get("room")
        room_id = room_list[0] if room_list else None

        if room_id:
            self.room_group_name = room_id
        else:
            # Check if the user is authenticated
            if not self.user or not self.user.is_authenticated:
                await self.close()
                return
            self.user_id = self.user.id
            self.room_group_name = f"user_{self.user_id}"

        # Join the initial room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        # Leave initial room group (optional, Channels automatically removes connection from all groups on disconnect, but we can keep it for safety)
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

        msg_type = data.get("type")
        
        # If client is joining a specific room (e.g. for sharing a file)
        if msg_type == "join_room":
            room_name = data.get("room")
            if room_name:
                await self.channel_layer.group_add(
                    room_name,
                    self.channel_name
                )
            return

        # Broadcast the message to the specified room or default group
        room = data.get("room") or self.room_group_name
        await self.channel_layer.group_send(
            room,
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

