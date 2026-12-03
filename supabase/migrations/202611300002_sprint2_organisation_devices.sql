alter table public.organisations
  add column timezone text not null default 'UTC';

create type public.device_status as enum ('unknown', 'online', 'offline');

create table public.devices (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  name text not null,
  asset_type text not null,
  hostname text,
  ip_address inet,
  location text,
  manufacturer text,
  model text,
  operating_system text,
  serial_number text,
  asset_tag text,
  notes text,
  monitoring_status public.device_status not null default 'unknown',
  archived_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint device_name_not_blank check (btrim(name) <> ''),
  constraint device_asset_type_not_blank check (btrim(asset_type) <> ''),
  constraint device_hostname_not_blank check (hostname is null or btrim(hostname) <> ''),
  constraint device_serial_not_blank check (serial_number is null or btrim(serial_number) <> ''),
  constraint device_asset_tag_not_blank check (asset_tag is null or btrim(asset_tag) <> '')
);

create unique index devices_org_hostname_unique_idx
  on public.devices (organisation_id, lower(hostname))
  where archived_at is null and hostname is not null;
create unique index devices_org_serial_unique_idx
  on public.devices (organisation_id, lower(serial_number))
  where archived_at is null and serial_number is not null;
create unique index devices_org_asset_tag_unique_idx
  on public.devices (organisation_id, lower(asset_tag))
  where archived_at is null and asset_tag is not null;
create index devices_org_active_idx
  on public.devices (organisation_id, archived_at, name);
create index devices_org_filters_idx
  on public.devices (organisation_id, asset_type, monitoring_status, location);

alter table public.devices enable row level security;
revoke all on public.devices from anon, authenticated;
grant select on public.devices to authenticated;

create policy device_member_select
  on public.devices for select to authenticated
  using (exists (
    select 1 from public.memberships m
    where m.organisation_id = devices.organisation_id
      and m.user_id = auth.uid()
      and m.active
  ));
