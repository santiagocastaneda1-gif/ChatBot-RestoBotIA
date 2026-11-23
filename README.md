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

- A product-focused hero section with calls to action for restaurant creation
  and existing-account access.
- A visual preview of the restaurant dashboard.
- Clear explanations of order management, menu maintenance, and team
  coordination.
- A three-step onboarding overview.
- Transparent service plans, including Esencial, Crecimiento, and
  Multi-sucursal.
- Restaurant-focused branding, responsive layouts, hover states, and accessible
  focus states.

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
- **Orders** — a visual workflow board for received, preparing, in-transit,
  and delivered orders.
- **Menu** — product creation and availability management for the restaurant
  catalog.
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

### Gemini chatbot configuration

The FastAPI backend uses the official `google-genai` SDK. Set
`GEMINI_API_KEY` in the backend process environment (or in `backend\.env`
when starting the backend from that directory). Set `GEMINI_MODEL` to override
the default `gemini-3.8-flash`. An existing environment variable takes
precedence over the default. Configure both variables in the backend hosting
environment as well; never put the API key in the frontend.

The model must be available to the Google project associated with the key.
The `gemini_configured` health field only indicates that a nonblank key is
present; it does not verify the key or a successful Gemini request. Restart the
backend after changing its environment. Deployment is a separate manual step.
See the [official model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash).

The customer widget uses `POST /public/chat/stream`: SSE `chunk` events contain
incremental text, `done` confirms that the complete response was saved, and
`error` reports an interrupted request. The original `POST /public/chat` JSON
endpoint remains available. A cancelled or failed stream does not save partial
text. Streaming makes the first text visible sooner; it does not guarantee a
shorter total generation time. The streaming request has a 60-second Gemini
timeout and does not retry automatically.

Backend `restobot.ai` logs report elapsed milliseconds for receipt, database
queries, prompt preparation, the first chunk, Gemini completion, and stream
completion, without message text or credentials. The browser logs the elapsed
time to receive the completed stream. The complete current tenant menu is still
sent to Gemini on each turn: a per-process cache cannot safely reflect edits
made by other serverless instances or directly in Supabase. History is limited
to the most recent 12 messages; order context requires a tracking token.
The widget also sends the current cart's product IDs and quantities; the
backend resolves product details and prices only against that restaurant's
current menu, without changing the cart or order.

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
