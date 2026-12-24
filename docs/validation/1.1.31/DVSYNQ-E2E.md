# DVSynq 1.1.31 · end-to-end results

[Feature gallery](../../GALLERY.md) · [User guide](../../USER_GUIDE.md) · [1.1.30 record](../1.1.30/DVSYNQ-E2E.md) · [Release notes](../../releases/v1.1.31.md)

## GitHub CI (Linux runner with real OpenSSH, a kind cluster and the live model)

| Suite | Scenarios | Checks | Result |
|---|---:|---:|---|
| DVSynq product sweep, Kube on a **real kind cluster** | 47 | 214 | Pass |
| Interface | 69 | 210 | Pass |
| 1.1.19-1.1.31 features | 14 | 69 | Pass |
| AI helpers (local protocol server) | 16 | 74 | Pass |
| PuTTY / SuperPuTTY import and tunnels | 11 | 59 | Pass |
| Local document search | 12 | 46 | Pass |
| Notepad++ tools and OCR | 13 | 75 | Pass |
| Live model (OpenRouter), 33 cases | | | 31 passed, 2 failed (latest run: 32 passed, 1 failed) |

The Windows build and the Windows install-and-launch check passed, and the installer is published.

**Live-model failures**

- **C28** (certificates): the model also reported a certificate that is valid for 400 more days as "expiring". This
  is a judgement error by the model, not by DVSynq; it passes in some runs and not in others.
- **C27** (Kubernetes restarts): the model ran many read-only commands, each approved and run in the visible terminal,
  and did not answer within the test's 360-second limit. The previous run passed this case. The limit is now
  600 seconds, because since 1.1.19 every terminal command goes through approval.

**Latest run** (commit 41b43dc, after the documentation update): all seven suites passed again with Kubernetes on the
real kind cluster, and **32 of 33** live-model cases passed. C27 passed within the new limit; C28 failed again for the
reason above. The user guide PDF and offline ZIP for 1.1.31 are attached to the release.

## Local run for the screenshots (22 December 2026)

All seven suites passed again: 182 scenarios and 747 checks, no browser page errors. This environment has no
Kubernetes cluster and cannot reach the live model, so the Kube pictures use the kubectl stand-in and the AI pictures
use the local protocol server. A separate capture script, `tests/e2e/docs_captures.py`, took 17 guide pictures
(session tree, every Change Settings page, interdependent sessions, Check tunnels, views and the keyboard guide)
with no page errors.

Every picture is in the [feature gallery](../../GALLERY.md), next to the checks of its scenario.
