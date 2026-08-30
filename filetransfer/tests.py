from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from channels.testing import WebsocketCommunicator
from filetransfer.consumers import SignalingConsumer
from channels.auth import AuthMiddlewareStack

class SharedLinkAuthViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='password123')

    def test_unauthenticated_home_view(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please log in or create an account")
        self.assertNotContains(response, "Active Files on this Device")

    def test_unauthenticated_shared_link_view(self):
        url = f"{reverse('home')}?room=testroom123"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You must log in or create an account to access and download this shared file")
        self.assertContains(response, "next=/%3Froom%3Dtestroom123")
        self.assertNotContains(response, "Shared Files to Download")

    def test_authenticated_home_view(self):
        self.client.login(username='testuser', password='password123')
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Signed in as:")
        self.assertContains(response, "testuser")
        self.assertContains(response, "Active Files on this Device")

    def test_authenticated_shared_link_view(self):
        self.client.login(username='testuser', password='password123')
        url = f"{reverse('home')}?room=testroom123"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Shared Files to Download")

class SignUpRedirectTests(TestCase):
    def test_signup_redirects_to_next_param(self):
        client = Client()
        response = client.post(
            f"{reverse('signup')}?next=/?room=testroom123",
            {
                'username': 'newuser',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
                'next': '/?room=testroom123'
            }
        )
        self.assertRedirects(response, '/?room=testroom123')

class SignalingConsumerAuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='wsuser', password='password123')

    async def test_unauthenticated_websocket_connection_without_room_rejected(self):
        application = AuthMiddlewareStack(SignalingConsumer.as_asgi())
        communicator = WebsocketCommunicator(application, "/ws/transfer/")
        connected, close_code = await communicator.connect()
        self.assertFalse(connected)

    async def test_unauthenticated_websocket_connection_with_room_rejected(self):
        application = AuthMiddlewareStack(SignalingConsumer.as_asgi())
        communicator = WebsocketCommunicator(application, "/ws/transfer/?room=testroom123")
        connected, close_code = await communicator.connect()
        self.assertFalse(connected)

    async def test_authenticated_websocket_connection_with_room_accepted(self):
        application = AuthMiddlewareStack(SignalingConsumer.as_asgi())
        communicator = WebsocketCommunicator(application, "/ws/transfer/?room=testroom123")
        communicator.scope['user'] = self.user
        connected, close_code = await communicator.connect()
        self.assertTrue(connected)
        await communicator.disconnect()
