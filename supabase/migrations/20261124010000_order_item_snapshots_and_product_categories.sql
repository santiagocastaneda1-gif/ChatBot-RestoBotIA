-- Historical order items remain nullable: old orders did not capture prices.
alter table public.products add column if not exists category text;
alter table public.order_items add column if not exists product_name text;
alter table public.order_items add column if not exists unit_price double precision;
