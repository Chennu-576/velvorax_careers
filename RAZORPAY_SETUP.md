# Razorpay setup

The integration uses the existing FastAPI service and Supabase PostgreSQL database. Razorpay secrets are read only by the backend. The Checkout Key ID is returned by the authenticated order endpoint; no `NEXT_PUBLIC_RAZORPAY_KEY_ID` is required.

## Local development

1. Use Razorpay **Test Mode** and add these values to `backend/.env` (do not commit that file):
   - `RAZORPAY_KEY_ID=rzp_test_...`
   - `RAZORPAY_KEY_SECRET=...`
   - `RAZORPAY_WEBHOOK_SECRET=...`
2. Apply the additive database migration from `backend` with `alembic upgrade head`.
3. Start the FastAPI backend and Next.js frontend using the existing project commands.
4. Complete a test-mode credit purchase or recruiter posting payment. The browser callback is not proof of payment: the backend checks the Razorpay signature and fetches the payment to confirm captured amount, currency, and order.

## Render backend

Add `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, and `RAZORPAY_WEBHOOK_SECRET` to the Render service environment. Apply `alembic upgrade head` as a deployment/release step before serving the new routes. Keep the key secret and webhook secret server-side.

## Vercel frontend

No Razorpay environment variable is needed on Vercel. The backend order response provides the public Checkout Key ID. Checkout branding uses the existing static asset at `/images/logos/logo_velvorax.jpeg`; the merchant name remains visible if the image cannot be loaded.

## Razorpay webhooks

Create a webhook in the matching Razorpay mode and point it to:

`https://<render-backend-host>/api/v1/payments/webhook`

Subscribe to `payment.captured`, `payment.authorized`, `payment.failed`, and `order.paid`. Set the same webhook signing secret in Render as `RAZORPAY_WEBHOOK_SECRET`. The endpoint verifies the raw request signature and records event IDs to make deliveries idempotent. `order.paid` is reconciled against Razorpay's order payments API.

Switch to Live Mode only after test-mode checkout, verification, webhook retries, credit concurrency, and recruiter fulfillment have been exercised. Live credentials and webhook secret must be configured separately in Render.

## Data handling

The new `commerce_payments`, `candidate_credit_ledger`, and `razorpay_webhook_events` tables are additive. Existing invoice and `payments` rows are not migrated, deleted, or reinterpreted. The old dashboard invoice total remains accessible in the invoice section; the overview's verified payment revenue counts only captured Razorpay commerce payments.

