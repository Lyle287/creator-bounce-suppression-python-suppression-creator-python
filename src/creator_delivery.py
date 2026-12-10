"""Hard-bounce handling for digital-asset delivery."""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Mapping[str, Any], status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    base_url = "https://api.infrai.cc/v1"

    def __init__(self, api_key: str, opener: Any = urllib.request.urlopen) -> None:
        self.api_key = api_key
        self.opener = opener

    def _request(self, method: str, path: str, body: Mapping[str, Any] | None = None,
                 query: str = "", request_id: str = "") -> Mapping[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}{query}", data=payload, method=method,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Idempotency-Key": request_id or hashlib.sha256((method + path).encode()).hexdigest(),
            },
        )
        for attempt in range(3):
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                raw = response.read()
            except urllib.error.HTTPError as error:
                response = error
                status = error.code
                raw = error.read()
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                detail = envelope.get("error") or {"message": "request rejected"}
                code = str(detail.get("code", "REQUEST_REJECTED"))
                if status == 429 and attempt < 2:
                    retry_after = getattr(response, "headers", {}).get("Retry-After")
                    delay = float(retry_after) if retry_after else 2 ** attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(code, detail, status)
            return envelope
        raise InfraiError("RATE_LIMITED", {"message": "retry budget exhausted"}, 429)

    def suppression_check(self, email: str) -> bool:
        envelope = self._request("GET", f"/email/suppression/check/{email}")
        data = envelope.get("data") or {}
        return bool(data.get("suppressed", data.get("exists", False)))

    def suppression_add(self, email: str, request_id: str) -> Mapping[str, Any]:
        return self._request(
            "POST", "/email/suppression/add", {"email": email}, request_id=request_id,
        )

    def send(self, to: str, subject: str, body: str, request_id: str) -> str:
        envelope = self._request(
            "POST", "/email/send",
            {"to": to, "subject": subject, "body": body}, request_id=request_id,
        )
        data = envelope.get("data") or {}
        return str(data["message_id"])


@dataclass(frozen=True)
class SubscriberUpdate:
    subscriber_email: str
    asset_name: str
    bounce_type: str


@dataclass(frozen=True)
class DeliveryResult:
    status: str
    message_id: str | None = None


def process_bounce(update: SubscriberUpdate, client: InfraiClient) -> DeliveryResult:
    """Apply the suppression decision before delivering the requested asset."""
    if update.bounce_type == "hard":
        client.suppression_add(update.subscriber_email, f"bounce-{update.subscriber_email}")
        return DeliveryResult("suppressed")
    if client.suppression_check(update.subscriber_email):
        return DeliveryResult("suppressed")
    message_id = client.send(
        update.subscriber_email,
        f"Your creator download: {update.asset_name}",
        f"The digital asset {update.asset_name} is ready in your subscriber library.",
        f"delivery-{update.subscriber_email}-{update.asset_name}",
    )
    return DeliveryResult("delivered", message_id)


def client_from_environment() -> InfraiClient:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return InfraiClient(key)
