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

### Customer chatbot

The public chatbot uses deterministic Python rules and the standard-library
`difflib` for conservative approximate product matching. It uses no external
text-generation service or API key. Both `POST /public/chat` (JSON) and
`POST /public/chat/stream` (one SSE text event followed by a structured
`done` event) remain available. Responses include related products, available
navigation actions, and a validated cart action when appropriate.

The browser owns the cart; the backend resolves product IDs and prices against
the current restaurant before returning an action. Order lookup requires the
existing private tracking token and is restricted to that restaurant. Chat
session IDs are bearer secrets: keep them private. Recent conversation history
is limited to 12 messages. Previously supplied short or invalid session IDs
are rejected; start a new conversation if one is rejected. Popular products are based only on quantities from
recorded paid, non-cancelled orders in that restaurant; if none exist, the bot
says popularity data is unavailable. The current schema has no product
categories, opening hours or FAQ records, so the bot does not invent them.
Older AI-related environment variables are no longer used.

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
