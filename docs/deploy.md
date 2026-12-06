# Deploy guide (Stage 8 part 2)

**Status:** prepared, nothing deployed. Picking the host and creating accounts is the owner's step.
Free-tier facts below were checked on 2026-12-06, mostly from third-party summaries. Re-check each
provider's own pricing page on the day you sign up.

## 1. What has to run

| Piece | What it needs |
|---|---|
| Backend (FastAPI) | Python 3.13 + `uv`, about 300–500 MB RAM, a public HTTPS address |
| Database | PostgreSQL 15+ (we use 17 locally), well under 100 MB for the demo |
| Frontend (Next.js) | A Next.js host; `NEXT_PUBLIC_API_BASE_URL` is set at **build** time |

## 2. Free-tier options (no card)

| Provider | Role | Free limits (as reported) | Catch for OriginIQ |
|---|---|---|---|
| Render | Backend | 750 instance-hours / month per workspace; sleeps after 15 min idle, ~1 min to wake; 512 MB RAM | Disk is wiped on every restart/sleep, so uploaded PDFs disappear (the demo PDFs are reloaded by `prestart`). Rate-limit counts reset when it sleeps. |
| Koyeb | Backend | 1 instance, 512 MB, 0.1 vCPU; sleeps after 1 h idle | Sources disagree on whether new accounts still get it without a card. Treat as unavailable until checked. |
| Neon | Database | 1 GB storage per project, 100 compute-hours / month; compute sleeps after 5 min idle | First query after sleep is slow (a second or so). Fine for a demo. |
| Supabase | Database | 500 MB per project, 2 projects; paused after about a week of low activity | Paused demo = broken link until you resume it by hand. |
| Vercel (Hobby) | Frontend | Generous for a demo; personal, non-commercial use | A portfolio demo is non-commercial; fine. |
| Cloudflare Workers | Frontend | 100,000 requests / day, 10 ms CPU per request | Next.js needs an adapter (OpenNext / vinext); more setup than Vercel. |

**Recommendation:** Render (backend) + Neon (database) + Vercel (frontend). Three free accounts, no
card, no Docker, and each one auto-deploys from the GitHub repo. Expect a ~1 minute wait on the first
visit after a quiet period; say so in the demo invite.

## 3. Backend

**Root folder:** `backend` · **Build:** `pip install uv && uv sync --no-dev --frozen` ·
**Start:** `sh scripts/start.sh`

`scripts/start.sh` runs `python -m app.cli prestart` and then uvicorn:

1. `prestart` refuses to go on if the production settings are unsafe (same check the app runs).
2. It runs `alembic upgrade head`.
3. It creates the demo workspace and loads the demo spreadsheets, PDFs and three cases. Anything
   already there is kept, so this is safe on every start.
4. uvicorn starts with `--proxy-headers --forwarded-allow-ips "$FORWARDED_ALLOW_IPS" --no-access-log`,
   so rate limits see the visitor's address (D-033) and each request is logged once (D-034).

### Environment variables

| Variable | Value |
|---|---|
| `APP_ENV` | `production` |
| `DATABASE_URL` | Neon connection string rewritten as `postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require` |
| `ACCESS_CODE` | `python -c "import secrets; print(secrets.token_urlsafe(16))"`; share it only with demo viewers |
| `SESSION_SECRET` | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `CORS_ORIGINS` | The frontend address only, e.g. `https://originiq-demo.vercel.app` |
| `FORWARDED_ALLOW_IPS` | The host proxy's address, from the host's docs. Use `*` only if the backend cannot be reached except through that proxy. |
| `PDF_MEMORY_MB` | Leave at `1024` at first. It caps the child's *virtual* address space, which is larger than the RAM it really uses, so a low value can break every upload. Lower it only after the upload check below passes. |
| `PDF_MAX_PARALLEL` | `1` on a 512 MB instance |
| `LLM_PROVIDER` | `none` (template summary; no cost) |
| `PORT` | Usually set by the host; the script defaults to 8000 |

Keep the rest of `.env.example` at its defaults. Never paste these values into the repo.

### Check after the first deploy

```
curl https://<backend>/api/v1/health          # 200, {"status": "ok", ...}
curl https://<backend>/api/v1/workspaces      # 401: sign-in is on
curl https://<backend>/docs                   # 404: API docs are off in production
```

Then sign in through the frontend, open Case 2, upload a demo PDF (checks the child process fits in
memory), open the report.

## 4. Frontend

**Root folder:** `frontend` · **Build:** `npm run build` · Framework preset: Next.js.

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `https://<backend>/api/v1` (set before the build; changing it needs a rebuild) |

The "Demo data" banner is always on; nothing to configure.

## 5. Backups

- **Demo data** is rebuilt from the repo by `prestart` / "Reset demo data", so it needs no backup.
- **What is lost if the database is lost:** review decisions, uploads' metadata and the audit log
  made by demo viewers. For a demo that is acceptable.
- **If you want a copy anyway**, run from the laptop (PostgreSQL 17 tools are already installed):

  ```
  pg_dump --format=custom --no-owner --dbname "<Neon URL in postgresql:// form>" --file originiq-YYYY-MM-DD.dump
  ```

  Keep dump files out of the repo. Neon also has its own restore history; check how many days the
  free plan keeps before counting on it.

## 6. Cost alerts and uptime

- **Cost:** no card on any account means no surprise bill; when a free limit runs out the service
  stops (Render: suspended until next month; Neon: compute stops until next month). That is the
  "alert".
- **Uptime:** point any free uptime checker at `GET /api/v1/health` every 30–60 minutes at most.
  Pinging every few minutes keeps Render awake all month (about 744 of the 750 free hours), which
  leaves nothing for a second service. Not needed for a demo you share on request.

## 7. Known limits once deployed

- Rate limits live in one process's memory; they reset on restart or sleep (D-033).
- Uploaded PDFs are on the instance's disk and disappear on restart; viewers should use the demo cases.
- The first request after a quiet period is slow (backend wake-up + database wake-up).
- Logs go to the host's log viewer; nothing is kept beyond what the free plan stores.

## Sources (checked 2026-12-06)

- Render free tier: <https://www.runxbuild.com/blog/render-free/>, <https://www.toolpick.dev/reviews/render-review>
- Neon plans: <https://neon.com/docs/introduction/plans>, <https://neon.com/faqs/managed-postgres-databases-free-tier>
- Koyeb free tier (conflicting reports): <https://www.srvrlss.io/provider/koyeb/>, <https://snapdeploy.dev/state-of-free-hosting>
- Supabase pausing and limits: <https://supabase.com/kb/faqs/platform/free-project-pausing>, <https://supabase.com/pricing>
- Vercel Hobby: <https://convika.com/compare/vercel-hobby-commercial-use/>, <https://costbench.com/software/developer-tools/vercel/free-plan/>
- Cloudflare Workers limits: <https://developers.cloudflare.com/workers/platform/limits>
