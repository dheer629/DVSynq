# Real public data

[Test report](README.md) · 8 test cases

## TC-270 A slow folder never replaces a newer one

**✅ Passed** · 3.2 s

**Steps**

1. Open a folder that answers late and then another one, on this PC and on the server
2. Look at both lists

**Checked results**

- ✅ this PC: the folder opened last stays
- ✅ server: the folder opened last stays, and actions go to it

![TC-270: A slow folder never replaces a newer one](images/tc-270.webp)

## TC-271 Transfer real logs and pages both ways, compare checksums

**✅ Passed** · 7.1 s

**Steps**

1. Upload 416 real files and a folder
2. Download them again
3. Compare every checksum

**Checked results**

- ✅ upload of 416 real files and a folder: every checksum is right (4 s)
- ✅ download of the same files: every checksum is right

![TC-271: Transfer real logs and pages both ways, compare checksums](images/tc-271.webp)

## TC-272 Show 16 real logs in the terminal, compare every line

**✅ Passed** · 4.8 s

**Steps**

1. Print each log in the terminal over SSH
2. Compare every line with the file

**Checked results**

- ✅ Android: 2000 lines shown, none lost or changed
- ✅ Apache: 2000 lines shown, none lost or changed
- ✅ BGL: 2000 lines shown, none lost or changed
- ✅ HDFS: 2000 lines shown, none lost or changed
- ✅ HPC: 2000 lines shown, none lost or changed
- ✅ Hadoop: 2000 lines shown, none lost or changed
- ✅ HealthApp: 2000 lines shown, none lost or changed
- ✅ Linux: 2000 lines shown, none lost or changed
- ✅ Mac: 2000 lines shown, none lost or changed
- ✅ OpenSSH: 2000 lines shown, none lost or changed
- ✅ OpenStack: 2000 lines shown, none lost or changed
- ✅ Proxifier: 2000 lines shown, none lost or changed
- ✅ Spark: 2000 lines shown, none lost or changed
- ✅ Thunderbird: 2000 lines shown, none lost or changed
- ✅ Windows: 2000 lines shown, none lost or changed
- ✅ Zookeeper: 2000 lines shown, none lost or changed

![TC-272: Show 16 real logs in the terminal, compare every line](images/tc-272.webp)

## TC-273 Filter lines on real logs, compare with grep

**✅ Passed** · 1.6 s

**Steps**

1. Filter real logs in the window
2. Count the same lines with grep

**Checked results**

- ✅ Filter lines 'Failed password' in OpenSSH: the same number as grep (520)
- ✅ Filter lines 'No route to host' in Hadoop: the same number as grep (6)
- ✅ Filter lines 'WARN\|ERROR' in Zookeeper: the same number as grep (1331)

![TC-273: Filter lines on real logs, compare with grep](images/tc-273.webp)

## TC-274 Log analysis of real logs, compare with the experts' labels

**✅ Passed** · 0.6 s

**Steps**

1. Judge the level of every line
2. Compare with the experts' labels
3. Merge a trace over several months

**Checked results**

- ✅ Android: the level of every line is what the experts marked
- ✅ Apache: the level of every line is what the experts marked
- ✅ BGL: the level of every line is what the experts marked
- ✅ HDFS: the level of every line is what the experts marked
- ✅ Hadoop: the level of every line is what the experts marked
- ✅ OpenStack: the level of every line is what the experts marked
- ✅ Spark: the level of every line is what the experts marked
- ✅ Windows: the level of every line is what the experts marked
- ✅ Zookeeper: the level of every line is what the experts marked
- ✅ the time of the lines is understood in the logs of 14 systems
- ✅ lines that repeat are grouped: 80 HDFS warnings are one problem
- ✅ a merged trace is in the order of the calendar
- ✅ remove duplicates gives what awk gives

![TC-274: Log analysis of real logs, compare with the experts' labels](images/tc-274.webp)

## TC-275 Safe diagnosis on real incidents

**✅ Passed** · 1.2 s

**Steps**

1. Paste real incidents
2. Look at the signals

**Checked results**

- ✅ OpenSSH: Safe diagnosis finds 'Failed sign-ins'
- ✅ Hadoop: Safe diagnosis finds 'Host not reachable'
- ✅ Thunderbird: Safe diagnosis finds 'Connection refused'
- ✅ Apache: Safe diagnosis finds 'Access denied'

![TC-275: Safe diagnosis on real incidents](images/tc-275.webp)

## TC-276 Memory search over 3,000 real pages

**✅ Passed** · 3.4 s

**Steps**

1. Add 3,000 real pages
2. Ask 200 real questions
3. Look for the right page

**Checked results**

- ✅ 3,000 real pages are indexed in a few seconds
- ✅ the right page for 200 real questions: first 200, in the first five 200
- ✅ the Memory panel shows results

![TC-276: Memory search over 3,000 real pages](images/tc-276.webp)

## TC-277 Session log after megabytes of real output

**✅ Passed** · 0.2 s

**Steps**

1. Print megabytes of logs
2. Look for every line in the session log on disk

**Checked results**

- ✅ the session log on disk has the lines of every log

![TC-277: Session log after megabytes of real output](images/tc-277.webp)
