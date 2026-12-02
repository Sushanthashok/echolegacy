# EchoLegacy — Production Deployment Guide (Phase 4)

EchoLegacy supports both local development (`SQLite` + local disk) and public multi-family internet deployment (`PostgreSQL` + `Cloudflare R2` / `AWS S3` + HTTPS).

---

## 1. Option A: Docker + PostgreSQL + HTTPS (VPS / Cloud VM)

1. Point your domain (`echolegacy.yourdomain.com`) `A` record to your server IP.
2. Copy `.env.example` to `.env` and fill in production secrets:
   - `APP_ENV=production`
   - Strong `APP_SECRET_KEY`, `JWT_SECRET_KEY`, and `POSTGRES_PASSWORD`
   - `DOMAIN=echolegacy.yourdomain.com`
   - `ALLOWED_ORIGINS=https://echolegacy.yourdomain.com`
   - `GEMINI_API_KEY=<your key>` and `LLM_PROVIDER=gemini`
   - Optional Cloudflare R2 / S3 credentials (`STORAGE_BACKEND=s3`, `S3_BUCKET`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`)
3. Start the production HTTPS stack (Caddy automatically provisions Let's Encrypt TLS certificates):
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
   ```
4. Verify readiness:
   ```bash
   curl https://echolegacy.yourdomain.com/api/health/ready
   ```

---

## 2. Option B: Managed Cloud Deploy (Render + Cloudflare R2)

1. Push the repository to GitHub.
2. Connect it in Render using [render.yaml](../render.yaml) to create:
   - `echolegacy-db` (Managed PostgreSQL)
   - `echolegacy-api` (Backend Docker service)
   - `echolegacy-web` (Frontend Nginx service)
3. Create a private Cloudflare R2 bucket (e.g., `echolegacy-archive`) and add the R2 S3 API keys to `echolegacy-api`:
   - `STORAGE_BACKEND=s3`
   - `S3_BUCKET=echolegacy-archive`
   - `S3_ENDPOINT_URL=https://<ACCOUNT_ID>.r2.cloudflarestorage.com`
   - `S3_REGION=auto`
   - `S3_ACCESS_KEY_ID=...`
   - `S3_SECRET_ACCESS_KEY=...`
4. Notice: Keep the R2 bucket **private**. EchoLegacy verifies JWT + `family_id` membership on every `/stories/{id}/audio` and `/media/{id}/file` request before streaming or issuing short-lived presigned URLs.

---

## 3. Migrating Existing SQLite Data to PostgreSQL

To copy existing families, users, stories, timeline milestones, tree nodes, comments, and media metadata from your local `echolegacy.db` into PostgreSQL:

```bash
cd backend
python scripts/migrate_sqlite_to_postgres.py \
  --source sqlite:///./echolegacy.db \
  --target postgresql://echolegacy:YOUR_PASSWORD@YOUR_HOST:5432/echolegacy
```

The migration script is idempotent—existing primary keys are skipped safely if re-run.

---

## 4. Seeding Demo Families & Cloud Media Directly to Neon / Cloudflare R2

If you deploy to a fresh cloud PostgreSQL database (Neon or Render Postgres) + private Cloudflare R2 bucket and want to populate the 3 sample families (Nair, Mehta, Rossi) with spoken WebM audio, synced transcripts, timelines, family trees, and archival photos:

1. Point `DATABASE_URL` to your cloud PostgreSQL URL and set `STORAGE_BACKEND=s3` + R2 credentials in your shell (or Render Shell).
2. Run migrations and the idempotent seeder:
   ```bash
   cd backend
   alembic upgrade head
   SEED_ADMIN_PASSWORD="<STRONG_ADMIN_PASSWORD>" python -m scripts.seed_sample_data
   ```
   All 11 audio clips and 9 archival photographs are uploaded directly to your private R2 bucket and linked in PostgreSQL.

3. **Production Login & Admin Safety**:
   - Quick demo login buttons on `/login` are automatically hidden in production builds unless `VITE_ENABLE_DEMO_LOGINS=true` is explicitly set at frontend build time.
   - `DELETE /admin/delete-all-data` returns `403 Forbidden` when `APP_ENV=production` unless `ALLOW_ADMIN_PURGE_ALL=true` is set.
