# Kubernetes and monitoring

[Test report](README.md) · 5 test cases

## TC-183 DVSynq Kube: health sweep + pods (kubectl stand-in: no cluster on this machine)

**✅ Passed** · 0.4 s

**Steps**

1. Open the Kube panel
2. Type a namespace
3. Choose Health and Pods

**Checked results**

- ✅ health sweep summary: nodes Ready, crashy not running
- ✅ crashy shown in CrashLoopBackOff / Error
- ✅ pods view runs the literal command (no variables)
- ✅ pods: web Running

![TC-183: DVSynq Kube: health sweep + pods (kubectl stand-in: no cluster on this machine)](images/tc-183.webp)

## TC-184 DVSynq Kube: previous logs of the crash-looping pod (root cause)

**✅ Passed** · 0.5 s

**Steps**

1. Type a pod name
2. Choose Previous logs

**Checked results**

- ✅ previous logs of the crashed container show the root cause
- ✅ runtime had discarded the previous log -> fell back to the current container and said so
- ✅ commands are literal (kubectl -n prod-demo logs crashy ...)

![TC-184: DVSynq Kube: previous logs of the crash-looping pod (root cause)](images/tc-184.webp)

## TC-185 DVSynq Kube: changing actions are typed for review, never run; injection refused

**✅ Passed** · 3.7 s

**Steps**

1. Choose Rollout restart
2. Look at the terminal
3. Try a namespace with a hidden command

**Checked results**

- ✅ rollout restart is typed into the terminal for review
- ✅ ... and NOT executed (deployment generation unchanged)
- ✅ panel says it was typed, not run
- ✅ shell injection in a namespace is refused
- ✅ switching hosts clears the Kubernetes target and result

![TC-185: DVSynq Kube: changing actions are typed for review, never run; injection refused](images/tc-185.webp)

## TC-186 DVSynq Pulse: host health checked against /proc and df on the host

**✅ Passed** · 2.9 s

**Steps**

1. Open Pulse
2. Choose Probe now
3. Compare with /proc and df on the host

**Checked results**

- ✅ opening Pulse runs nothing
- ✅ Probe now shows the hosts and the exact command first
- ✅ 3 open tabs monitored
- ✅ CPU count matches the host
- ✅ memory total matches /proc/meminfo
- ✅ memory used % within 5 points of /proc/meminfo
- ✅ root disk % matches df
- ✅ hostname and uptime reported
- ✅ the probe is visible in the terminal, not hidden
- ✅ overall state pill shown

![TC-186: DVSynq Pulse: host health checked against /proc and df on the host](images/tc-186.webp)

## TC-187 DVSynq Pulse: thresholds (warn / crit) and failed units

**✅ Passed** · 0.0 s

**Steps**

1. Give values over the limits
2. Look at the colours

**Checked results**

- ✅ load 7.9 on 4 CPU -> warn
- ✅ 98% memory and 97% disk -> crit
- ✅ failed systemd unit reported

![TC-187: DVSynq Pulse: thresholds (warn / crit) and failed units](images/tc-187.webp)
