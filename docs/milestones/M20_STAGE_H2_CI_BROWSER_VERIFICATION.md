# M20 Stage H2 — Linux CI Browser Verification

## Result

**PASSED in Linux CI.** [Run 50490142087](https://github.com/HarishR-07/creative-directory-knowledge-base/actions/runs/50490142087) succeeded for commit `e8d556c3e3aa99df0b1e57d81e691d44b1e62601`. The real production frontend and backend started on loopback, passed health checks, and communicated through the application API. All six Chromium tests passed.

[Download screenshots, HTML report and service logs](https://github.com/HarishR-07/creative-directory-knowledge-base/actions/runs/50490142087/artifacts/17310592203)

## Environment and checks

The [M20 Stage H2 workflow](https://github.com/HarishR-07/creative-directory-knowledge-base/actions/workflows/m20-stage-h2-browser.yml) runs on Ubuntu with Node 24, Python 3.14, Next.js 16.5.3 and Playwright 1.66.1. Locked npm installation, npm audit (zero vulnerabilities), TypeScript typecheck and production build passed. The complete backend suite passed 257/257. Earlier verified focused M20 tests passed 23/23, benchmark briefs 8/8 and SQLite integrity passed.

The workflow migrates a disposable SQLite database, seeds synthetic approved recommendations and pending review records, and generates masked per-run administrator credentials. It starts the real services on localhost and removes the processes on exit. No production data or repository secrets are used. Windows native SWC remains blocked by Application Control on the host; the Linux build avoids that limitation.

## Functional browser results

| Check | Result |
|---|---|
| Frontend loading and API communication | Passed |
| Administrator sign-in and session | Passed |
| Review queue, record details and history | Passed |
| Approval and rejection of disposable records | Passed |
| M18 typography and M19 visual direction | Passed |
| M20 motion and interactive contract preview | Passed |
| M20 interaction state and feedback | Passed |
| M20 spatial recommendation, 2D fallback and declared 3D capability | Passed |
| Reduced-motion preference and static alternative | Passed |
| Browser console, page errors, failed requests and HTTP errors | Passed |

## Responsive results

| Viewport | Result | Screenshots in artifact |
|---|---|---|
| 1440 × 900 | Passed | Dashboard and creative intelligence |
| 1280 × 800 | Passed | Dashboard and creative intelligence |
| 768 × 1024 | Passed | Dashboard and creative intelligence |
| 390 × 844 | Passed | Dashboard and creative intelligence |
| 360 × 800 | Passed | Dashboard and creative intelligence |

The tests check navigation, labelled forms, recommendation cards, horizontal overflow and primary action dimensions. The downloaded artifact contains all ten responsive screenshots, the Playwright HTML report and both service logs.

## Recovery and limitations

Earlier runs failed on synthetic fixture suitability and ambiguous Playwright locators. The corrected suite passed in run 50490142087. The spatial preview is a static concept and explicitly indicates that no 3D renderer is loaded. Testing used Chromium and synthetic SQLite data. A full automated WCAG audit, other browsers, PostgreSQL and real 3D rendering were not tested.
