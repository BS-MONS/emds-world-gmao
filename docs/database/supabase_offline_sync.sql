-- Run this once in Supabase > SQL Editor.
-- The FastAPI backend stores normalized data in local SQLite and mirrors each
-- record here as JSONB. Only the backend service-role key may write this table.

create table if not exists public.gmao_records (
    table_name text not null,
    record_id text not null,
    payload jsonb not null default '{}'::jsonb,
    source_updated_at timestamptz not null default now(),
    primary key (table_name, record_id)
);

create index if not exists gmao_records_updated_at_idx
    on public.gmao_records (source_updated_at desc);

alter table public.gmao_records enable row level security;

-- No anon/authenticated policy is intentional. Supabase service-role requests
-- from FastAPI bypass RLS, while browser/mobile clients cannot read passwords
-- or operational records directly.
