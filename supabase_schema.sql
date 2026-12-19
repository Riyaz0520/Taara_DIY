-- TAARAA OS Unified Supabase Postgres Schema & Storage Setup
-- Run this once in Supabase SQL Editor (Project: merscfrtbbufafegohcl)
-- Mirrors all interconnected stakeholder modules, workflows, proofs, users, wallet ledger, and audit events.

-- 1. Ensure public Storage bucket "TaaraOS" exists + Storage policies
insert into storage.buckets (id, name, public)
values ('TaaraOS', 'TaaraOS', true)
on conflict (id) do update set public = true;

-- Allow full Storage operations on the TaaraOS bucket (supports both secret & publishable keys)
drop policy if exists "TaaraOS public select" on storage.objects;
create policy "TaaraOS public select" on storage.objects
  for select using (bucket_id = 'TaaraOS');

drop policy if exists "TaaraOS public insert" on storage.objects;
create policy "TaaraOS public insert" on storage.objects
  for insert with check (bucket_id = 'TaaraOS');

drop policy if exists "TaaraOS public update" on storage.objects;
create policy "TaaraOS public update" on storage.objects
  for update using (bucket_id = 'TaaraOS') with check (bucket_id = 'TaaraOS');

drop policy if exists "TaaraOS public delete" on storage.objects;
create policy "TaaraOS public delete" on storage.objects
  for delete using (bucket_id = 'TaaraOS');

-- 2. Interconnected 5-Stage Board Workflows (Fabricator -> Printer -> Logistics -> Installer -> Proof Runner)
create table if not exists public.taaraa_board_workflows (
  campaign_id text primary key,
  job_code text not null default '',
  campaign_name text not null default '',
  brand_name text not null default '',
  progress integer not null default 0,
  active_role text not null default 'fabricator',
  status text not null default 'Scheduled',
  steps_json jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

-- 3. Stakeholder Profiles & Module Workspaces
create table if not exists public.taaraa_stakeholders (
  role text primary key,
  business_name text not null default '',
  nizam_id text not null default '',
  wallet_balance numeric(12, 2) not null default 0,
  profile_json jsonb not null default '{}'::jsonb,
  jobs_json jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

-- 4. Registered Stakeholder Accounts
create table if not exists public.taaraa_stakeholder_users (
  email text primary key,
  password_hash text not null,
  role text not null,
  label text not null default '',
  business_name text not null default '',
  nizam_id text not null default '',
  mobile text not null default '',
  address text not null default '',
  pincode text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 5. Verified Dual Proofs across all 5 Modules
create table if not exists public.taaraa_proofs (
  id text primary key,
  role text not null,
  slot integer not null default 1,
  campaign_id text not null default '',
  job_code text not null default '',
  image_url text not null default '',
  is_supabase boolean not null default true,
  note text not null default '',
  created_at timestamptz not null default now()
);
create index if not exists idx_taaraa_proofs_campaign_role on public.taaraa_proofs (campaign_id, role);

-- 6. Cross-Module Wallet Transactions & Settlements
create table if not exists public.taaraa_wallet_transactions (
  id text primary key,
  role text not null,
  tx_type text not null default 'credit',
  amount numeric(12, 2) not null default 0,
  balance_after numeric(12, 2),
  job_code text not null default '',
  note text not null default '',
  status text not null default 'Completed',
  created_at timestamptz not null default now()
);
create index if not exists idx_taaraa_wallet_role_created on public.taaraa_wallet_transactions (role, created_at desc);

-- 7. Proof Runner & Field Issue Reports
create table if not exists public.taaraa_issue_reports (
  id text primary key,
  role text not null default 'proof-runner',
  campaign_id text not null default '',
  job_code text not null default '',
  asset_code text not null default '',
  issue_type text not null default '',
  description text not null default '',
  photo_url text not null default '',
  payout_amount numeric(12, 2) not null default 0,
  reported_by text not null default '',
  status text not null default 'Reported',
  created_at timestamptz not null default now()
);

-- 8. Unified Cross-Module Audit & Handoff Event Stream
create table if not exists public.taaraa_workflow_events (
  id text primary key,
  event_type text not null,
  role text,
  campaign_id text,
  job_code text,
  brand text,
  details_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists idx_taaraa_events_created on public.taaraa_workflow_events (created_at desc);
