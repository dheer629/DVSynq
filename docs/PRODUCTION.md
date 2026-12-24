# Windows release qualification

[Overview](../README.md) · [Windows guide](USER_GUIDE.md) · [Browser registration](BROWSER_SIGN_IN.md)

**1.1.30 is a source candidate.** The public 1.1.29 installer and portable application do not have embedded Authenticode signatures. The candidate has separate signing, account, capacity and endurance checks. Routine CI runs no longer publish unsigned builds or replace the public checksums.

[Candidate test results and load measurements](validation/1.1.30/README.md)

## Evidence required for a rollout

| Area | What counts as evidence |
|---|---|
| Build | Successful Windows package, installer, launch, upgrade and BuildKit checks on the candidate commit. |
| Cross-platform behavior | Passing Windows shell and search tests plus Linux tunnel, agent forwarding and HTTP/WebSocket tests. Check the skip reasons on both platforms. |
| Identity and proxy | Interactive browser sign-in on a managed Windows test machine, approved proxy logs, certificate trust checks and a successful text request for each provider. |
| Load | 100 simultaneous SSH sessions. Each probe must receive its own marker from the correct session. |
| Endurance | A complete Windows run lasting at least 24 hours. Inspect memory growth, latency and stability before accepting the result. |
| Distribution | Trusted signatures for both the application and installer, matching signer, timestamp and checksums, followed by a clean install and upgrade of the signed package. |

The automated checks use isolated fixtures. The live probe submits a fixed prompt without terminal output, files, tools or conversation history. Passing it confirms a text response with the selected credentials and model. Tool calling, vision and quotas vary by service.

## Prepare the test machine

Use a dedicated Windows test account and a clean checkout of the reviewed candidate. Use Python 3.12, a separate virtual environment and an approved package source. Run from the repository root.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q -rs tests
python -m dvsynq version
~~~

Keep the test profile and reports outside the checkout. Use a new directory for each run. Close other instances before launching. A pre-existing DVSynq process may use another profile.

~~~powershell
$Run = Join-Path $env:LOCALAPPDATA ("DVSynq-validation-" + (Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory -Path $Run
$env:DVSYNQ_HOME = Join-Path $Run 'profile'
python -m dvsynq
~~~

## Verify managed sign-in

1. In **Settings → AI agent → Advanced**, save the approved proxy and additional PEM CA file before browser authorization. Use your organization's approved trust chain. Keep certificate checks enabled.
2. Exercise OpenRouter browser authorization, eligible ChatGPT sign-in, Google desktop OAuth and Microsoft Entra sign-in using approved registrations. Check the selected user and resource after each return. For Azure enter the deployment name. Save an explicit model for every provider. The batch check skips automatic model selection.
3. Test cancellation, expiration, sign-out, account switching and renewed access. Confirm the intended proxy route from approved network logs. Keep callbacks on loopback. Record the result and time without logging tokens, callback URLs or personal identifiers.
4. Configure the other providers using dedicated credentials. For Ollama and LM Studio, start the local service and load a model. Use a dedicated test endpoint for Custom. Confirm the server destinations before live testing.

~~~powershell
$Providers = 'openrouter','openai','groq','deepseek','mistral','gemini','xai','together','perplexity','fireworks','cerebras','azure','ollama','lmstudio','anthropic','custom'
python -m tools.provider_probe --data-dir $env:DVSYNQ_HOME @Providers
~~~

The first command checks configuration locally. Only run the next command when authorized to send the test prompts. Provider charges can apply. The client may retry temporary failures. Keep the profile private.

~~~powershell
python -m tools.provider_probe --live --data-dir $env:DVSYNQ_HOME --output "$Run\providers.json" @Providers
~~~

A missing credential, unapproved endpoint, automatic model, timeout or unexpected response returns a failing exit code. Review the provider in the UI. Never include secrets in an issue or public report.

## Load and endurance

The test creates a temporary profile and loopback SSH service with a random password. It sends only echo probes and exit. The in-process client and test server both contribute to memory and thread counts. It does not open sessions to customer hosts. Run on an isolated machine that can stay awake for the duration.

~~~powershell
python -m tools.session_probe --sessions 100 --seconds 180 --interval 10 --output "$Run\load.jsonl"
python -m tools.session_probe --sessions 100 --seconds 86400 --interval 60 --output "$Run\soak.jsonl"
python -m tools.check_evidence "$Run\providers.json" "$Run\soak.jsonl"
~~~

For a 72-hour run use 259200 seconds. A missing completion record, skipped sample, large gap, wrong version, missing provider, dry-run result or short duration cannot pass the evidence check. The reader checks data consistency. It cannot authenticate the machine, prove SSO consent, verify the route used by a proxy or decide an acceptable latency budget. Inspect the real workstation separately for UI responsiveness, disconnects and resource growth.

## Sign the reviewed Windows build

Run on an approved Windows signing machine with Windows SDK SignTool, Inno Setup 6 and a trusted code-signing identity accessible in the current user's personal certificate store. Use the approved certificate thumbprint and RFC 3161 timestamp service. Keep private keys on the signing device. Never commit key material to the repository.

~~~powershell
$Thumbprint = Read-Host 'Code signing certificate thumbprint'
$TimestampUrl = Read-Host 'Approved RFC 3161 timestamp URL'
.\tools\Package-Signed.ps1 -Thumbprint $Thumbprint -TimestampUrl $TimestampUrl
~~~

The script requires a clean build directory. It signs the application before packaging, runs a smoke check, signs the installer, verifies the portable copy and writes SHA256SUMS.txt. It stops on signing or verification failure. A partial build directory is never approval to distribute.

Test both signed packages on clean and upgrade workstations, verify the installed executable with Sign-Windows.ps1 using -VerifyOnly, and archive the checksums, publisher information, source commit and signed test record. Release only the accepted files. Keep a separately approved rollback package available.

[Microsoft SignTool options](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool) · [PowerShell signature inspection](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature)
