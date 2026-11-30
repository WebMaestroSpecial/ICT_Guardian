create type public.organisation_role as enum ('owner', 'admin', 'operator', 'viewer');

create table public.organisations (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null unique,
  created_at timestamptz not null default now()
);

create table public.memberships (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role public.organisation_role not null,
  active boolean not null default true,
  created_at timestamptz not null default now(),
  unique (organisation_id, user_id)
);

create table public.audit_entries (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid references public.organisations(id) on delete set null,
  actor_user_id uuid references auth.users(id) on delete set null,
  action text not null,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index memberships_user_organisation_idx
  on public.memberships(user_id, organisation_id, active);
create index audit_entries_organisation_idx
  on public.audit_entries(organisation_id, created_at desc);

alter table public.organisations enable row level security;
alter table public.memberships enable row level security;
alter table public.audit_entries enable row level security;

revoke all on public.organisations from anon, authenticated;
revoke all on public.memberships from anon, authenticated;
revoke all on public.audit_entries from anon, authenticated;

grant select on public.organisations to authenticated;
grant select on public.memberships to authenticated;
grant select on public.audit_entries to authenticated;

create policy organisation_member_select
  on public.organisations for select to authenticated
  using (exists (
    select 1 from public.memberships m
    where m.organisation_id = organisations.id
      and m.user_id = auth.uid()
      and m.active
  ));

create policy membership_member_select
  on public.memberships for select to authenticated
  using (user_id = auth.uid());

create policy audit_member_select
  on public.audit_entries for select to authenticated
  using (exists (
    select 1 from public.memberships m
    where m.organisation_id = audit_entries.organisation_id
      and m.user_id = auth.uid()
      and m.active
  ));
