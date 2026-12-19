# M20 Runtime Verification & Repair

## Overall status

**PARTIALLY COMPLETE — NOT VERIFIED.**

The backend environment was prepared, all 257 backend tests passed, focused M20 tests passed, the deterministic eight-brief benchmark passed on repeated runs, and disposable SQLite migration/integrity checks passed. M20 introduced no database migration or model tables.

Frontend verification is blocked: this Codex environment cannot resolve `registry.npmjs.org`, so TypeScript, production build, actual browser interaction, and desktop/tablet/mobile layout checks could not run. The branch has not been fetched or pushed. Do not treat M20 as complete until those checks and remote safety checks are completed.

## Scope and implementation

M20 adds evidence carrying intelligence for motion, functional interaction, spatial storytelling and experience composition. It integrates these recommendations with the existing M18 typography and M19 visual direction coordinator. Payloads use existing design-intelligence records, source links, human review history and audit events. No M20 SQLAlchemy model or migration was introduced.

The preview uses the returned contracts. Its spatial preview is intentionally static and identifies itself as a concept; it does not load a 3D engine. The UI and its responsive styles were not verified in a running browser during this session.

The original implementation commit for Stage G is `fb78718c667fd356a47123b2a56bf5d71f748a13`. The original final-verification documentation commit was `86ee6a59572dfbcc5a8527a5cb97e2093406b60a`.

## Environment

| Component | Observed |
| --- | --- |
| OS / architecture | Windows x64 |
| Python | 3.12.10 |
| Node.js | v24.18.1 |
| npm | 11.16.0 |
| FastAPI | 0.168.3; application import succeeded. |
| Pydantic | 2.14.4; application import succeeded. |
| SQLAlchemy | 2.1.10; source-built with the documented `DISABLE_SQLALCHEMY_CEXT=1` fallback after Windows Application Control blocked the native extension. |
| Database driver | SQLite exercised successfully. psycopg 3.3.10 is installed, but its binary wrapper is blocked by Windows Application Control (`no pq wrapper available`), so PostgreSQL connectivity was not tested. |
| Frontend dependencies | Not installed. Exact package pins were retained; lock metadata was refreshed after npm ci demonstrated missing optional platform entries and `@emnapi/runtime`. |
| Python dependency consistency | `pip check` passed. |

The backend virtual environment is `backend/.venv` and is ignored by Git. No credentials were written to tracked files. SQLAlchemy’s fallback behavior is documented in [SQLAlchemy App Control troubleshooting](../SQLALCHEMY_APP_CONTROL_BLOCK.md).

## Backend results

**Passed.** Complete suite: 257 tests.

**Passed.** Focused M20 discovery: 23 tests.

Commands, run from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p "test_m20*.py" -v
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
```

The full suite covered prior milestone modules, including review, knowledge, typography and visual-direction functionality. The application import exposed a runtime schema ordering defect; moving `BrandProfile` above the response model that references it fixed the import. M20 test fixtures also used values outside the kebab-case contract, repeated a unique record title, asserted on the wrong accessibility item, and expected a 3D capability the fixture did not declare. Those fixtures were corrected without relaxing the contracts. A new spatial test verifies explicit 2D fallback when 3D capability is absent.

## Benchmark

**Passed and reproducible.** Eight briefs cover SaaS, education, healthcare, finance, ecommerce, hospitality, professional services and creative studios. Two consecutive runner executions produced identical parsed JSON outputs.

All 11 dimensions scored 8/8 (rate 1.0): motion appropriateness, interaction quality, spatial suitability, composition, cross-domain coherence, evidence traceability, explainability, accessibility, performance awareness, responsiveness and technical feasibility. Motion category diversity was 3: `button_feedback`, `scroll_reveal` and `status_feedback`. The cases exercise both 2D fallback and 3D selection under declared capabilities.

The exact generated report is [m20_benchmark_report.v1.json](../../data/evaluations/m20_benchmark_report.v1.json). The benchmark uses synthetic internally approved in-memory records. It validates rule behavior and provenance plumbing, not production evidence, subjective design quality or measured performance.

Command:

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\run_m20_benchmark.py
```

## Frontend results

**Blocked.** `npm ci` could not resolve `registry.npmjs.org` (`ENOTFOUND`). Attempts were stopped; the resulting partial `node_modules` is ignored. `npm run typecheck` reports `tsc` is unavailable, and `npm run build` reports `next` is unavailable. These are not successful checks.

The lockfile was incomplete for the existing exact package pins: the initial clean install reported missing Next.js optional Sharp platform entries and `@emnapi/runtime`. The lockfile-only metadata was refreshed; `frontend/package.json` was not changed. The refreshed lockfile still needs a successful clean install in an environment that can reach the npm registry. Current network diagnosis: npm registry is the default `https://registry.npmjs.org/`; npm `proxy` and `https-proxy` are unset. `Resolve-DnsName registry.npmjs.org` returned Access is denied, and HTTPS returned “No such host is known.” No additional npm install retry was made. Git Bash is installed at `C:\Program Files\Git\bin\bash.exe`, but launching it from this Codex sandbox failed with `NtCreateDirectoryObject ... 0xC0000022`, so its host network path could not be tested here.

