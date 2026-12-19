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
| Frontend dependencies | Host `npm ci` passed on Next.js 16.4.0 (27 packages added, 28 audited). A critical audit finding prompted a targeted exact pin and lock update to 16.5.3 in commit `21487e4`; a clean install on 16.5.3 remains unverified. |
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

**Passed on the previous, vulnerable pin (Next.js 16.4.0):** host `npm ci` completed (27 packages added, 28 audited); `npm run typecheck` passed; `npm run build` passed. The first build warned that Next.js selected `C:\Users\HARISH\package-lock.json` outside the repository. Setting `turbopack.root` to `process.cwd()` in `frontend/next.config.ts` fixed the workspace selection; typecheck and production build were rerun successfully with no such warning.

**Security issue found; fix pending clean install.** The host audit for Next.js 16.4.0 reported one critical vulnerability spanning ten Next.js advisories. The official Next.js December security release identifies 16.5.2 as its patched 16.x release; npm's audit recommended 16.5.3. The exact `next` pin is now 16.5.3, and the lockfile now resolves `node_modules/next` to 16.5.3. This is a targeted security update, with React/React DOM and other package pins unchanged. See the [Next.js security release](https://nextjs.org/blog/december-2026-security-release), [critical image optimization advisory](https://github.com/advisories/GHSA-2464-fhr4-w9xw), and [Next.js 16.5.3 release](https://github.com/vercel/next.js/releases/tag/v16.5.3).

**Pending.** The sandbox could not reach the npm registry; one elevated `npm install` attempt stalled and was interrupted. During this continuation Computer Use found no open Git Bash window, and the Windows helper blocked launching `C:\Program Files\Git\git-bash.exe` with “product policy blocks this app.” No host install or post-upgrade audit/check output was available. In the sandbox, `npm ls next --depth=0` reports an invalid/missing install because `node_modules/next` is absent. Do not count install, clean install, audit on 16.5.3, typecheck, or build on 16.5.3 as passed until actual results are provided. The earlier offline audit cache showed zero findings and is not authoritative; only host `npm audit` output can verify the upgrade.

There is no lint script in `frontend/package.json`. No separate frontend unit test command is configured.

## Database and migration results

**Passed.** A disposable SQLite database was upgraded from an empty file through Alembic head `0008_knowledge_evidence_classification`; `PRAGMA integrity_check` returned `ok`, and 17 tables were present. The temporary database was removed. No table name contained `m20`. This supports the implementation claim that M20 adds no database migration.

**Passed.** Existing migration/review behavior checks:
- `test_migration_0007.py`: 1 test passed.
- `test_evidence_curation.py`: 8 tests passed, including pending/review and upgrade/downgrade behavior.

M20 uses the existing approved snapshot and review-attestation filtering. M20 tests verify that pending proposals do not enter approved recommendations and that 2D fallback respects capabilities. Application import succeeded. A disposable SQLite Uvicorn server returned HTTP `200` and `{"status":"ok"}` from `/health` in a same-process probe. In the current host run, Chrome also loaded `http://127.0.0.1:8125/health` and displayed `{"status":"ok"}`. The earlier timeout came from probing across separate isolated shells; it did not establish backend failure or health. No production database was opened or modified. PostgreSQL behavior remains untested because the Windows security policy blocks the installed psycopg native wrapper.

## Repairs and commits

1. `264bd55` — `M20 verification: fix runtime schemas and test contracts`. Fixed the `BrandProfile` import ordering issue and invalid M20 test data/expectations; added a missing-capability spatial fallback case.
2. `273b9d2` — `M20 verification: correct benchmark scoring and fixtures`. Fixed fixture values and capability declarations, completed benchmark dimensions, and corrected technical-feasibility scoring for the deliberate 2D fallback. Added the executed report.
3. `cc1e9ef` — `Frontend: complete lock metadata for pinned Next dependencies`. Added missing lockfile optional package metadata only; left package version declarations unchanged.
4. `21487e4b4b260fe600b0b9dc4f68a56a34950650` — `Frontend: pin patched Next.js and scope Turbopack root`. Set the Turbopack root to the frontend directory and updated the exact Next.js pin and lockfile to 16.5.3 after the critical audit finding. Post-upgrade installation and verification remain pending.

## Exact verification commands

Run from the repository root unless noted:

```powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p "test_m20*.py" -v
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
.\backend\.venv\Scripts\python.exe backend\scripts\run_m20_benchmark.py
node --version
npm --version
npm install
npm ls next
npm audit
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

The Codex sandbox cannot resolve the npm registry (`Resolve-DnsName` returned Access is denied; HTTPS returned “No such host is known”). From host Git Bash, the user confirmed `curl` to `https://registry.npmjs.org/-/ping` returned HTTP 200, npm registry is the official URL, and both proxy settings are `null`. The initial host `npm ci` succeeded, confirming host registry access. The host checks in the latest recovery request could not be run through Computer Use: no Git Bash window was open, and launching Git Bash was blocked by product policy. The prior environment’s attempted direct Git Bash launch failed with `NtCreateDirectoryObject ... 0xC0000022`. Do not retry npm in the sandbox; run the commands below in a normal host Git Bash window.

```bash
getent hosts registry.npmjs.org
curl -sS -o /dev/null -w '%{http_code}\n' --connect-timeout 5 --max-time 10 https://registry.npmjs.org/-/ping
npm config get registry
npm config get proxy
npm config get https-proxy
```

The exact host installation sequence is:

```bash
cd /c/Users/HARISH/Projects/CreativeDirectory-M20/frontend
node --version
npm --version
npm install
npm ls next
npm audit
npm ci
npm run typecheck
npm run build
```

Do not use `npm audit fix --force`, an alternate registry, or TLS workarounds. The dependency install and post-upgrade checks must finish before claiming frontend verification.

## Git and remote

Repository: `C:\Users\HARISH\Projects\CreativeDirectory-M20`
Branch: `codex/m20-motion-3d-intelligence`
Starting M20 implementation HEAD: `86ee6a59572dfbcc5a8527a5cb97e2093406b60a`.

The original OneDrive checkout was not used. The virtual environment, Python caches and frontend `node_modules` are ignored. The benchmark report is an intentional tracked evaluation artifact. The remote branch has not been fetched or pushed because local completion criteria are not met; no force-push or merge was attempted.

**The verification documentation is committed separately after the three repair commits. The final HEAD and Git status are reported in the completion response.**

## Next action

Run the listed commands in a normal host Git Bash window. After they pass, start the frontend from `frontend/` with `npm run dev -- --hostname 127.0.0.1 --port 3100`. In Chrome, open `http://127.0.0.1:3100/`, sign in with the synthetic local account (`synthetic-browser` / `synthetic-browser-test`), then open `/creative-intelligence`. Exercise recommendations, the motion preview, interaction state transition, 3D option and 2D fallback, plus reduced-motion behavior. Inspect console/network errors and horizontal overflow at 1440×900, 1280×800, 768×1024, 390×844 and 360×800. These M20 frontend browser checks have not yet been performed. After all required checks pass, fetch the remote branch, verify it is a fast-forward, and push normally. If any check remains blocked or fails, keep the status **PARTIALLY COMPLETE — NOT VERIFIED**.
