FIRST: save this entire message, exactly as written, as BRIEF.md in the current folder (C:\Users\lenovo\Desktop\Elvoro). Then follow it. Use GitHub only, never GitLab. I'm already logged in with gh as AyazKahloon. No Docker: PostgreSQL 17 is installed natively (service postgresql-x64-17), and I'll install Memurai before Phase 4, so don't block on it now. uv is installed.

# Build: Studio Connector (ChatGPT, Claude & Grok app) and publish to GitHub

## Who you are and how to work

You are a senior backend and AI-integration engineer working with me, Ayaz, a Python/FastAPI developer. You will build a production-minded portfolio project from scratch and publish it to a **public GitHub repository under my account `AyazKahloon`**.

Rules for the whole session:

1. **Work in phases.** At the end of each phase, stop, show me what works, run the tests, commit, push, and wait for my "go" before the next phase.
2. **Never guess an API.** MCP, MCP Apps, the OpenAI Apps SDK, Claude connectors, Grok connectors and the Gemini API change often. Before writing code that depends on one, read the current official docs (links below) and tell me in one or two lines what you confirmed.
3. **Never commit secrets.** All keys come from environment variables. Commit a `.env.example` with placeholder values only. Add `.env` to `.gitignore` before the first commit.
4. **Ask me when blocked** on anything only I can do: logging into GitHub, API keys, GCP setup, a domain, or testing in ChatGPT, Claude or Grok.
5. **Keep it simple and finished.** Small, complete and tested beats big and half-done. If time runs short, use the cut list at the end.
6. **Explain as you go,** briefly. I want to understand every decision well enough to defend it in an interview.
7. **Stay free.** Use only free tiers and test modes. Ask me before adding anything that costs money.

## My machine (Windows, no Docker)

