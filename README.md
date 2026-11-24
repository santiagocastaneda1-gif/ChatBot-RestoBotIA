# RestoBot IA — Version 1.2

RestoBot IA is a restaurant operations platform designed to bring customer
orders, menu management, team coordination, and human support into one clear
workspace.

The product combines a public-facing commercial experience with a protected
restaurant dashboard. Its visual language is intentionally warm, approachable,
and operational: restaurant teams should be able to understand what is
happening at a glance, even during a busy service.

## Product experience

### Public landing experience

The public entry point presents RestoBot IA as a service for restaurants,
rather than exposing the administration panel immediately. It includes:

- A product-focused hero section with a restaurant creation action; existing
  users can sign in through the main navigation.
- A visual preview of the restaurant dashboard.
- Clear explanations of order management, menu maintenance, and team
  coordination.
- A three-step onboarding overview.
- Transparent service plans, including Esencial, Crecimiento, and
  Multi-sucursal.
- Restaurant-focused branding, responsive layouts, hover states, and accessible
  focus states.

The language and theme controls persist across views. English covers interface
copy; restaurant-provided content and backend responses, including chatbot
replies, remain in their original language.

### Restaurant onboarding

The onboarding flow is presented as a guided three-step setup:

1. Restaurant identity and business type.
2. Administrator profile and access credentials.
3. Plan selection and a payment gateway demonstration.

The current checkout is intentionally a frontend demonstration. It represents
the future subscription flow without processing a real payment. The UI is
prepared for a production payment provider such as Stripe or Wompi.

### Authentication and access

Existing restaurant users can access the platform through the protected login
screen. Sessions are stored locally after successful authentication and API
requests use bearer-token authorization.

The dashboard supports two operational roles:

- **Admin** — full access to analytics, orders, menu management, and human
  handoff.
- **Staff** — access to operational dashboard information and order workflow.

## Restaurant workspace

The internal workspace provides the following components:

- **Dashboard** — daily and cumulative order statistics, revenue summaries,
  and order status distribution.
- **Orders** — a read-only list of simulated orders, details and status history.
- **Menu** — tenant-scoped product creation, editing, categories and availability.
- **Human attention** — a handoff queue for conversations that require staff
  assistance.
- **Restaurant context bar** — active restaurant identity and service status
  remain visible while navigating the workspace.
- **Responsive navigation** — the shell adapts to smaller screens while
  retaining the most important operational actions.

The interface uses reusable visual patterns for status badges, operational
cards, order tickets, action buttons, empty states, and error messages. Buttons
include hover feedback, elevation, glow, and keyboard focus treatment to make
important actions easier to identify.

## Backend capabilities

The backend is a FastAPI service organized around domain routers and services:

- Authentication and role-aware access control.
- Menu and product endpoints.
- Order retrieval, status transitions, and summary statistics.
- Conversation handoff and resolution.
- WhatsApp webhook and messaging integration points.
- Conversation and natural-language processing services.
- Database models and request/response schemas.

### Customer chatbot

The public chatbot uses deterministic Python rules and the standard-library
`difflib` for conservative approximate product matching. It uses no external
text-generation service or API key. Both `POST /public/chat` (JSON) and
`POST /public/chat/stream` (one SSE text event followed by a structured
`done` event) remain available. Responses include related products, available
navigation actions, and a validated cart action when appropriate.

Customers can open **Asistente** from the shared navigation. If no restaurant
is selected, the directory asks them to choose one first. `/explorar` hosts
the directory, menu, cart, and chat views; `/pedido` opens order tracking.
The selected restaurant and cart remain stored in the browser.

The browser owns the cart; the backend resolves product IDs and prices against
the current restaurant before returning an action. Order lookup requires the
existing private tracking token and is restricted to that restaurant. Chat
session IDs are bearer secrets: keep them private. Recent conversation history
is limited to 12 messages. Previously supplied short or invalid session IDs
are rejected; start a new conversation if one is rejected. Popular products are based only on quantities from
recorded paid, non-cancelled orders in that restaurant; if none exist, the bot
says popularity data is unavailable. Opening hours and FAQ records are not
stored, so the bot does not invent them.
Older AI-related environment variables are no longer used.

