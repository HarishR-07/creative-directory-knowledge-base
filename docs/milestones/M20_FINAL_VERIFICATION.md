# M20 Runtime Verification & Repair

## Overall status

**PARTIALLY COMPLETE — NOT VERIFIED.**

The backend environment was prepared, all 257 backend tests passed, focused M20 tests passed, the deterministic eight-brief benchmark passed on repeated runs, and disposable SQLite migration/integrity checks passed. M20 introduced no database migration or model tables.

Frontend verification is partial: host install, security audit and typecheck pass on Next.js 16.5.3. Windows Application Control blocks native SWC; neither WASM package is installed, and official npm registry access from this environment fails. Both default Turbopack and `--webpack` builds exit 1 at SWC loading. WSL returns `Wsl/E_ACCESSDENIED`. GitHub Actions on Linux appears to be a viable build route, but no frontend workflow has been added or run. The dev server cannot remain running, so M20 browser checks remain unperformed. Do not mark M20 complete until production build and browser checks pass.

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
| Frontend dependencies | Next.js 16.5.3 installed. Host `npm install` added 5 packages and changed 1; `npm ci` added 28 packages. Both audited 29 packages and reported zero vulnerabilities. |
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

**Passed:** Host `npm install`; `npm ls next` reports `next@16.5.3`; `npm audit` reports 0 vulnerabilities; `npm ci` completed with 28 packages added and 29 audited; and `npm run typecheck` passed. Package pins other than the intentional Next.js change remain unchanged.

**Build blocked by the Windows environment; no source defect identified.** The first post-upgrade host build reported that Windows Application Control blocked `@next/swc-win32-x64-msvc`; its WASM fallback could not spawn `npm` (`ENOENT`). Retried from the repository's Windows workspace with `npm.cmd`, setting `npm_config_registry=https://registry.npmjs.org/`. The fallback no longer reported the child-process error, but the retry exited 1: the native binary was still blocked and both `@next/swc-wasm-nodejs` and `@next/swc-wasm-web` were not installed. No SWC-dependent build reached application compilation. In this follow-up, direct `npm view` to the official registry failed with `ECONNRESET` and `curl` failed DNS resolution; no package was installed and no lockfile changed. Windows Application Control was not disabled or bypassed. See [Next.js SWC troubleshooting](https://nextjs.org/docs/messages/failed-loading-swc).

WSL is present at `C:\Windows\System32\wsl.exe`, but both `wsl --status` and `wsl --list --quiet` return `Wsl/E_ACCESSDENIED`; no WSL distribution is accessible in this environment, so a Linux build was not possible. The project dev command (`npm.cmd run dev -- --hostname 127.0.0.1 --port 3100`) printed “Ready” then exited 1 with the same blocked native SWC / absent WASM packages while loading `next.config.ts`. This is an environment-level blocker before application compilation; it does not establish that the application build succeeds.

The earlier Next.js 16.4.0 build warning about the parent `C:\Users\HARISH\package-lock.json` was fixed by setting `turbopack.root` to `process.cwd()` in `frontend/next.config.ts`. Typecheck and build passed on 16.4.0 after that fix; the 16.5.3 build retry is documented above and failed before application compilation due to SWC restrictions.

