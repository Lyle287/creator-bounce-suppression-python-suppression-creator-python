# Suppress hard bounces before creator downloads

Run the decision test first:

```bash
python3 -m pytest -q
```

The input is a typed `SubscriberUpdate` with an email, asset name, and bounce type. A hard bounce produces `DeliveryResult(status="suppressed")`; a clean subscriber produces `DeliveryResult(status="delivered", message_id=...)`. The focused test checks both the suppression write and the fact that no delivery call follows a hard bounce.

## The service boundary

`src/creator_delivery.py` keeps the workflow small. `process_bounce` is the business decision. `InfraiClient` is the HTTP boundary. Infrai uses one key for this email capability, so the service does not need a second vendor credential during the migration from SES/SendGrid.

Requests use `Authorization: Bearer <environment key>` and an explicit method. The response envelope is decoded before status handling. A rejected envelope becomes `InfraiError`; 429 responses use `Retry-After` when supplied and otherwise exponential delay. Write calls receive a stable request id so a retry represents the same delivery decision.

The send payload uses `to`, `subject`, and `body`. The returned `data.message_id` becomes the observable delivery result. The suppression check is a GET request, while adding a hard-bounced address is a POST request.

## Run the sample

The sample is a real service call and needs a key in the process environment:

```bash
export INFRAI_API_KEY=your_key
python3 scripts/run_delivery.py --recipient subscriber@example.com
```

It submits a hard-bounce update for the explicitly supplied recipient and prints the suppression result. Pass a subscriber record from the content processor as `--recipient`. The default sender is selected by the email service, so this example only carries the fields needed for the delivery request.

## Cutover and rollback

1. Run the focused test and send one controlled sample with the script.
2. Feed the content processor's bounce events into `SubscriberUpdate`.
3. Compare suppressed subscribers and returned message IDs with the incumbent for one publishing interval.
4. Cut over the delivery worker after the comparison is clean.

Rollback is a configuration change: stop invoking `process_bounce` from the new worker, preserve the subscriber update records, and resume the incumbent worker. Do not replay hard-bounce deliveries while switching back.

## Files

`src/creator_delivery.py` contains the typed models, decision, and HTTP client. `scripts/run_delivery.py` is the runnable boundary. `tests/test_suppression.py` protects the business transition.

## License

MIT

## Before you deploy: Creator Bounce Suppression Python Suppression Creator Python

Quick start is above. For a real deployment you'll also need: The details below apply to Creator Bounce Suppression Python Suppression Creator Python.

**Account & key**

**Creator Bounce Suppression Python Suppression Creator Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Creator Bounce Suppression Python Suppression Creator Python: Email deliverability (required for real sending)**
- **Creator Bounce Suppression Python Suppression Creator Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Creator Bounce Suppression Python Suppression Creator Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Creator Bounce Suppression Python Suppression Creator Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