### Checkout and simulated tracking

The public experience is currently a guest experience; Supabase Auth accounts
are restaurant staff accounts, not authenticated customer accounts. A guest's
cart and private order tokens are saved in that browser's local storage. Tokens
are bearer credentials: anyone with one can see that order; clearing browser
storage or switching devices loses access unless the token was saved separately.

Restaurant administrators can select delivered or cancelled orders in the
completed-orders view and archive them from that list. Archiving does not
delete orders, items, notifications, or tracking information, and archived
orders continue to contribute to statistics and product recommendations.
The backend checks the authenticated owner's restaurant and executes archive
reads and inserts as the PostgreSQL `authenticated` role with RLS enabled;
restaurant staff may read archives but only owners may insert them. It fails
closed if that role or RLS is unavailable.

Before deploying this backend, apply
`supabase/migrations/20261124020000_order_history_archives.sql` to the same
database used by `DATABASE_URL`, and verify its policies and that the backend
database role can `SET LOCAL ROLE authenticated`. Without this migration,
the owner order list cannot query the archive table. Do not deploy the code
first or assume `SUPABASE_URL` identifies the database used by `DATABASE_URL`.

Deleting a product in the owner menu removes it from the catalog and prevents
new orders, while retaining the product record and existing order details.
Before deploying this backend, apply
`supabase/migrations/20261124030000_soft_delete_products.sql` to the confirmed
`DATABASE_URL` database; otherwise queries that load products will fail.
Do not share tokens or use a shared device. Existing tokens remain usable; new
orders store a SHA-256 digest instead of the token itself. The browser generates
the token with Web Crypto before submission, so a retry uses the same token and
does not create another order. No phone number, address or payment details are
saved in local storage.
The current frontend sends tracking tokens in the `X-Order-Token` header rather
than the URL. Legacy token-in-URL endpoints remain for compatibility and can
expose those tokens in server access logs; migrate older consumers away from them.

Payment and delivery are demonstrations, not real transactions or GPS.
After a simulated payment is approved, order states advance based on the
persisted `next_transition_at`; each overdue step and its notification is
persisted atomically when the customer, chatbot or restaurant panel queries
the order. No always-running worker is required. `ORDER_AUTOMATION_SECONDS`
(default 30) controls the interval between steps. Rejected or unpaid orders do
not advance. Manually advancing orders via the old status endpoint is disabled.

Before deploying this version, apply
`supabase/migrations/20261124010000_order_item_snapshots_and_product_categories.sql`
using the project's normal migration procedure. It adds optional product
categories and snapshots of product names and prices on new order items.
Historical items do not have a recorded unit price and it is not reconstructed
from current catalog prices. Product removal retains the referenced record
as described above. No RLS policy is changed by this migration. Verify the live schema, existing policies and
product image storage permissions in the target Supabase project before
deployment; the backend also checks restaurant ownership.

If the backend is deployed before this migration, requests that load products
or order items can fail with HTTP 500 because `products.category`,
`order_items.product_name`, or `order_items.unit_price` do not exist. Apply
the migration to the correct Supabase project after authorization; do not
disable RLS or treat the error as an empty menu. The browser API base URL is
configured once through `VITE_API_URL` at frontend build time. For a deployed
frontend, use the HTTPS backend URL, not localhost. Locally the default is
`http://localhost:8000`. FastAPI permits the explicitly listed frontend
origins, including `localhost:5173` and `127.0.0.1:5173`; add a specific
deployed origin if using a different domain. Network/CORS errors and HTTP
errors are reported separately, including the HTTP status and server detail
when the browser receives them.

