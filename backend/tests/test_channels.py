import asyncio

import pytest
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from config.asgi import application
from core.consumers import SystemConsumer
from django.contrib.auth.models import AnonymousUser, User

pytestmark = pytest.mark.django_db(transaction=True)


def test_anonymous_websocket_is_rejected():
    async def scenario():
        socket = WebsocketCommunicator(SystemConsumer.as_asgi(), "/ws/system/")
        socket.scope["user"] = AnonymousUser()
        connected, code = await socket.connect()
        assert not connected
        assert code == 4401
        await socket.disconnect()

    async_to_sync(scenario)()


def test_authenticated_websocket_is_diagnostic_only():
    async def scenario():
        socket = WebsocketCommunicator(SystemConsumer.as_asgi(), "/ws/system/")
        socket.scope["user"] = User(username="test-reviewer")
        connected, _ = await socket.connect()
        assert connected
        assert await socket.receive_json_from() == {
            "type": "system.status",
            "phase": 1,
            "translation_available": False,
        }
        await socket.send_json_to({"type": "translate", "text": "ignored"})
        assert (await socket.receive_json_from())["type"] == "error"
        await socket.disconnect()

    async_to_sync(scenario)()


def test_asgi_rejects_untrusted_websocket_origin():
    async def scenario():
        socket = WebsocketCommunicator(
            application,
            "/ws/system/",
            headers=[(b"origin", b"https://untrusted.example")],
        )
        connected, _ = await socket.connect()
        assert not connected
        await socket.disconnect()

    async_to_sync(scenario)()


def test_channel_layer_round_trip():
    async def scenario():
        layer = get_channel_layer()
        channel = await layer.new_channel()
        await layer.send(channel, {"type": "probe", "phase": 1})
        assert await asyncio.wait_for(layer.receive(channel), timeout=2) == {
            "type": "probe",
            "phase": 1,
        }

    async_to_sync(scenario)()
