-- Keep product references intact for existing orders while removing products
-- from the restaurant's active catalog.
alter table public.products add column if not exists deleted_at timestamptz;
