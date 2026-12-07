"""Bound request bodies without buffering an unbounded upload in application memory."""

import json
from typing import Any


class RequestBodyLimitMiddleware:
    def __init__(self, app: Any, max_bytes: int = 2_000_000) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope.get("type") != "http" or scope.get("method") in {"GET", "HEAD", "OPTIONS"}:
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        content_length = headers.get(b"content-length")
        if content_length:
            try:
                if int(content_length) > self.max_bytes:
                    await self._reject(send)
                    return
            except ValueError:
                await self._reject(send)
                return

        received = 0
        too_large = False
        stopped = False
        response_started = False

        async def limited_receive() -> dict:
            nonlocal received, too_large, stopped
            if stopped:
                return {"type": "http.disconnect"}
            message = await receive()
            if message.get("type") == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    too_large = True
                    stopped = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return message

        async def limited_send(message: dict) -> None:
            nonlocal response_started
            if too_large:
                if not response_started:
                    response_started = True
                    await send(
                        {
                            "type": "http.response.start",
                            "status": 413,
                            "headers": [(b"content-type", b"application/json")],
                        }
                    )
                    await send(
                        {
                            "type": "http.response.body",
                            "body": json.dumps({"detail": "Request body exceeds the 2 MB limit"}).encode("utf-8"),
                        }
                    )
                return
            await send(message)

        await self.app(scope, limited_receive, limited_send)
        if too_large and not response_started:
            await self._reject(send)

    async def _reject(self, send: Any) -> None:
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send(
            {
                "type": "http.response.body",
                "body": json.dumps({"detail": "Request body exceeds the 2 MB limit"}).encode("utf-8"),
            }
        )
