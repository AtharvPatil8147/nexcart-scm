# NexCart + Maileroo Setup

This guide configures Maileroo for the existing NexCart Supply-Chain Management
application. The integration uses the backend's existing HTTPX dependency and
keeps the Maileroo sending key on the backend only.

## 1. What this integration sends

The uploaded project is a supply-chain dashboard, not an online store. Its
existing backend contains no order collection, order-placement endpoint, order
status workflow, public registration endpoint, or self-service password-reset
flow. The integration therefore attaches email to workflows that actually
exist:

- **Welcome email:** sent in the background after an administrator creates a
  NexCart user through `POST /api/users`.
- **Low-stock administrator alert:** sent when a SKU is created already below
  its reorder point, or when an update moves its stock from above the reorder
  point to at/below it.
- **Customer nudge:** existing nudge-campaign email delivery now uses Maileroo
  instead of the former SMTP implementation.

No fake order endpoints, password-reset tokens, or order database fields have
been added. If those features are added to NexCart later, their email events
can call `MailerooEmailService` and the separate templates.

## 2. Create a Maileroo account and choose a testing sender

1. Create/sign in to your account at <https://app.maileroo.com/>.
2. Open the Email API service and go to **Domains**.
3. Use the default sandbox domain Maileroo provisions for testing, if it is
   available in your account.
4. Add `nexcart041132@gmail.com` to the sandbox domain's **Authorized
   Recipients** list. Sandbox sending is restricted to approved recipients.
5. Open the sandbox domain's **Overview** and copy an allowed sender address
   shown by Maileroo. Put that exact address in `MAILEROO_FROM_EMAIL`.
6. Do not use `nexcart041132@gmail.com` as the From address unless Maileroo
   explicitly verifies and authorizes it as a sending domain/address.

You do not need to buy a domain to begin sandbox testing. Maileroo's current
help documentation says new accounts begin in Test Mode (up to 100 total
emails and 7 unique recipients). Its default sandbox domain can be used for
outbound delivery tests to up to 7 approved recipients. Test Mode is limited;
it is not an unrestricted production sender.

References:
- <https://maileroo.com/help/is-there-sandbox-test-environment-testing-maileroo>
- <https://maileroo.com/help/what-is-test-mode-how-can-i-send-emails-without-any-limitations>
- <https://maileroo.com/help/how-do-i-obtain-api-key-maileroo>

## 3. Create a Sending Key (not an API Management key)

1. In Maileroo, open the sandbox domain's **Overview**.
2. Select **Sending Keys**.
3. Choose **New Key**, give it a name such as `NexCart Backend`, and generate it.
4. Copy the key once and keep it private.
5. Use a **Sending Key** for email sending. An API Management key is for account
   management and is not the key intended for sending emails.

The integration uses Maileroo's documented basic-email endpoint:
`POST https://smtp.maileroo.com/api/v2/emails`, with the sending key in the
`X-Api-Key` header. A successful response must include `success: true`.

Reference: <https://maileroo.com/docs/api-reference/emails/send-email>

## 4. Configure environment variables

At the project root, copy `.env.example` to `.env` if you do not already have
one. Preserve all your existing MongoDB Atlas and application settings. Add or
update only these values:

```dotenv
MAILEROO_API_KEY=your_maileroo_sending_key
MAILEROO_FROM_EMAIL=exact_sender_address_from_maileroo
MAIL_ADMIN_EMAIL=nexcart041132@gmail.com
FRONTEND_URL=http://localhost:5173
```

- `MAILEROO_API_KEY`: Maileroo Sending Key; backend only.
- `MAILEROO_FROM_EMAIL`: exact sender address accepted for the selected
  sandbox/verified domain.
- `MAIL_ADMIN_EMAIL`: administrator inbox for low-stock alerts.
- `FRONTEND_URL`: existing frontend origin, used in the alert's dashboard link.

The `.gitignore` already excludes `.env`. Never add the API key to a `VITE_*`
variable, frontend source, or a committed file. `.env.example` contains
placeholders only. The pre-existing `SMTP_*` settings are retained for backward
compatibility with the original project configuration; NexCart nudge emails now
use Maileroo, so those SMTP values are not required for this integration.

## 5. Run with Docker

From the project root:

```bash
docker compose config
docker compose build nexcart-backend
docker compose up -d
docker compose ps
```

To view backend logs:

```bash
docker compose logs -f nexcart-backend
```

To restart after changing environment variables:

```bash
docker compose up -d --build nexcart-backend
```

To stop the existing stack:

```bash
docker compose down
```

The existing service names, ports, networks, volumes, MongoDB service, and
Atlas configuration are preserved. Compose passes the Maileroo variables only
to the backend service. No Maileroo secret is passed to the React/Vite
container.

## 6. Test the workflows

### A. Confirm configuration

After starting the stack, check:

```bash
docker compose logs nexcart-backend
```

Missing Maileroo settings should produce a warning when an email is attempted;
they must not prevent the user or SKU operation from succeeding.

### B. Test the welcome email

