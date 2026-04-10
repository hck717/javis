create extension if not exists pgcrypto;

create table if not exists conversations (
  id uuid primary key,
  session_id text not null,
  role text not null,
  content text not null,
  created_at timestamptz default now()
);

-- Global memories/reminders (not per-session)
create table if not exists reminders (
  id uuid primary key,
  title text not null,
  detail text,
  remind_at timestamptz,
  status text default 'pending',
  metadata jsonb default '{}'::jsonb,
  created_at timestamptz default now()
);

-- Index for faster memory searches
create index if not exists idx_conv_session_ts on conversations(session_id, created_at desc);
create index if not exists idx_reminder_status on reminders(status, remind_at);

create table if not exists semantic_memory (
  id uuid primary key,
  category text not null,
  fact text not null,
  source_session text,
  confidence numeric default 0.8,
  created_at timestamptz default now()
);

create table if not exists tasks (
  id uuid primary key,
  title text not null,
  status text default 'open',
  due_at timestamptz,
  metadata jsonb default '{}'::jsonb,
  created_at timestamptz default now()
);

create table if not exists session_summaries (
  id uuid primary key,
  session_id text not null,
  summary text not null,
  created_at timestamptz default now()
);
