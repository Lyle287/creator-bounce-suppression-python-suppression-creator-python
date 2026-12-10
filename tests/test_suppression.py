from src.creator_delivery import DeliveryResult, SubscriberUpdate, process_bounce


class FakeClient:
    def __init__(self, suppressed: bool = False) -> None:
        self.suppressed = suppressed
        self.added = []
        self.sent = []

    def suppression_add(self, email: str, request_id: str):
        self.added.append((email, request_id))
        return {"ok": True}

    def suppression_check(self, email: str) -> bool:
        return self.suppressed

    def send(self, to: str, subject: str, body: str, request_id: str) -> str:
        self.sent.append((to, subject, body, request_id))
        return "msg_test_123"


def test_hard_bounce_suppresses_before_delivery() -> None:
    client = FakeClient()
    update = SubscriberUpdate("reader@example.com", "chapter-one.zip", "hard")

    result = process_bounce(update, client)

    assert result == DeliveryResult("suppressed")
    assert client.added == [("reader@example.com", "bounce-reader@example.com")]
    assert client.sent == []


def test_clean_subscriber_receives_asset() -> None:
    client = FakeClient()
    result = process_bounce(SubscriberUpdate("reader@example.com", "chapter-one.zip", "soft"), client)

    assert result == DeliveryResult("delivered", "msg_test_123")
    assert len(client.sent) == 1