1. Sign in as a NexCart administrator.
2. Use the existing User Management screen to create a user with an email
   address approved by the Maileroo sandbox.
3. The existing `POST /api/users` operation creates the account as before.
4. A welcome email is queued as a FastAPI background task.
5. Check the recipient inbox and Maileroo activity/logs.

The welcome email does not include a password. The current project creates
users with an administrator-supplied password; it has no self-service
password-reset link workflow.

### C. Test the low-stock administrator alert

1. Create a SKU with `current_stock` greater than `reorder_point`.
2. Update its `current_stock` to a value at or below `reorder_point`.
3. The backend queues one administrator email for that threshold crossing.
4. Check `MAIL_ADMIN_EMAIL` and the Maileroo activity/logs.
5. Raise stock above the reorder point, then lower it again to test a new
   crossing.

A `low_stock_alert_status` marker is stored on the SKU document to avoid
repeated alerts while it remains below the reorder point. No collection or
MongoDB connection configuration is replaced.

### D. Test customer nudge emails

1. Ensure a customer profile has an email address approved by the sandbox.
2. Run the existing Nudge Agent for a relevant high/critical SKU.
3. When the existing channel selection chooses email (no push token), the
   nudge is submitted through Maileroo.
4. Inspect the resulting nudge campaign and Maileroo activity/logs.

### E. Automated local checks

From the project root, run:

```bash
python -m compileall -q backend
python -m pytest backend/tests -q
```

A successful Maileroo API response means Maileroo accepted the message for
delivery; it is not proof that the recipient's inbox received it. Verify the
actual message in the recipient mailbox and provider logs.

## 7. Production sending: domain, SPF, DKIM and DMARC

A Google account such as `nexcart041132@gmail.com` is an inbox, not a domain
that you control for transactional sending. It cannot replace a verified
sending domain.

When you are ready for production:

1. Register or use a domain that your project/team controls.
2. Add it in Maileroo under **Domains**.
3. Copy the DNS records Maileroo generates for that domain.
4. At the domain registrar/DNS host, publish the exact SPF and DKIM records
   supplied by Maileroo. Do not invent record values or publish duplicate SPF
   TXT records; merge authorized senders into the one SPF record if one
   already exists.
5. Publish a DMARC TXT record for `_dmarc.your-domain`, starting with a
   monitoring policy appropriate to your domain and tightening it only after
   reviewing reports. Follow Maileroo's current dashboard guidance.
6. Wait for DNS propagation, then use Maileroo's domain verification check.
7. Submit the Maileroo account verification form to move from Test Mode to
   Production, as required by the current account policy.
8. Create a production Sending Key, update `MAILEROO_API_KEY` and
   `MAILEROO_FROM_EMAIL`, and restart the backend.

Without a controlled domain, keep the integration in sandbox/Test Mode. Do not
attempt to send as Gmail or assume that a Gmail address can pass SPF/DKIM
domain verification.

## 8. Troubleshooting

| Symptom | What to check |
|---|---|
| Email skipped / not configured | `MAILEROO_API_KEY` and `MAILEROO_FROM_EMAIL` are set in the root `.env`. |
| HTTP 401 / 403 | Use a valid, active **Sending Key**, not an API Management key; check account/domain permissions. |
| Sender rejected | `MAILEROO_FROM_EMAIL` must match the sandbox or verified sending domain in Maileroo. |
| Sandbox recipient rejected | Add the recipient to the sandbox domain's Authorized Recipients list and stay within the recipient limit. |
| Test Mode limit reached | Test Mode currently limits new accounts to 100 emails total and 7 unique recipients. |
| HTTP 429 | Check account sending limits and retry only after the provider's stated wait. |
| HTTP 413 | Reduce message size; do not retry the same oversized request unchanged. |
| HTTP 503 / timeout | Check Maileroo status and provider logs. The originating user/SKU operation remains successful; the email may need a later retry. |
| Environment changes not visible | Recreate/restart the backend with `docker compose up -d --build nexcart-backend`. |
| No low-stock alert | Check that stock crossed from above to at/below the reorder point, that `MAIL_ADMIN_EMAIL` is set, and inspect backend logs. |

## 9. Delivery reliability design

NexCart already uses FastAPI and has no durable task queue. This integration uses
FastAPI `BackgroundTasks` for welcome and low-stock alerts so a provider outage
does not fail the original user/SKU request. Existing nudge delivery already
runs inside the background LangGraph agent.

This avoids introducing Redis, Celery, or another service. FastAPI background
tasks are process-local and are not a durable queue: if the container stops
during delivery, a task can be lost. For this project's current scope, that is
the smallest integration. If guaranteed retries and delivery across restarts
become a requirement, add a persisted outbox/worker or a job queue as a
separate reliability project.

## 10. Scope intentionally not implemented

The supplied codebase has no order lifecycle, public registration, or
self-service password reset. Therefore order confirmation, order-status
transition email, order-admin email, and password-reset-token email cannot be
wired into existing endpoints without inventing new business functionality.
The existing administrator password-reset endpoint sets a new password
directly; it does not send that password by email. Those features should be
added only alongside the corresponding product workflows.
