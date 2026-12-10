from channels.generic.websocket import AsyncJsonWebsocketConsumer


class SystemConsumer(AsyncJsonWebsocketConsumer):
    """Authenticated diagnostic socket; per-job subscriptions belong to a later phase."""

    async def connect(self):
        if not self.scope.get("user") or not self.scope["user"].is_authenticated:
            await self.close(code=4401)
            return
        await self.accept()
        await self.send_json({"type": "system.status", "phase": 1, "translation_available": False})

    async def receive_json(self, content, **kwargs):
        await self.send_json({"type": "error", "message": "No job commands in Phase 1."})
