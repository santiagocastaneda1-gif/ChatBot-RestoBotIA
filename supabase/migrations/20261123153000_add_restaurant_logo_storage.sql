alter table public.restaurants
  add column if not exists logo_url text;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'restaurant-assets',
  'restaurant-assets',
  true,
  2097152,
  array['image/png', 'image/jpeg']
)
on conflict (id) do update
set
  public = excluded.public,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "Restaurant logos are publicly readable" on storage.objects;
create policy "Restaurant logos are publicly readable"
on storage.objects for select
to public
using (bucket_id = 'restaurant-assets');

drop policy if exists "Restaurant owners insert their own logo" on storage.objects;
create policy "Restaurant owners insert their own logo"
on storage.objects for insert
to authenticated
with check (
  bucket_id = 'restaurant-assets'
  and exists (
    select 1
    from public.users u
    where u.auth_user_id::uuid = auth.uid()
      and u.restaurant_id::text = (storage.foldername(name))[1]
  )
);

drop policy if exists "Restaurant owners replace their own logo" on storage.objects;
create policy "Restaurant owners replace their own logo"
on storage.objects for update
to authenticated
using (
  bucket_id = 'restaurant-assets'
  and exists (
    select 1
    from public.users u
    where u.auth_user_id::uuid = auth.uid()
      and u.restaurant_id::text = (storage.foldername(name))[1]
  )
)
with check (
  bucket_id = 'restaurant-assets'
  and exists (
    select 1
    from public.users u
    where u.auth_user_id::uuid = auth.uid()
      and u.restaurant_id::text = (storage.foldername(name))[1]
  )
);

drop policy if exists "Restaurant owners delete their own logo" on storage.objects;
create policy "Restaurant owners delete their own logo"
on storage.objects for delete
to authenticated
using (
  bucket_id = 'restaurant-assets'
  and exists (
    select 1
    from public.users u
    where u.auth_user_id::uuid = auth.uid()
      and u.restaurant_id::text = (storage.foldername(name))[1]
  )
);
