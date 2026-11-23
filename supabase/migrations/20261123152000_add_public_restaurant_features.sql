alter table public.restaurants
  add column if not exists is_active boolean not null default false,
  add column if not exists description text;

alter table public.orders
  add column if not exists tracking_token text;

create unique index if not exists orders_tracking_token_uidx
  on public.orders(tracking_token)
  where tracking_token is not null;

alter table public.conversation_states
  add column if not exists session_id text,
  add column if not exists messages_json text not null default '[]';

create unique index if not exists conversation_states_session_id_uidx
  on public.conversation_states(session_id)
  where session_id is not null;

alter table public.restaurants enable row level security;
alter table public.products enable row level security;
alter table public.orders enable row level security;
alter table public.order_items enable row level security;
alter table public.conversation_states enable row level security;