The API does not create or alter tables at startup. PostgreSQL schema changes
must be applied through controlled migrations before deploying code that needs
them; `create_all()` is not a production migration mechanism. To inspect the
database configured by `DATABASE_URL` without changing it, run
`python check_schema.py` from `backend` using a role with schema-inspection
permissions. It compares mapped tables and columns, types, nullability,
server defaults, primary keys and foreign keys, and prints indexes and unique
constraints for manual review. Type aliases and defaults can differ without
being incompatible; RLS policies and data are not checked by this report.

Before any production migration, privately confirm that Vercel's **Production**
`DATABASE_URL` targets the intended Supabase project. For Supabase direct
connections the project reference appears in the host; for the shared pooler
it normally appears after `postgres.` in the username. Compare it with the
reference in Supabase **Project Settings → General**. Do not copy or share the
connection string. The frontend's `SUPABASE_URL` alone does not establish which
database the backend uses.

After confirming the target and backing up or verifying recovery options, apply
the pending migration files in order using the project's migration procedure,
after reviewing their effects. In particular, the archive migration replaces
named RLS policies; do not rerun it against an existing table without reviewing
the current policies and obtaining authorization for those changes.
The existing `20261124030000_soft_delete_products.sql` adds the nullable
`products.deleted_at` column as `timestamptz`, without changing existing rows
or RLS. Check migration history first to avoid applying changes twice. A SQL
Editor execution does not automatically record the migration in the CLI
migration history; reconcile the history using the team's normal procedure.
Verify the column with this read-only query:

```sql
select column_name, data_type, is_nullable
from information_schema.columns
where table_schema = 'public' and table_name = 'products'
  and column_name = 'deleted_at';
```

Expect `timestamp with time zone` and `YES`. Run the schema report against the
same confirmed database, review any additional differences before preparing
further migrations, and test the public and authenticated endpoints after
deployment. Do not infer production success from local tests.

For a local SQLite demonstration, first run `python init_local_db.py` from
`backend`. This explicit initializer only accepts SQLite and preserves the
previous additive upgrades for local databases. Then start FastAPI from `backend` with
`python -m uvicorn app.main:app --reload` and Vite from `frontend` with
`npm run dev`. Configure the backend's database and Supabase Auth as described
in `backend/.env.example`. Set `ORDER_AUTOMATION_SECONDS=2` locally for a quick
demonstration. Sign in as a restaurant owner, create an available product and
activate the restaurant; open `/explorar`, add the product, confirm the order,
and approve the simulated payment. Open **Mis pedidos**, refresh the page, and
observe the persisted progress. In the restaurant panel, inspect the same
order's history and edit the product. No real card details are needed.

The frontend communicates with the backend through a small API client that
centralizes authenticated requests, unauthorized-session handling, and
restaurant operations.

## Technology foundation

- **Frontend:** React, Vite, and React Router.
- **Backend:** FastAPI and Python.
- **Deployment direction:** Vercel-compatible frontend and backend entry
  points.
- **Data and authentication:** Supabase Auth for email/password credentials
  and sessions, plus Supabase PostgreSQL persistence for restaurant,
  administrator profiles, menu, and order records.
- **Integrations:** WhatsApp conversation workflows and a future production
  payment provider.

## Project structure

```text
frontend/
  src/
    App.jsx              Application shell and authenticated routing
    pages/               Landing, login, onboarding, and workspace screens
    components/          Reusable interface components
    api.js               Authenticated frontend API client
    auth.js              Session and token helpers
    styles.css           Shared visual system and responsive styles

backend/
  app/
    routers/             API boundaries by product domain
    services/            Conversation, NLP, and WhatsApp behavior
    models/              Database models and API schemas
    core/                Configuration and security utilities
```

## Version status

**Version 1.2** introduces the complete commercial entry experience, guided
restaurant onboarding, RestoBot IA visual identity across public and private
surfaces, improved dashboard context, and polished interaction states.

Restaurant onboarding now creates the Supabase Auth user first, then creates
the restaurant profile and administrator membership through the backend
registration endpoint. The payment step remains a demonstration and does not
charge a card yet.

The existing Supabase operational tables are preserved. The schema extension
in `backend/supabase_schema.sql` adds restaurant ownership and the account
tables required by the onboarding flow.
