# M20 Stage H2 — Linux CI Browser Verification

## Status

**CI BUILD PASSED; FIRST BROWSER RUN FAILED — NOT YET BROWSER VERIFIED.** GitHub Actions successfully built the production frontend, started both real services, and passed the 257-test backend suite. The first browser run executed all six cases but failed assertions; see the run and diagnosis below. A correction is prepared locally, but its rerun is pending.

Workflow: [M20 Stage H2 Linux browser verification](https://github.com/HarishR-07/creative-directory-knowledge-base/actions/workflows/m20-stage-h2-browser.yml)

## Repository and environment

- Repository: `C:\Users\HARISH\Projects\CreativeDirectory-M20`; the OneDrive checkout was not accessed.
- Branch at start: `codex/m20-motion-3d-intelligence`.
- Starting HEAD: `b345ce92eb66a2f6b2cdbfa147ef7f8b27d7ea67`.
- Node.js: `v24.18.1`; npm: `11.16.0`; Next.js: `16.5.3`.
- Playwright Test: `1.66.1`, installed from the official npm registry and pinned exactly in `frontend/package.json` and `frontend/package-lock.json`.
- CI runner: `ubuntu-latest`; Node 24 and Python 3.14; Chromium installed with the Playwright CLI and Linux dependencies.
- Existing browser automation was absent; the M19 Edge/CDP harness did not cover the M20 workflow or requested viewports.

## CI isolation and workflow

The new workflow runs on pushes to `codex/m20-motion-3d-intelligence`, pull requests targeting `master`, and manual dispatch. It has only `contents: read` permission. It runs `npm ci`, `npm audit`, frontend typecheck and the real Next.js production build, then installs backend test dependencies and runs the complete backend suite.

The browser step creates a per-run SQLite database in `backend/`, applies the project migrations and seeds synthetic approved M18/M19/M20 records plus two pending review records. It generates a fresh administrator password and application key for the step; the password and Argon2 hash are masked in Actions logs. The backend and built frontend are started on loopback, health-checked, and stopped by the step cleanup trap. The browser suite performs review decisions only on synthetic rows in this disposable database. No production database, user records, repository secrets, or public deployment are used.

The workflow uploads Playwright screenshots, HTML report, failure traces/video, and backend/frontend logs even when a test step fails. Artifact retention is 14 days. Artifacts are not created until the GitHub Actions workflow actually executes.

## Local preflight results

| Check | Result | Evidence |
|---|---|---|
| Locked frontend install | Passed | `npm ci`: 31 packages added; 32 audited. |
| Dependency audit | Passed | `npm audit`: zero vulnerabilities. |
| Frontend typecheck | Passed | `npm run typecheck`, exit 0 after adding the Playwright suite. |
| Playwright test discovery | Passed | `npm run test:e2e -- --list`: six Chromium tests discovered. This lists tests; it does not execute them. |
| Complete backend suite | Passed | From `backend/`: `python -m unittest discover -s tests -v`; 257 tests passed. |
| CI seed script | Passed | Alembic migrated a throwaway SQLite file and `scripts/seed_stage_h2_browser.py` seeded the synthetic records. |
| Authenticated API preflight | Passed | FastAPI `TestClient`: synthetic login and knowledge review queue returned 200; integrated recommendation endpoint returned 200 with recommended M19 direction, M20 motion and interaction, and a 2D spatial fallback. |
| Synthetic review API preflight | Passed | On the disposable SQLite DB, approval and rejection each returned 200; history recorded the respective transition. This was API-level preflight, not browser interaction. |
| Local production build/browser | Not run | Prior Stage H confirmed Windows Application Control blocks native SWC, and local WASM packages are absent. H2 browser execution is delegated to Linux CI. |
| Workflow execution on GitHub | Failed browser assertions | [Run #1](https://github.com/HarishR-07/creative-directory-knowledge-base/actions/runs/50483251600): npm install/audit, typecheck, production build, backend dependencies, all 257 backend tests, Chromium install, migrations, synthetic seeding and both service health checks passed. All six Playwright tests failed. Artifact [m20-stage-h2-browser-50483251600](https://github.com/HarishR-07/creative-directory-knowledge-base/actions/runs/50483251600/artifacts/17307847831) contains report, screenshots, traces, videos and logs. |

The registry was reachable for the pinned Playwright installation and clean install. A separate unprivileged audit attempt failed due registry DNS; the successful clean-install audit and the later official-registry `npm audit` both reported zero vulnerabilities.

## Browser coverage configured (not yet executed)

`frontend/e2e/m20-stage-h2.spec.ts` targets the real running frontend and backend. It is configured to check:

- Login and the HTTP-only session reported by `/api/session`.
- Review queue, synthetic record detail, empty/history states, approval confirmations, rejection, and recorded history.
- M18 typography and M19 visual-direction route output using approved synthetic records.
- Integrated M20 motion recommendation, reduced-motion preference and alternative, interactive motion preview, interaction state transition and feedback, 2D spatial alternative, and declared-capability 3D response.
- HTTP responses with status 400 or greater and browser page errors.
- Dashboard and creative-intelligence horizontal overflow, main navigation link, accessible form labels, and primary action target size.
- Desktop, laptop, tablet, mobile and small-mobile screenshots.

### Requested viewport results

| Viewport | CI test | Result | Screenshot |
|---|---|---|---|
| 1440 × 900 | Responsive layout test | Failed assertion in run #1; no pass claim | Run #1 artifact |
| 1280 × 800 | Responsive layout test | Failed assertion in run #1; no pass claim | Run #1 artifact |
| 768 × 1024 | Responsive layout test | Failed assertion in run #1; no pass claim | Run #1 artifact |
| 390 × 844 | Responsive layout test | Failed assertion in run #1; no pass claim | Run #1 artifact |
| 360 × 800 | Responsive layout test | Failed assertion in run #1; no pass claim | Run #1 artifact |

The functional test also captures the post-evaluation M20 page at 1440 × 900; the responsive tests capture dashboard and evaluated creative-intelligence pages at each viewport. No screenshot is claimed until CI produces and uploads it.

## Diagnostics and limitations

The configured browser test fails on any page JavaScript error or HTTP response status 400 or higher. Playwright retains traces and video on failure and produces an HTML report. The current suite uses semantic role/label assertions and verifies the exposed reduced-motion/accessibility text, but it does not yet include a full axe-core WCAG scan. It does not test PostgreSQL, licensed external assets, or an actual 3D renderer; the application explicitly renders a static spatial concept and labels that no 3D renderer is loaded.

The first Linux run proves the real production app built, the backend and frontend started, and the browser could submit the integrated M18/M19/M20 request successfully. Its functional test and all five responsive cases then failed on an assertion expecting `Synthetic button confirmation` in a locator/result where the assertion was not valid. Root cause review found the disposable test’s M20 context/fallback expectations were inconsistent with the integrated API request (including default device/performance values), and the test looked for fallback content at widths where it is not selected. The fixtures and assertions have been corrected locally; the correction rerun has not yet executed. Run #1 therefore does not establish browser functional success or any passed viewport.

Locally, a clean frontend `npm ci` stalled without output or a live Node/npm process and was stopped; local frontend typecheck/build/browser were not rerun. The backend virtual environment successfully migrated and seeded the corrected throwaway SQLite database, and the full backend suite passed 257/257. A FastAPI TestClient call against that same disposable database returned HTTP 200 and confirmed M19 visual, M20 motion and interaction recommendations, plus the 2D spatial fallback. Those checks are API preflight only, not browser verification.

## Final status

**Stage H2: CORRECTION READY; CI RERUN PENDING. M20 remains PARTIALLY COMPLETE — NOT VERIFIED.** The correction must be committed and pushed to the M20 branch so the workflow reruns. Inspect the new run and artifact, and do not upgrade M20's status based on a green build, test discovery, API preflight, or workflow configuration without successful browser assertions at all five viewports.
