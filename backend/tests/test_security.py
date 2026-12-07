import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.auth import authentication_configured, issue_access_token, require_admin
from app.core.config import PROJECT_ENV_FILE, settings
from app.main import spreadsheet_safe_cell
from app.security.middleware import RequestBodyLimitMiddleware


def run_immediate(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as completed:
        return completed.value
    finally:
        coroutine.close()
    raise AssertionError("The in-memory ASGI test unexpectedly suspended on external I/O")


class SecurityHardeningTests(unittest.TestCase):
    def test_environment_file_resolves_from_repository_root(self) -> None:
        repository_root = Path(__file__).resolve().parents[2]
        self.assertEqual(PROJECT_ENV_FILE, repository_root / ".env")

    def test_jwt_configuration_requires_strong_secret_and_complete_admin(self) -> None:
        with patch.object(settings, "app_secret_key", "short"), patch.object(settings, "admin_username", "admin"), patch.object(settings, "admin_password_hash", "hash"):
            self.assertFalse(authentication_configured())
            with self.assertRaises(HTTPException) as error:
                issue_access_token("admin")
            self.assertEqual(error.exception.status_code, 503)

        with patch.object(settings, "app_secret_key", "x" * 48), patch.object(settings, "admin_username", "admin"), patch.object(settings, "admin_password_hash", "hash"):
            token = issue_access_token("admin")
            credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
            self.assertEqual(require_admin(credentials), "admin")
            with self.assertRaises(HTTPException) as error:
                issue_access_token("different-user")
            self.assertEqual(error.exception.status_code, 403)

        with patch.object(settings, "app_secret_key", "x" * 16), patch.object(settings, "admin_username", "admin"), patch.object(settings, "admin_password_hash", "hash"):
            with self.assertRaises(HTTPException) as error:
                require_admin(credentials)
            self.assertEqual(error.exception.status_code, 401)

    def test_csv_export_neutralizes_spreadsheet_formulas(self) -> None:
        self.assertEqual(spreadsheet_safe_cell("=SUM(A1:A2)"), "'=SUM(A1:A2)")
        self.assertEqual(spreadsheet_safe_cell("  @SUM(A1)"), "'  @SUM(A1)")
        self.assertEqual(spreadsheet_safe_cell("normal copy"), "normal copy")
        self.assertEqual(spreadsheet_safe_cell(21), 21)

    def test_request_body_middleware_rejects_declared_oversize_early(self) -> None:
        called = False

        async def app(_scope, _receive, _send):
            nonlocal called
            called = True

        messages = []

        async def send(message):
            messages.append(message)

        async def receive():
            raise AssertionError("body must not be read for oversized Content-Length")

        middleware = RequestBodyLimitMiddleware(app, max_bytes=5)
        run_immediate(
            middleware(
                {"type": "http", "method": "POST", "headers": [(b"content-length", b"6")]}, receive, send
            )
        )
        self.assertFalse(called)
        self.assertEqual(messages[0]["status"], 413)

    def test_request_body_middleware_limits_chunked_body(self) -> None:
        delivered = bytearray()
        incoming = iter(
            [
                {"type": "http.request", "body": b"1234", "more_body": True},
                {"type": "http.request", "body": b"5678", "more_body": True},
            ]
        )
        outgoing = []

        async def receive():
            return next(incoming)

        async def send(message):
            outgoing.append(message)

        async def app(_scope, wrapped_receive, wrapped_send):
            while True:
                message = await wrapped_receive()
                delivered.extend(message.get("body", b""))
                if message.get("type") == "http.disconnect" or not message.get("more_body", False):
                    break
            await wrapped_send({"type": "http.response.start", "status": 200, "headers": []})
            await wrapped_send({"type": "http.response.body", "body": bytes(delivered)})

        middleware = RequestBodyLimitMiddleware(app, max_bytes=5)
        run_immediate(middleware({"type": "http", "method": "POST", "headers": []}, receive, send))
        self.assertLessEqual(len(delivered), 5)
        self.assertEqual(outgoing[0]["status"], 413)


if __name__ == "__main__":
    unittest.main()
