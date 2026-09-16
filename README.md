# RestoBot IA — Boceto técnico inicial 🤖🍽️

Este es el primer boceto de código, construido sobre lo ya definido en los
Entregables 1–4: chatbot de WhatsApp para atención al cliente + panel admin
en React para restaurantes pequeños.

## Estructura

```
RestoBot-IA/
├── backend/          # FastAPI: webhook de WhatsApp, menú, pedidos
│   └── app/
│       ├── routers/      whatsapp.py, menu.py, orders.py
│       ├── services/     nlp_service.py (detección de intención), whatsapp_service.py
│       ├── models/       schemas.py (Pydantic), db_models.py (SQLAlchemy)
│       └── core/         config.py
└── frontend/         # React (Vite): panel admin de pedidos y menú
    └── src/
        ├── pages/        Orders.jsx, Menu.jsx
        └── components/   OrderCard.jsx
```

## Cómo correrlo localmente

**Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
La API queda en `http://localhost:8000` (docs interactivas en `/docs`).

**Frontend**
```bash
cd frontend
npm install
npm run dev
```
El panel queda en `http://localhost:5173`.

## Qué cubre este boceto (vs. Entregable 4)

| Requisito | Estado en el boceto |
|---|---|
| RF01 — Responder menú/precios/horarios | Router `menu.py` + intención `menu_query` en el webhook |
| RF02 — Crear pedido por chat | Router `orders.py` (`POST /orders`) |
| RF03 — Consultar estado del pedido | `GET /orders/{id}` + intención `order_status` (respuesta aún genérica) |
| RF04 — Panel centralizado para admin | Frontend: página de Pedidos con cambio de estado |
| RF05 — Derivar a agente humano | Intención `human_handoff` + fallback en `unknown` |
| RNF01 (≤3s) / RNF02 (credenciales) / RNF03 (99%) | No implementado aún, son de medición/infraestructura |

## Lo que falta decidir (viene directo del Entregable 4, punto 6)

- Motor de NLP/LLM real (`nlp_service.py` hoy es un stub por palabras clave).
- Base de datos definitiva (hoy SQLite de desarrollo; el modelo en
  `db_models.py` está listo para migrar a PostgreSQL).
- Si el seguimiento de pedido tendrá geolocalización real o solo estados manuales.
- Si el sistema debe soportar multi-restaurante / multi-sucursal.
- Canal de derivación a humano (¿mismo WhatsApp, panel, correo?).
- Confirmar si el pago queda 100% fuera de alcance o se deja un link externo.
- Dónde se desplegará (aún no definido en el equipo).

## Convención de ramas sugerida

```
main
 └─ develop
     ├─ feature/whatsapp-webhook
     ├─ feature/panel-pedidos
     └─ feature/panel-menu
```
