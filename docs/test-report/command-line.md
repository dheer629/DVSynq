# Command line

[Test report](README.md) · 7 test cases

## TC-286 CLI: dvsynq sessions / version / help

**✅ Passed** · 0.3 s

**Steps**

1. Run dvsynq sessions, dvsynq version and dvsynq help

**Checked results**

- ✅ dvsynq sessions lists all three PROD sessions by folder
- ✅ --json is machine-readable
- ✅ dvsynq version -> DVSynq AI 1.1.41
- ✅ help lists connect, sessions, kube, monitor, sftp, ai, ask

![TC-286: CLI: dvsynq sessions / version / help](images/tc-286.webp)

## TC-287 CLI: dvsynq connect LONDON-style -> tab opens in the running window

**✅ Passed** · 1.9 s

**Steps**

1. Run dvsynq connect while the window is open

**Checked results**

- ✅ dvsynq connect hands the session to the running window
- ✅ a new OSLO tab opened in the window
- ✅ unknown session -> clear error, exit 2

![TC-287: CLI: dvsynq connect LONDON-style -> tab opens in the running window](images/tc-287.webp)

## TC-288 CLI: dvsynq monitor (DVSynq Pulse in the console)

**✅ Passed** · 0.7 s

**Steps**

1. Run dvsynq monitor

**Checked results**

- ✅ Pulse table for both hosts
- ✅ memory % / disk % columns match the host (~11.4% / 29%)

![TC-288: CLI: dvsynq monitor (DVSynq Pulse in the console)](images/tc-288.webp)

## TC-289 CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback

**✅ Passed** · 2.3 s

**Steps**

1. Run dvsynq sftp and dvsynq scp with put and get
2. Compare checksums

**Checked results**

- ✅ sftp: put is byte-identical
- ✅ sftp: get is byte-identical (via sftp)
- ✅ scp: put is byte-identical
- ✅ scp: get is byte-identical (via scp)
- ✅ no-SFTP host: dvsynq sftp falls back to SCP and lists files

![TC-289: CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback](images/tc-289.webp)

## TC-290 CLI: dvsynq kube (health sweep + previous logs) - kubectl stand-in

**✅ Passed** · 1.0 s

**Steps**

1. Run dvsynq kube

**Checked results**

- ✅ health sweep in the console: crashy found, exit 1 (problem)
- ✅ previous logs show the root cause

![TC-290: CLI: dvsynq kube (health sweep + previous logs) - kubectl stand-in](images/tc-290.webp)

## TC-291 CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host)

**✅ Passed** · 1.4 s

**Steps**

1. Run dvsynq ask and dvsynq ai

**Checked results**

- ✅ Noninteractive --yes cannot authorize a terminal command
- ✅ the tool step is shown in the console
- ✅ Certificate command requires interactive approval
- ✅ model received real tool output from the host
- ✅ dvsynq ai: interactive chat answers and exits cleanly

![TC-291: CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host)](images/tc-291.webp)

## TC-292 CLI: dvsynq history + dvsynq config

**✅ Passed** · 0.3 s

**Steps**

1. Run dvsynq history and dvsynq config

**Checked results**

- ✅ CLI runs are in the shared history (dvsynq.db)
- ✅ history search finds the Kube panel's kubectl commands
- ✅ dvsynq config --path -> dvsynq.yaml
- ✅ dvsynq config shows the YAML without secrets

![TC-292: CLI: dvsynq history + dvsynq config](images/tc-292.webp)
