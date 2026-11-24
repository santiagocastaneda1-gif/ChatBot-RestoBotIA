-- Archiving hides completed orders from the owner list without deleting sales data.
create table if not exists public.order_history_archives (
  order_id bigint primary key references public.orders(id) on delete cascade,
  restaurant_id bigint not null references public.restaurants(id),
  archived_at timestamptz not null default now()
);

alter table public.order_history_archives enable row level security;

-- This predicate exposes only a yes/no authorization decision, even if the
-- existing orders and users policies do not permit direct authenticated reads.
create or replace function public.can_archive_order(p_order_id bigint, p_restaurant_id bigint)
returns boolean
language sql
stable
security definer
set search_path = pg_catalog
as $$
  select exists (
    select 1
    from public.users u
    join public.orders o on o.restaurant_id = u.restaurant_id
    where u.auth_user_id::text = auth.uid()::text
      and u.role = 'admin'
      and u.restaurant_id = p_restaurant_id
      and o.id = p_order_id
      and o.status in ('entregado', 'cancelado')
  );
$$;

revoke all on function public.can_archive_order(bigint, bigint) from public, anon, authenticated;
grant execute on function public.can_archive_order(bigint, bigint) to authenticated;

create or replace function public.can_read_order_archive(p_restaurant_id bigint)
returns boolean
language sql
stable
security definer
set search_path = pg_catalog
as $$
  select exists (
    select 1
    from public.users u
    where u.auth_user_id::text = auth.uid()::text
      and u.role in ('admin', 'staff')
      and u.restaurant_id = p_restaurant_id
  );
$$;

revoke all on function public.can_read_order_archive(bigint) from public, anon, authenticated;
grant execute on function public.can_read_order_archive(bigint) to authenticated;

revoke all on public.order_history_archives from public, anon, authenticated;
grant select on public.order_history_archives to authenticated;
grant insert (order_id, restaurant_id) on public.order_history_archives to authenticated;

drop policy if exists "Restaurant staff read their archived orders" on public.order_history_archives;
create policy "Restaurant staff read their archived orders"
  on public.order_history_archives for select to authenticated
  using (public.can_read_order_archive(restaurant_id));

drop policy if exists "Restrict archive reads to restaurant staff" on public.order_history_archives;
create policy "Restrict archive reads to restaurant staff"
  on public.order_history_archives as restrictive for select to authenticated
  using (public.can_read_order_archive(restaurant_id));

drop policy if exists "Owners archive their completed orders" on public.order_history_archives;
create policy "Owners archive their completed orders"
  on public.order_history_archives for insert to authenticated
  with check (public.can_archive_order(order_id, restaurant_id));

drop policy if exists "Restrict archives to completed own orders" on public.order_history_archives;
create policy "Restrict archives to completed own orders"
  on public.order_history_archives as restrictive for insert to authenticated
  with check (public.can_archive_order(order_id, restaurant_id));
