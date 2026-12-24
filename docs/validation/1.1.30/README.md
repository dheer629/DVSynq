# 1.1.30 candidate verification

[Release qualification](../../PRODUCTION.md) · [Windows and Linux tests](https://github.com/dheer629/DSyncGPT/actions/runs/50500086289) · [Windows launch](https://github.com/dheer629/DSyncGPT/actions/runs/50500086339)

**Decision: hold production distribution.** The source candidate has passed short lab checks. A managed Windows sign-in test, a completed endurance run, release signing and acceptance testing of the signed packages are outstanding.

## Concurrent sessions

| Test host | Sessions | Successful probes | Duration | Slowest interval p95 | Peak sampled RSS |
|---|---:|---:|---:|---:|---:|
| [Windows](windows-load.jsonl) | 100 | 700 | 60.76 s | 641 ms | 89.5 MiB |
| [Linux](linux-load.jsonl) | 100 | 1,900 | 180.43 s | 421.5 ms | 83.0 MiB |

Windows ran [2b568e2](https://github.com/dheer629/DSyncGPT/commit/2b568e207bb4e923c1fdb57f59f907265cd6c74e). The Linux sample used the [initial candidate](https://github.com/dheer629/DSyncGPT/commit/1cb68663e2a0e057ce82fb9065616f35cb81bb19) before the test listener cleanup. The client and test server ran in the same process on loopback. The probe opens five sessions at a time. Each sample sends one distinct marker per active session and waits for the correct output. This measures the session backend. It does not measure GUI rendering, WAN latency or capacity on customer hosts.

A separate five-cycle Linux test opened and closed 50 sessions per cycle. The original lab listener left one thread per cycle. After the fixture fix, each cycle returned to one main thread within the two-second observation window.

## What passed

- All six end-to-end suites passed. The five suites reporting browser page errors recorded zero. CI skipped the separate live OpenRouter check because no API key was configured.
- Windows launch, installer upgrade recovery and BuildKit checks passed.

- Windows ran 154 tests successfully. The four environment-specific cases ran separately against Linux and a dedicated OpenSSH service. These cover SSH agent forwarding, two Tunnel Doctor scenarios and the HTTP/WebSocket workflow.
- A negative signing check confirmed that the Windows signature verifier rejects the unsigned test application. No production signing identity was used.
- A loopback proxy exercised synthetic authorization traffic. The TLS check rejected an untrusted lab endpoint and succeeded with its configured trust root. The test used a synthetic authorization code.
- Local browser tests exercised provider selection, approval review, cross-tab typography, retained output, Page view, saved defaults and evidence-only diagnosis.

## Scope

The provider protocol tests use a local simulator. They cannot establish live entitlement, quota, tenant consent, proxy policy or the availability of an individual model. Keep provider reports, company certificates, tokens and signed acceptance records outside the public repository.
