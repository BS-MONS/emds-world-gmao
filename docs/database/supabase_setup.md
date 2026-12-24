# Supabase with automatic offline fallback

The application is **local-first**. FastAPI always reads and writes the local
SQLite database, so losing the internet does not interrupt work. Every commit
is also recorded in a durable local outbox. A background worker uploads queued
changes to Supabase when connectivity is available and retries automatically.

## 1. Create the cloud table

Create a Supabase project, open **SQL Editor**, and run
[`supabase_offline_sync.sql`](supabase_offline_sync.sql).

## 2. Configure the backend

Copy `.env.sample` to `backend/.env` and set:

```env
DATABASE_URL=sqlite:///./gmao.db
SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
SUPABASE_SERVICE_ROLE_KEY=YOUR_SERVICE_ROLE_KEY
SUPABASE_SYNC_INTERVAL_SECONDS=15
SECRET_KEY=replace-this-with-a-long-random-secret
```

Find the URL and service-role key in **Supabase Project Settings > API**. The
service-role key is a server secret: never put it in React, Expo, source control,
or any application distributed to users.

## 3. Start and verify

Start FastAPI normally. Existing SQLite records are queued once on the first
configured startup. New inserts, updates, and deletes are queued after every
successful local transaction.

After signing in, inspect `GET /api/sync/status`. Administrators and managers
can request an immediate attempt with `POST /api/sync/now`.

Example status:

```json
{
  "configured": true,
  "online": true,
  "pending": 0,
  "failed": 0,
  "oldest_pending_at": null,
  "mode": "local-first"
}
```

When Supabase or the network is unavailable, `pending` grows but all app data
remains usable in SQLite. Once online again, the worker empties the queue.
