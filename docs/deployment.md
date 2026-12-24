# Deployment

For administrators who qualify, sign and distribute DVSynq in an organisation.

## Before you start

- Release builds are **not code-signed**. Sign them yourself if your policy requires it.
- Setup installs for one user and needs no administrator rights.
- DVSynq needs the Microsoft Edge WebView2 Runtime.
- Brain is optional. Decide which AI providers people may use, and see [Security and privacy](../SECURITY.md).

## What to check

| Area | Evidence |
|---|---|
| Build | Tests, package, installer and upgrade pass for the exact commit |
| Network | Sign-in and a request work through your proxy with your certificates |
| Load | 100 sessions at once, each receiving its own output |
| Endurance | A 24-hour run without growing memory or lost sessions |
| Distribution | Valid signatures and checksums, then a clean installation and an upgrade |

## Prepare a test PC

Use a separate Windows account, Python 3.12 and a clean checkout.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q -rs tests
```

Keep test data out of your own profile:

```powershell
New-Item -ItemType Directory -Path C:\DVSynq-validation
$env:DVSYNQ_HOME = 'C:\DVSynq-validation\profile'
python -m dvsynq
```

## Test AI providers

1. Save the proxy and CA file in **Settings → AI agent → Advanced**.
2. Sign in to the providers you allow and select a model for each. The check skips `auto`.
3. Check the configuration without sending anything:

   ```powershell
   python -m tools.provider_probe --data-dir C:\DVSynq-validation\profile openai azure
   ```

4. Send one fixed test prompt to each. This can cost money.

   ```powershell
   python -m tools.provider_probe --live --data-dir C:\DVSynq-validation\profile --output C:\DVSynq-validation\providers.json openai azure
   ```

A pass shows that the account can get a text answer. It does not test tools, images or limits.

## Test load and endurance

The test starts its own SSH server on the PC. It does not connect to your hosts.

```powershell
python -m tools.session_probe --sessions 100 --seconds 180 --interval 10 --output C:\DVSynq-validation\load.jsonl
python -m tools.session_probe --sessions 100 --seconds 86400 --interval 60 --output C:\DVSynq-validation\soak.jsonl
python -m tools.check_evidence C:\DVSynq-validation\providers.json C:\DVSynq-validation\soak.jsonl
```

`check_evidence` fails if samples are missing, the run was too short or the versions differ. It requires a live result for **all 16** providers, so it fails if you tested only some of them.

## Sign a build

You need the Windows SDK, Inno Setup 6 and a code-signing certificate in your personal store.

```powershell
.\tools\Package-Signed.ps1 -Thumbprint YOUR_CERTIFICATE_THUMBPRINT -TimestampUrl https://timestamp.example.com
```

The script signs the program, tests it, builds and signs the installer, and writes `SHA256SUMS.txt`. It stops at the first error. Never commit a certificate or key to the repository.

Install the signed package on a clean PC and as an upgrade before you distribute it, and keep the previous package for a rollback.
