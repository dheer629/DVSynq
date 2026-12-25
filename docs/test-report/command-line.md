# Command line

[Test report](README.md) · 8 test cases

## TC-300 CLI: dvsynq sessions / version / help

**✅ Passed** · 0.3 s

**Steps**

1. Run dvsynq sessions, dvsynq version and dvsynq help

**Checked results**

- ✅ dvsynq sessions lists all three PROD sessions by folder
- ✅ --json is machine-readable
- ✅ dvsynq version -> DVSynq AI 1.1.42
- ✅ help lists connect, sessions, kube, monitor, sftp, ai, ask

![TC-300: CLI: dvsynq sessions / version / help](images/tc-300.webp)

## TC-301 CLI: dvsynq connect LONDON-style -> tab opens in the running window

**✅ Passed** · 1.9 s

**Steps**

1. Run dvsynq connect while the window is open

**Checked results**

- ✅ dvsynq connect hands the session to the running window
- ✅ a new OSLO tab opened in the window
- ✅ unknown session -> clear error, exit 2

![TC-301: CLI: dvsynq connect LONDON-style -> tab opens in the running window](images/tc-301.webp)

## TC-302 CLI: dvsynq monitor (DVSynq Pulse in the console)

**✅ Passed** · 0.6 s

**Steps**

1. Run dvsynq monitor

**Checked results**

- ✅ Pulse table for both hosts
- ✅ memory % / disk % columns match the host (~10.7% / 30%)

![TC-302: CLI: dvsynq monitor (DVSynq Pulse in the console)](images/tc-302.webp)

## TC-303 CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback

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

![TC-303: CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback](images/tc-303.webp)

## TC-304 CLI: dvsynq kube (health sweep + previous logs) - kubectl stand-in

**✅ Passed** · 0.9 s

**Steps**

1. Run dvsynq kube

**Checked results**

- ✅ health sweep in the console: crashy found, exit 1 (problem)
- ✅ previous logs show the root cause

![TC-304: CLI: dvsynq kube (health sweep + previous logs) - kubectl stand-in](images/tc-304.webp)

## TC-305 CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host)

**✅ Passed** · 1.3 s

**Steps**

1. Run dvsynq ask and dvsynq ai

**Checked results**

- ✅ Noninteractive --yes cannot authorize a terminal command
- ✅ the tool step is shown in the console
- ✅ Certificate command requires interactive approval
- ✅ model received real tool output from the host
- ✅ dvsynq ai: interactive chat answers and exits cleanly

![TC-305: CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host)](images/tc-305.webp)

## TC-306 CLI: dvsynq history + dvsynq config

**✅ Passed** · 0.3 s

**Steps**

1. Run dvsynq history and dvsynq config

**Checked results**

- ✅ CLI runs are in the shared history (dvsynq.db)
- ✅ history search finds the Kube panel's kubectl commands
- ✅ dvsynq config --path -> dvsynq.yaml
- ✅ dvsynq config shows the YAML without secrets

![TC-306: CLI: dvsynq history + dvsynq config](images/tc-306.webp)

## TC-307 CLI: every other option of every command

**✅ Passed** · 23.5 s

**Steps**

1. Run each command with each of its other options
2. Attach a file to a question
3. Stop dvsynq monitor --watch with Ctrl+C
4. Export and import with right, wrong and no passphrase

**Checked results**

- ✅ ask --attach sends the file
- ✅ ask --provider with an unknown name is explained
- ✅ sessions --json with a filter
- ✅ history --json --limit
- ✅ sftp --scp uses SCP
- ✅ kube nodes
- ✅ kube pods
- ✅ kube notrunning
- ✅ kube restarts
- ✅ kube events
- ✅ kube deploy
- ✅ kube svc
- ✅ kube pvc
- ✅ kube top
- ✅ kube contexts
- ✅ kube describe
- ✅ kube logs
- ✅ monitor --max 1 --watch repeats until Ctrl+C, and ends cleanly
- ✅ config --export --passphrase
- ✅ config --import with a wrong passphrase is explained
- ✅ config --import --skip-secrets
- ✅ config --import --replace does not double the sessions
- ✅ login --status without a sign-in is explained

![TC-307: CLI: every other option of every command](images/tc-307.webp)