There is no lint script in `frontend/package.json`. No separate frontend unit test command is configured.

## Browser and responsive results

**Not performed / blocked.** The frontend server could not start without Next.js dependencies. No real browser interaction, screenshots, console/network inspection, reduced-motion browser run, or visual inspection was completed.

Required checks still outstanding: desktop 1440×900 and 1280×800; tablet 768×1024; mobile 390×844 and 360×800. Navigation, dashboard, creative-direction and M20 preview interactions, loading/error behavior, keyboard use, reduced motion, overflow and responsive typography remain visually unverified.

The repository has an existing browser smoke-test script, but it requires the production build and installed Next dependencies. It covers a responsive preview route and currently does not exercise the M20 creative-intelligence page or all requested viewport sizes.

## Database and migration results

**Passed.** A disposable SQLite database was upgraded from an empty file through Alembic head `0008_knowledge_evidence_classification`; `PRAGMA integrity_check` returned `ok`, and 17 tables were present. The temporary database was removed. No table name contained `m20`. This supports the implementation claim that M20 adds no database migration.

**Passed.** Existing migration/review behavior checks:
- `test_migration_0007.py`: 1 test passed.
- `test_evidence_curation.py`: 8 tests passed, including pending/review and upgrade/downgrade behavior.

M20 uses the existing approved snapshot and review-attestation filtering. M20 tests verify that pending proposals do not enter approved recommendations and that 2D fallback respects capabilities. Application import succeeded. A disposable SQLite Uvicorn server returned HTTP `200` and `{"status":"ok"}` from `/health` when the server and probe ran in the same process namespace. The earlier timeout came from probing across separate isolated shells; it did not establish backend failure or health. No production database was opened or modified. PostgreSQL behavior remains untested because the Windows security policy blocks the installed psycopg native wrapper.

## Repairs and commits

1. `264bd55` — `M20 verification: fix runtime schemas and test contracts`. Fixed the `BrandProfile` import ordering issue and invalid M20 test data/expectations; added a missing-capability spatial fallback case.
2. `273b9d2` — `M20 verification: correct benchmark scoring and fixtures`. Fixed fixture values and capability declarations, completed benchmark dimensions, and corrected technical-feasibility scoring for the deliberate 2D fallback. Added the executed report.
3. `cc1e9ef` — `Frontend: complete lock metadata for pinned Next dependencies`. Added missing lockfile optional package metadata only; left package version declarations unchanged.

## Exact verification commands

Run from the repository root unless noted:

```powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p "test_m20*.py" -v
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
.\backend\.venv\Scripts\python.exe backend\scripts\run_m20_benchmark.py
npm ci
npm run typecheck
npm run build
```

Disposable database, run from `backend/`:

```powershell
$env:DATABASE_URL='sqlite:///./m20_disposable_verify.db'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
# SQLite integrity was checked with PRAGMA integrity_check, then the disposable file was removed.
```

The npm commands are recorded as failed/blocked by unavailable registry access and missing installed executables. In Windows Git Bash on the host (outside the Codex sandbox), run this single registry check first:

```bash
getent hosts registry.npmjs.org
curl -sS -o /dev/null -w '%{http_code}\n' --connect-timeout 5 --max-time 10 https://registry.npmjs.org/-/ping
npm config get registry
npm config get proxy
npm config get https-proxy
```

If DNS and HTTPS work and the registry is the standard URL, continue from Git Bash:

```bash
cd /c/Users/HARISH/Projects/CreativeDirectory-M20/frontend
npm ci
npm run typecheck
npm run build
```

Do not set an alternate registry or disable TLS. If the host check also fails, provide its DNS, curl and npm output to the network administrator; do not repeat the install until access is restored.

## Git and remote

Repository: `C:\Users\HARISH\Projects\CreativeDirectory-M20`
Branch: `codex/m20-motion-3d-intelligence`
Starting M20 implementation HEAD: `86ee6a59572dfbcc5a8527a5cb97e2093406b60a`.

The original OneDrive checkout was not used. The virtual environment, Python caches and frontend `node_modules` are ignored. The benchmark report is an intentional tracked evaluation artifact. The remote branch has not been fetched or pushed because local completion criteria are not met; no force-push or merge was attempted.

**The verification documentation is committed separately after the three repair commits. The final HEAD and Git status are reported in the completion response.**

## Next action

After the host Git Bash network check succeeds, run the listed frontend commands. Then start the backend with a disposable SQLite URL and safe local test credentials, confirm `/health` returns HTTP 200, and start Next.js. Open `/creative-intelligence` in a real browser, exercise recommendations, 2D fallback and reduced-motion behavior, and inspect network/console output at 1440×900, 1280×800, 768×1024, 390×844 and 360×800. Record each actual result here. After all required checks pass, fetch the remote branch, verify it is a fast-forward, and push normally. If any check remains blocked or fails, keep the status **PARTIALLY COMPLETE — NOT VERIFIED**.
