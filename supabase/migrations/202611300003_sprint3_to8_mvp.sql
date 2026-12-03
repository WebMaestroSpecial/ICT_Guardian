create type public.alert_severity as enum ('info', 'warning', 'critical');
create type public.alert_status as enum ('open', 'acknowledged', 'resolved');
create type public.ticket_priority as enum ('low', 'medium', 'high', 'critical');
create type public.ticket_status as enum ('open', 'assigned', 'in_progress', 'resolved', 'closed');

create table public.availability_checks (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  device_id uuid not null references public.devices(id) on delete cascade,
  reachable boolean not null,
  latency_ms integer,
  error text,
  consecutive_failures integer not null default 0,
  consecutive_successes integer not null default 0,
  checked_at timestamptz not null default now()
);

create table public.agent_enrolments (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  device_id uuid not null references public.devices(id) on delete cascade,
  credential_hash text not null unique,
  name text,
  hostname text,
  operating_system text,
  version text,
  revoked_at timestamptz,
  last_seen_at timestamptz,
  created_at timestamptz not null default now()
);

create table public.telemetry_samples (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  device_id uuid not null references public.devices(id) on delete cascade,
  agent_enrolment_id uuid not null references public.agent_enrolments(id) on delete cascade,
  cpu_percent numeric(5,2),
  memory_percent numeric(5,2),
  disk_percent numeric(5,2),
  metrics jsonb not null default '{}'::jsonb,
  received_at timestamptz not null default now(),
  constraint telemetry_percent_bounds check (
    (cpu_percent is null or cpu_percent between 0 and 100)
    and (memory_percent is null or memory_percent between 0 and 100)
    and (disk_percent is null or disk_percent between 0 and 100)
  )
);

create table public.alerts (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  device_id uuid references public.devices(id) on delete set null,
  title text not null,
  severity public.alert_severity not null,
  status public.alert_status not null default 'open',
  dedupe_key text not null,
  first_occurrence_at timestamptz not null default now(),
  last_occurrence_at timestamptz not null default now(),
  acknowledged_at timestamptz,
  acknowledged_by uuid references auth.users(id) on delete set null,
  resolved_at timestamptz,
  resolved_by uuid references auth.users(id) on delete set null,
  metadata jsonb not null default '{}'::jsonb,
  unique (organisation_id, dedupe_key)
);

create table public.alert_events (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  alert_id uuid not null references public.alerts(id) on delete cascade,
  actor_user_id uuid references auth.users(id) on delete set null,
  action text not null,
  created_at timestamptz not null default now(),
  metadata jsonb not null default '{}'::jsonb
);

create table public.tickets (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  title text not null,
  description text,
  category text not null,
  priority public.ticket_priority not null default 'medium',
  status public.ticket_status not null default 'open',
  device_id uuid references public.devices(id) on delete set null,
  requester_id uuid references auth.users(id) on delete set null,
  assignee_id uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  resolved_at timestamptz
);

create table public.ticket_comments (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  ticket_id uuid not null references public.tickets(id) on delete cascade,
  author_id uuid references auth.users(id) on delete set null,
  body text not null,
  created_at timestamptz not null default now(),
  constraint ticket_comment_body_not_blank check (btrim(body) <> '')
);

create table public.notification_deliveries (
  id uuid primary key default gen_random_uuid(),
  organisation_id uuid not null references public.organisations(id) on delete cascade,
  alert_id uuid references public.alerts(id) on delete set null,
  provider text not null,
  destination text not null,
  status text not null,
  error text,
  created_at timestamptz not null default now()
);

create index availability_device_checked_idx on public.availability_checks(device_id, checked_at desc);
create index telemetry_device_received_idx on public.telemetry_samples(device_id, received_at desc);
create index alerts_org_status_idx on public.alerts(organisation_id, status, last_occurrence_at desc);
create index tickets_org_status_idx on public.tickets(organisation_id, status, updated_at desc);
create index ticket_comments_ticket_idx on public.ticket_comments(ticket_id, created_at);

alter table public.availability_checks enable row level security;
alter table public.agent_enrolments enable row level security;
alter table public.telemetry_samples enable row level security;
alter table public.alerts enable row level security;
alter table public.alert_events enable row level security;
alter table public.tickets enable row level security;
alter table public.ticket_comments enable row level security;
alter table public.notification_deliveries enable row level security;

revoke all on public.availability_checks, public.agent_enrolments, public.telemetry_samples,
  public.alerts, public.alert_events, public.tickets, public.ticket_comments,
  public.notification_deliveries from anon, authenticated;

grant select on public.availability_checks, public.agent_enrolments, public.telemetry_samples,
  public.alerts, public.alert_events, public.tickets, public.ticket_comments,
  public.notification_deliveries to authenticated;

create policy organisation_service_tables_select on public.availability_checks for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = availability_checks.organisation_id and m.user_id = auth.uid() and m.active));
create policy organisation_agent_select on public.agent_enrolments for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = agent_enrolments.organisation_id and m.user_id = auth.uid() and m.active));
create policy organisation_telemetry_select on public.telemetry_samples for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = telemetry_samples.organisation_id and m.user_id = auth.uid() and m.active));
create policy organisation_alert_select on public.alerts for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = alerts.organisation_id and m.user_id = auth.uid() and m.active));
create policy organisation_alert_event_select on public.alert_events for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = alert_events.organisation_id and m.user_id = auth.uid() and m.active));
create policy organisation_ticket_select on public.tickets for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = tickets.organisation_id and m.user_id = auth.uid() and m.active));
create policy organisation_ticket_comment_select on public.ticket_comments for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = ticket_comments.organisation_id and m.user_id = auth.uid() and m.active));
create policy organisation_notification_select on public.notification_deliveries for select to authenticated
  using (exists (select 1 from public.memberships m where m.organisation_id = notification_deliveries.organisation_id and m.user_id = auth.uid() and m.active));