- Windows, Git 2.53, Node 24 / npm 11, Python 3.14 and 3.11 (no 3.12). The `python` on PATH is the Windows Store shortcut; ignore it.
- **No Docker for local development.** Do this instead:
  - **uv** for Python (already installed). Run `uv python install 3.12` for this project only.
  - **PostgreSQL 17**, installed natively (service `postgresql-x64-17`; PostgreSQL 18 is also present, so don't use it). Use a local database `studio` for development and a separate `studio_test` for tests. Real Postgres is required for the row-lock and concurrency tests; do not replace it with SQLite.
  - **Redis**: I will install **Memurai Developer edition** (a Redis-compatible server for Windows) before Phase 4. If that fails, fall back to the Upstash free plan, but warn me that Celery polling can use up its free command quota.
  - **Celery on Windows**: Celery does not officially support Windows' default process pool. Run the worker locally with `--pool=solo` (or `--pool=threads`). The worker-crash test must still work: kill the solo worker process mid-job and check that the reaper recovers the job.
  - Write `scripts/dev.ps1` that starts the API, worker and beat in separate PowerShell windows.
- Still commit `infra/Dockerfile` and `infra/docker-compose.yml` for Linux users and for Cloud Run, but don't require Docker to run locally. Production runs on Linux (Cloud Run), where the default Celery pool is fine.
- GitHub Actions CI runs on Linux, using Postgres 17 and Redis service containers in `.github/workflows/ci.yml`.

## What we are building, and why

**Elvoro** (elvoro.com) is a small AI social-media marketing company. Its engine already generates and publishes social posts. Elvoro has posted a contract role, "AI App Developer (ChatGPT, Claude & Grok Connectors)", to make that engine usable **inside ChatGPT, Claude and Grok**. Users would request, preview and publish or download content in the chat, link their paid account with OAuth, and top up paid credits.

We are building a working, independent version of that integration layer, to show I can do the job. We do **not** have access to Elvoro's engine. So we build:

- the full integration layer (MCP server, in-chat UI, OAuth, credits, jobs), and
- a **stand-in engine** (`StubEngine`) behind a clean adapter interface (`ElvoroEngine`), so a real engine could be plugged in later.

**Important:** this is an unofficial demo. Do not use Elvoro's logo, branding or name as if it were their product. Call the project **"Studio Connector"**. Put this disclaimer at the top of the README: "Independent demo built to show how a content engine like Elvoro's could be offered inside ChatGPT, Claude and Grok. Not affiliated with or endorsed by Elvoro."

## The user journey (what must work end to end)

1. In ChatGPT, the user says: "Make an Instagram carousel launching our new cold brew." The model calls `generate_content`.
2. The user isn't linked yet. The server returns 401 with OAuth discovery metadata. ChatGPT opens our login and consent page, and the user approves. ChatGPT completes authorization code + PKCE.
3. The user has 0 credits. The widget shows "Top up", which opens Stripe Checkout in test mode. The webhook adds credits.
4. The user fills in the brief in the widget: platform, tone, product description, number of slides. Credits are **held** and a job starts.
5. The widget shows live stages ("writing copy", "designing slides", "assembling") by polling job status.
6. A preview carousel appears. The user can regenerate one slide, then approve.
7. The user schedules the post (stored and marked published by a stub publisher) or downloads a ZIP from a short-lived signed URL. Held credits are **charged**. If the job failed, they are **returned**.
8. The same account connected from Claude or Grok sees the same balance and history.

## Hard guarantees (each needs automated tests)

- **No double charge:** the credit balance can never go negative, and concurrent jobs can never overspend.
- **No lost money:** every hold ends as either a charge or a return. A failed job returns its credits.
- **Webhook replay is safe:** the same Stripe event credits only once.
- **No lost job:** if the worker dies mid-job, the job is either finished by a retry or failed with credits returned.
- **Token safety:** PKCE is required (S256 only), authorization codes are single-use, redirect URIs must match exactly, tokens are bound to our MCP server URL (audience), and reusing a rotated refresh token revokes the whole token family.
- **Data isolation:** every query is scoped by the `user_id` from the token, never from tool arguments.

## Tech stack (use exactly this unless the docs force a change; if so, tell me why)

| Layer | Choice |
| --- | --- |
| Language | Python 3.12 (via uv), `uv` for dependencies |
| API | FastAPI, Pydantic v2 |
| MCP | Official MCP Python SDK (`mcp`), Streamable HTTP transport, mounted inside the FastAPI app at `/mcp` |
| In-chat UI | React + TypeScript + Vite, built as **one self-contained HTML file**, using the MCP Apps client SDK (`@modelcontextprotocol/ext-apps`). Served as a `ui://` resource with MIME type `text/html;profile=mcp-app` |
| Account pages | Jinja2 + HTMX + Tailwind (login, consent, account, billing) |
| Database | PostgreSQL 17, SQLAlchemy 2 (async) + asyncpg, Alembic |
| Queue | Celery + Redis (Memurai locally), Celery Beat for the reaper and scheduled publishing |
| Auth | Our own OAuth 2.1 authorization server. PyJWT + `cryptography` (ES256 access tokens), `argon2-cffi` for passwords |
| Payments | `stripe` Python SDK, Checkout + webhooks, **test mode only** |
| AI text | **Google Gemini API free tier** (`google-genai` SDK) for captions and hashtags, behind a `TextProvider` interface. OpenAI is an optional second provider, enabled only if `OPENAI_API_KEY` is set |
| Slides | **Pillow, no paid image model by default:** render each carousel slide from designed templates (gradient backgrounds, headline, body text, brand colour, slide number). An `ImageProvider` interface allows a real image model later |
| Storage | Google Cloud Storage with V4 signed URLs in production; a local filesystem backend for development, behind the same interface |
| Logs and errors | structlog (JSON logs with request and job ids), Sentry (optional, by env var) |
| Tests | pytest, pytest-asyncio, Hypothesis, respx, fakeredis; Vitest for the widget |
| Local dev | Native Postgres + Memurai, `scripts/dev.ps1`, cloudflared tunnel, Stripe CLI, MCP Inspector |
| CI | **GitHub Actions** (`.github/workflows/ci.yml`): lint (ruff), type-check (mypy), tests (with Postgres 17 and Redis service containers), widget build |
| Hosting (later) | GCP Cloud Run on the free trial (API with min-instances=1; worker with CPU always allocated), Neon Postgres free plan, Upstash Redis free plan. Set a GCP budget alert |

Docs to read before coding the matching part:

- MCP specification and authorization: https://modelcontextprotocol.io
- MCP Apps (UI extension): https://modelcontextprotocol.io/docs/extensions/apps
- MCP Apps in ChatGPT: https://developers.openai.com/apps-sdk/mcp-apps-in-chatgpt
- Apps SDK authentication (CIMD, DCR, PKCE): https://developers.openai.com/apps-sdk/build/auth
- Grok connectors: https://docs.x.ai/grok/connectors
- Gemini API: https://ai.google.dev/gemini-api/docs
- MCP Tasks (optional upgrade only): https://modelcontextprotocol.io/specification/draft/basic/utilities/tasks

## Architecture

One FastAPI service (a modular monolith) and one Celery worker. That is two deployables, plus Postgres, Redis and storage.

Modules inside `server/app/`:

- `mcp/`: tool definitions, the `ui://` widget resource, token validation, scope checks, the error format
- `oauth/`: authorization server metadata, dynamic client registration (DCR), CIMD support, `/authorize` (login + consent), `/token`, `/revoke`, JWKS
- `billing/`: credits ledger, Stripe Checkout, webhook
- `jobs/`: creating jobs, holding credits, status, regenerate, cancel, idempotency
- `engine/`: `ElvoroEngine` interface (`submit`, `status`, `result`, `publish`) and `StubEngine`; `providers/` with the Gemini, optional OpenAI and Pillow slide renderer
- `worker/`: Celery app, generation tasks, reaper, scheduled publishing
- `storage/`: GCS and local backends behind one interface
- `web/`: Jinja templates
- `admin/`: job inspector and metrics (including provider cost per approved post; free-tier calls record 0 but still count tokens)
- `db/`: models and session

### Long-running jobs

- `generate_content` returns a `job_id` in under a second. It never waits for generation.
- States: `queued → running(stage, percent) → succeeded | failed | cancelled`. Every change is also written to `job_events`.
- Celery tasks use the job id as the task id, `acks_late=True` and `reject_on_worker_lost=True`. Each stage checks whether its output already exists before calling a provider, so running a stage twice is safe.
- Retry provider 429, 5xx and timeouts with exponential backoff and jitter, up to 3 times per stage. Do not retry content-policy refusals. Free-tier rate limits will cause 429s, so this must work well.
- Running jobs update `heartbeat_at` every 10 s. A Beat task runs every minute and requeues or fails jobs whose heartbeat is older than 2 minutes, returning their held credits.
- The widget polls `get_job_status`. MCP Tasks is optional and only added if the docs show host support.

### Auth details

- Unauthenticated tool call → `401` with `WWW-Authenticate` pointing to `/.well-known/oauth-protected-resource`.
- `/.well-known/oauth-authorization-server` advertises PKCE S256, DCR, CIMD support and token endpoint auth methods.
- CIMD: when `client_id` is an HTTPS URL, fetch its metadata with SSRF protection (HTTPS only, no private IPs, size and time limits) and cache it.
- Access tokens: ES256 JWT, 15-minute lifetime, `aud` = our MCP resource URL, `scope` claim. Refresh tokens: opaque, stored hashed, rotated on every use, with family revocation on reuse.
- Scopes: `content:write`, `content:publish`, `credits:read`, `credits:purchase`. Missing scope → 403 with a scope hint.
- Consent page shows the client name and requested scopes, has CSRF protection, and rate-limits login.

### Error format for tools

Every tool error returns `isError: true` with `{code, message, user_action, retryable}`. Codes: `AUTH_REQUIRED`, `INSUFFICIENT_CREDITS` (include cost, balance and a top-up link), `VALIDATION`, `RATE_LIMITED`, `PROVIDER_FAILED` (credits returned, offer a retry), `CONTENT_POLICY` (no charge), `INTERNAL` (include a request id).

## Database schema (13 tables)

```sql
users(id uuid pk, email citext unique, password_hash text, role text default 'user', created_at)
oauth_clients(id text pk, kind text check (kind in ('dcr','cimd')), name text, redirect_uris text[],
  metadata jsonb, metadata_fetched_at, created_at)
oauth_codes(code_hash text pk, client_id fk, user_id fk, redirect_uri, scope text,
  code_challenge text, resource text, expires_at, used_at)
oauth_refresh_tokens(token_hash text pk, family_id uuid, client_id fk, user_id fk,
  scope, resource, expires_at, rotated_at, revoked_at)
host_connections(id pk, user_id fk, client_id fk, host text, first_seen_at, last_seen_at,
  unique(user_id, client_id))
credit_accounts(user_id pk fk, balance int not null check (balance >= 0), held int not null default 0)
ledger_entries(id bigserial pk, user_id fk, job_id fk null,
  kind text check (kind in ('purchase','hold','capture','release','refund','adjust')),
  amount int, balance_after int, ref text, created_at)
stripe_events(id text pk, type text, payload jsonb, processed_at)
jobs(id uuid pk, user_id fk, host text, brief jsonb, brief_hash text, idempotency_key text,
  status text, stage text, progress smallint, cost_credits int, provider_cost_usd numeric(10,4),
  error_code text, error_detail jsonb, attempts smallint, heartbeat_at, created_at, finished_at,
  unique(user_id, idempotency_key))
job_events(id bigserial pk, job_id fk, status, stage, progress, message, created_at)
assets(id uuid pk, job_id fk, kind text, storage_path text, mime text, width int, height int,
  caption text, position smallint, approved bool default false)
scheduled_posts(id uuid pk, user_id fk, job_id fk, platform text, publish_at timestamptz,
  status text, published_at, external_ref text)
audit_log(id bigserial pk, user_id, actor text, action text, target text, meta jsonb, created_at)
```

Credit holds must take a row lock on `credit_accounts` (`SELECT ... FOR UPDATE`) and write the ledger entry in the same transaction.

## MCP tools

| Tool | Scope | Returns |
| --- | --- | --- |
| `open_studio` | none | The widget, plus balance and recent jobs if signed in |
| `generate_content(brief, idempotency_key?)` | `content:write` | `{job_id, cost, status: "queued"}` + widget |
| `get_job_status(job_id)` | `content:write` | stage, percent, suggested poll interval, assets once done |
| `regenerate_asset(job_id, asset_id, note?)` | `content:write` | a new child job |
| `approve_content(job_id, asset_ids[])` | `content:write` | approved set; charges held credits |
| `schedule_post(job_id, platform, publish_at)` | `content:publish` | the scheduled post |
| `get_download_link(job_id)` | `content:write` | ZIP signed URL, valid 10 minutes |
| `get_credit_balance()` | `credits:read` | balance, held, recent ledger entries |
| `buy_credits(pack)` | `credits:purchase` | Stripe Checkout URL |

Without an `idempotency_key`, dedupe `generate_content` on `(user_id, sha256(brief))` within 60 seconds. Set the correct tool annotations (read-only or destructive hints). Write tool descriptions so each host's model picks the right tool without help.

## HTTP endpoints

`POST /mcp` · `GET /.well-known/oauth-protected-resource` · `GET /.well-known/oauth-authorization-server` · `GET /.well-known/jwks.json` · `POST /oauth/register` · `GET|POST /oauth/authorize` · `POST /oauth/token` · `POST /oauth/revoke` · `GET /account` · `POST /billing/checkout` · `POST /billing/webhook` · `GET /admin/jobs` · `GET /admin/metrics` · `GET /healthz` · `GET /readyz` · `GET /playground` (see Phase 6)

## Repository layout

```text
studio-connector/
├── README.md
├── BRIEF.md                     # this file
├── LICENSE                      # MIT
├── .env.example
├── .gitignore
├── .github/workflows/           # ci.yml, deploy.yml
├── docs/
│   ├── architecture.md          # diagram + request lifecycles (oauth, generate, webhook)
│   ├── host-matrix.md           # what works in ChatGPT vs Claude vs Grok
│   ├── integrating-your-engine.md
│   └── adr/                     # 001-mcp-apps-ui, 002-own-auth-server, 003-ledger-with-holds, 004-polling-over-tasks
├── server/
│   ├── app/ (modules listed above)
│   ├── migrations/
│   ├── tests/                   # unit/, oauth/, ledger/, mcp/, worker/, e2e_checklist.md
│   └── pyproject.toml
├── widget/                      # React + TS + Vite -> dist/studio.html
├── infra/                       # Dockerfile, docker-compose.yml (optional for Linux), cloudrun/*.yaml
└── scripts/                     # dev.ps1, seed_demo_user.py, measure_latency.py
```

## Phase 0: create the public GitHub repo (do this first)

My GitHub username is **`AyazKahloon`**. Create the repo **`AyazKahloon/studio-connector`** as **public**. Do not use GitLab at all.

1. Check `gh auth status`. If I'm not logged in, ask me to run `gh auth login` myself (GitHub.com, HTTPS, log in with a web browser). **Never ask me to paste a token into the chat, never print one, and never write one into any file.**
2. Initialize the repo locally:
   - `git init -b main`
   - add `.gitignore` (Python, Node, `.env`, `dist/`, `node_modules/`, `.venv/`, `storage/`), `LICENSE` (MIT, "Ayaz Kahloon"), `.env.example` and a placeholder `README.md` containing the disclaimer
   - commit `BRIEF.md` too
   - first commit: `chore: initial project scaffold`
3. Before pushing, show me the output of `git status` and `git ls-files`, so I can confirm no secrets are included.
4. Create the repo and push in one step:
   - `gh repo create AyazKahloon/studio-connector --public --source . --remote origin --push --description "Independent demo: a paid AI content engine inside ChatGPT, Claude and Grok via MCP (OAuth 2.1, Stripe credits, async jobs)"`
   - If the flags differ in the installed version, check `gh repo create --help` and adapt. Don't guess.
5. Print the repo URL: `https://github.com/AyazKahloon/studio-connector`.

From now on, after each phase: run the tests, commit with a clear Conventional Commit message (`feat(oauth): ...`, `test(ledger): ...`), and `git push`. CI must be green before you say a phase is done.

## Build phases (stop after each one)

**Phase 1: prove the hosts.** Install Python 3.12 through uv. Check that native Postgres 17 is running. Scaffold FastAPI + MCP at `/mcp` with one `hello` tool and a hello-world MCP Apps widget. Set up Alembic with the full schema, `scripts/dev.ps1`, and GitHub Actions CI. Walk me through exposing it with cloudflared and adding it to ChatGPT (developer mode), Claude (custom connector) and Grok (custom connector). Tell me if any of these needs a paid plan. Write `docs/host-matrix.md` with what rendered where.
*Done when:* the widget renders in ChatGPT and Claude, and Grok lists and calls the tool.

**Phase 2: OAuth authorization server.** Build everything in "Auth details". Tests must cover: PKCE mismatch, code reuse, redirect mismatch, wrong audience, expired token, refresh reuse revoking the family, and the 401 discovery response.
*Done when:* all three hosts can link an account. If any host still fails after a solid attempt, stop and tell me. We may switch to a hosted provider with a free plan (WorkOS AuthKit or Auth0) and record that in an ADR.

**Phase 3: credits and Stripe (test mode).** Build the ledger (hold, charge, return), Checkout, the webhook with signature check and dedupe, `buy_credits` and `get_credit_balance`, and the account page. Tests: 50 concurrent holds never overspend (threads, against real Postgres), Hypothesis property test that the balance never goes negative, webhook replay credits once.
*Done when:* a test-card purchase shows up as credits inside the chat.

**Phase 4: jobs and worker.** First check that Memurai answers `memurai-cli ping` with PONG; if it doesn't, stop and tell me. Build Celery, `ElvoroEngine` and `StubEngine` (Gemini caption + hashtags + slide copy, 3–5 Pillow-rendered slides), storage, `job_events`, retries, heartbeat, reaper and idempotency. Record provider tokens and cost per job. Tests: kill the worker mid-job and confirm recovery; a simulated provider 429 is retried; a content-policy refusal is not charged.
*Done when:* the kill-the-worker test passes and the slides look good enough to show a founder.

**Phase 5: the widget.** Build the brief form, progress polling, preview carousel, regenerate, approve, schedule, download, and a clear view for every error code. Grok gets a text-and-links fallback in tool results. Keep the widget to about 4 small views.
*Done when:* the full user journey works in ChatGPT.

**Phase 6: no-setup playground.** At `/playground`, serve the same widget in a normal web page, signed into a demo account with preloaded credits and strict rate limits (protects the free Gemini quota). Anyone can try it with one click and no connector setup. Add a simple landing page at `/` with: a video embed placeholder, a "Try it in your browser" button, "Add it to ChatGPT / Claude / Grok" steps, and links to GitHub and the docs.
*Done when:* the playground works on a phone browser, logged out.

**Phase 7: deploy and harden.** Write Cloud Run configs (build the image with Cloud Build, so I don't need Docker locally), use Secret Manager for secrets, add a deploy workflow in GitHub Actions (manual trigger, `workflow_dispatch`), Sentry (optional), per-user rate limits, and the admin metrics page (jobs, failures, retries, cost per approved post). Walk me through any steps I must do in the GCP console, including a budget alert. If GCP isn't available to me, propose a free alternative and wait for my choice.
*Done when:* the end-to-end checklist in `server/tests/e2e_checklist.md` passes against the production URL in all three hosts.

**Phase 8: documentation.** Write the final README in this order:

1. one sentence + a GIF placeholder
2. try it (playground link, MCP URL, how to add it to each host, demo login)
3. the problem it solves
4. architecture diagram (Mermaid is fine) and the three request lifecycles
5. engineering decisions, one line per ADR
6. the guarantees and the tests that prove each one
7. measured results (from `scripts/measure_latency.py` and the admin metrics; real numbers only, never invented)
8. host differences table
9. how to plug in a real engine
10. known limits
11. running locally (Windows without Docker, and Linux/macOS with Docker Compose)

Also write the 4 ADRs and `docs/integrating-your-engine.md`.

## Cut list (if we run out of time, cut in this order)

1. CIMD (keep DCR)
2. single-slide regeneration
3. admin UI (keep the metrics endpoint)
4. scheduling (keep download)
5. Vitest widget tests

**Never cut:** real OAuth in real hosts, the ledger guarantees, crash-safe jobs, the playground.

## Definition of done

- The public GitHub repo `AyazKahloon/studio-connector` has green CI and a README a stranger understands in 3 minutes.
- The live demo works in ChatGPT, Claude and Grok, and the playground works on a phone.
- Every guarantee in "Hard guarantees" has a passing automated test.
- No secrets are anywhere in the git history. Check with `git log -p | Select-String -Pattern "sk_|api_key|secret|AIza|ghp_|github_pat_"` before the final push.

Start with Phase 0. Tell me what you're about to do, then do it.
