# SQLAlchemy import block on Windows

## What was observed

The backend's runtime import raised:

```text
ImportError: DLL load failed while importing _collections_cy:
An Application Control policy has blocked this file.
```

The failing module is SQLAlchemy's compiled Cython speed extension (`.pyd`). The installed Python reports 64-bit AMD64, so this current environment is x64. An ARM64 Miniconda installer is not suitable for this Windows architecture; use the x86_64 build if installing Miniconda again.

## Why it happens

Windows Application Control evaluates native executables and libraries against the active code-integrity policy. A `.pyd` is a native library loaded by Python, so the policy can block it even when Python itself starts and the package was installed successfully. The error identifies the enforcement layer, but it does not tell us which exact rule or administrator policy caused the block.

SQLAlchemy documents its Cython extensions as optional performance extensions and provides `DISABLE_SQLALCHEMY_CEXT=1` to build without them. This source build has been installed in the project `.venv`, and SQLAlchemy plus the FastAPI application now import successfully. It does not change or weaken Windows Application Control.

To recreate this local installation after replacing `.venv`, activate the project environment and run in PowerShell:

```powershell
$env:DISABLE_SQLALCHEMY_CEXT = "1"
python -m pip install --no-binary=SQLAlchemy SQLAlchemy
```

If the compiled build was already installed, add `--force-reinstall`. This uses the existing SQLAlchemy dependency; it is not a paid service. The project’s normal dependency installation may select a prebuilt wheel, so use this documented source-build step if the original import block returns.

## What to do

1. Open **Event Viewer** → **Applications and Services Logs** → **Microsoft** → **Windows** → **CodeIntegrity** → **Operational**.
2. Look for event **3077** at the time of the failure (enforced block), or **3076** (audit-mode would-block). Check linked **3089** signature details. Microsoft documents these event IDs and their meaning in its [App Control event reference](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations).
3. If this is a managed laptop and another package file is blocked, give the event details to the device administrator and ask them to approve the verified Python/package file through the normal policy process. Do not disable Windows Application Control or install a random replacement DLL.
4. If it is your personal device, confirm the exact active Windows security policy and the publisher/hash recorded in the event before deciding on a policy change. Keep the existing protection enabled while investigating.
5. For this SQLAlchemy block, the source build is already resolved and the local migration/seed/API smoke checks have passed. If a new App Control event appears for another component, follow the normal administrator process.

## Current limit

No CodeIntegrity event details were available from the automated session, so the specific policy name/rule is not known. The initial SQLAlchemy import problem is resolved by omitting the optional extension. The Alembic console launcher (`alembic.exe`) was also blocked; invoking it as `python -m alembic` works. The API was tested locally on Python 3.14.10/64-bit AMD64 with SQLite. A hosted PostgreSQL/Supabase setup and deployment remain untested.