The original host audit on 16.4.0 reported one critical vulnerability across ten Next.js advisories. The exact Next.js pin and lockfile were updated to 16.5.3. The host audit after the update reports zero vulnerabilities. The official Next.js December security release identifies 16.5.2 as its patched 16.x release and npm recommended 16.5.3. See the [Next.js security release](https://nextjs.org/blog/december-2026-security-release), [critical image optimization advisory](https://github.com/advisories/GHSA-2464-fhr4-w9xw), and [Next.js 16.5.3 release](https://github.com/vercel/next.js/releases/tag/v16.5.3).

There is no lint script in `frontend/package.json`. No separate frontend unit test command is configured.

## Additional build recovery investigation

**SWC package and compatibility.** The installed `next` package is 16.5.3. Its SWC loader sets `nextVersion` to `16.5.3`, warns if an installed `@next/swc-*` package declares a different version, and constructs the on-demand WASM tarball URL with that exact version. It tries `@next/swc-wasm-nodejs` first and `@next/swc-wasm-web` second. The loader explicitly throws that Turbopack is unsupported with WASM-only bindings and directs users to `--webpack`. A public package index lists `@next/swc-wasm-nodejs@16.5.3` and links its repository to `vercel/next.js`; the official npm package page/search index did not expose that version during this check. Direct queries to `registry.npmjs.org` failed with DNS resolution / `ECONNRESET`. Therefore the exact version appears published, but its official registry metadata and integrity could not be confirmed here. No package was installed and no dependency version was changed.

**Webpack experiment.** Ran from `frontend/` in Windows PowerShell with `npm_config_registry=https://registry.npmjs.org/`: `npm.cmd run build -- --webpack`. Next selected Webpack, then exited **1** while loading `next.config.ts`: Application Control blocked `@next/swc-win32-x64-msvc`; `@next/swc-wasm-nodejs` and `@next/swc-wasm-web` were not installed. It did not reach app compilation. No new output was verified; `.next/` contains prior output dated 14:48, predating this experiment. Webpack is a supported CLI option and the appropriate bundler when using WASM, but successful production output and WASM feature compatibility have not been tested. No `package.json`, lockfile or Next config change was made; no temporary package was left installed.

**Remote CI option.** The repository has only `.github/workflows/backend-tests.yml`. It runs backend tests on Ubuntu for pushes to `master` and PRs targeting `master`; it does not run a frontend install, typecheck or build, and it does not trigger for this feature branch on push. A separate frontend workflow (or an extension of the existing workflow) would need to check out the source, set up Node 24 with npm caching keyed by `frontend/package-lock.json`, run `npm ci`, `npm audit`, `npm run typecheck`, and `npm run build` from `frontend/`, and include the feature branch in push triggers plus the intended PR base branch. GitHub documents this `setup-node` / `npm ci` pattern and branch-filtered `push` / `pull_request` triggers ([Node.js workflow guide](https://docs.github.com/en/actions/tutorials/build-and-test-code/nodejs), [workflow trigger guide](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)). An Ubuntu GitHub-hosted runner can use the official Linux SWC package from the lockfile and avoid this Windows Application Control restriction. This would verify a Linux build only; it would not perform the requested browser/responsive checks. No workflow was added, no branch was pushed, and CI was not run.

## Browser and responsive results

**Blocked / not performed for the M20 frontend.** The backend `/health` endpoint was opened in Chrome and returned `{"status":"ok"}`. The frontend dev server exited 1 after reporting ready, when it failed to load SWC. Therefore `/creative-intelligence` was not loaded in the browser. Motion and interaction recommendations, 3D and 2D recommendations, reduced-motion behavior, navigation, console/network errors, horizontal overflow and layout were not tested at any viewport. Results by requested viewport: 1440×900 — not run; 1280×800 — not run; 768×1024 — not run; 390×844 — not run; 360×800 — not run.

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
4. `21487e4b4b260fe600b0b9dc4f68a56a34950650` — `Frontend: pin patched Next.js and scope Turbopack root`. Set the Turbopack root to the frontend directory and updated the exact Next.js pin and lockfile to 16.5.3 after the critical audit finding. Host installation, zero-vulnerability audit and typecheck passed; build and browser verification are blocked as documented above.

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
npm_config_registry="$(npm config get registry)" npm run build
```

Disposable database, run from `backend/`:

```powershell
$env:DATABASE_URL='sqlite:///./m20_disposable_verify.db'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
# SQLite integrity was checked with PRAGMA integrity_check, then the disposable file was removed.
```

The Codex sandbox cannot resolve the npm registry (`Resolve-DnsName` returned Access is denied; HTTPS returned “No such host is known”). From host Git Bash, the user confirmed `curl` to `https://registry.npmjs.org/-/ping` returned HTTP 200, npm registry is the official URL, and both proxy settings are `null`. The initial host `npm ci` succeeded, confirming host registry access. During an earlier continuation Computer Use could not launch Git Bash because product policy blocked the app. The user therefore ran the install, audit and typecheck commands from host Git Bash. No sandbox npm installation is being retried. The build retry must set `npm_config_registry` as shown below so Next can avoid spawning `npm` for its fallback registry lookup.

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
npm_config_registry="$(npm config get registry)" npm run build
```

Do not use `npm audit fix --force`, an alternate registry, or TLS workarounds. The dependency install and post-upgrade checks must finish before claiming frontend verification.

## Git and remote

Repository: `C:\Users\HARISH\Projects\CreativeDirectory-M20`
Branch: `codex/m20-motion-3d-intelligence`
Starting M20 implementation HEAD: `86ee6a59572dfbcc5a8527a5cb97e2093406b60a`.

The original OneDrive checkout was not used. The virtual environment, Python caches and frontend `node_modules` are ignored. The benchmark report is an intentional tracked evaluation artifact. Git write initially failed because the managed sandbox makes `.git` read-only; no Git process was running and no stale `index.lock` existed. With elevated repository write permission, only this verification report was staged and committed. The first report update was committed as `8d4956c35a42f0194f92730cb4ef39a68f1ba220`; the remote comparison was then recorded in a follow-up report commit on the same branch. Remote `origin` has no `codex/m20-motion-3d-intelligence` branch (`git fetch origin codex/m20-motion-3d-intelligence` reported no such ref). Read-only remote listing showed only `codex/m16-unified-review`, `codex/m17-typography-knowledge`, `codex/m18-typography-intelligence`, `main` and `master`. After fetching `main` and `master`, local HEAD is respectively 60 commits ahead / 0 behind `origin/main` and 34 ahead / 0 behind `origin/master`; those refs are ancestors of this local branch. No feature branch was pushed, and no merge or force-push was attempted. The remote feature-branch target must be created or clarified before a safe push can be considered.

**The verification report was updated after the three repair commits.** The initial attempt to stage it failed with `Unable to create .git/index.lock: Permission denied`. Investigation found no Git process, no existing `index.lock`, and an ACL granting the current Windows user Full Control on `.git`; the checkout is not a OneDrive path. This indicates a transient or external security/handle denial; the exact cause was not exposed. After confirming the lock was absent and no Git process was running, staging and commit were retried. Final commit, branch and worktree state are recorded after successful Git recovery.

## Next action

Remaining blockers: Windows Application Control blocks native SWC; official npm registry access is unavailable in this environment, preventing verification/install of the exact WASM package; WSL is inaccessible; Webpack build exited 1; and all frontend browser checks remain unperformed. A Linux GitHub Actions frontend workflow is a viable next build route, but it must be added and run on the feature branch. No workflow or dependencies were changed. Do not relax security controls or use an untrusted source. Keep status **PARTIALLY COMPLETE — NOT VERIFIED** while any required check remains blocked.
