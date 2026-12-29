# Real public data

[Test report](README.md) · 12 test cases

## TC-283 A slow folder never replaces a newer one

**✅ Passed** · 3.1 s

**Steps**

1. Open a folder that answers late and then another one, on this PC and on the server
2. Look at both lists

**Checked results**

- ✅ this PC: the folder opened last stays
- ✅ server: the folder opened last stays, and actions go to it

![TC-283: A slow folder never replaces a newer one](images/tc-283.webp)

## TC-284 Transfer real logs and pages both ways, compare checksums

**✅ Passed** · 7.2 s

**Steps**

1. Upload 416 real files and a folder
2. Download them again
3. Compare every checksum

**Checked results**

- ✅ upload of 416 real files and a folder: every checksum is right (4 s)
- ✅ download of the same files: every checksum is right

![TC-284: Transfer real logs and pages both ways, compare checksums](images/tc-284.webp)

## TC-285 Show 16 real logs in the terminal, compare every line

**✅ Passed** · 3.7 s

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

![TC-285: Show 16 real logs in the terminal, compare every line](images/tc-285.webp)

## TC-286 Filter lines on real logs, compare with grep

**✅ Passed** · 1.1 s

**Steps**

1. Filter real logs in the window
2. Count the same lines with grep

**Checked results**

- ✅ Filter lines 'Failed password' in OpenSSH: the same number as grep (520)
- ✅ Filter lines 'No route to host' in Hadoop: the same number as grep (6)
- ✅ Filter lines 'WARN\|ERROR' in Zookeeper: the same number as grep (1331)

![TC-286: Filter lines on real logs, compare with grep](images/tc-286.webp)

## TC-287 Log analysis of real logs, compare with the experts' labels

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

![TC-287: Log analysis of real logs, compare with the experts' labels](images/tc-287.webp)

## TC-288 Safe diagnosis on real incidents

**✅ Passed** · 1.0 s

**Steps**

1. Paste real incidents
2. Look at the signals

**Checked results**

- ✅ OpenSSH: Safe diagnosis finds 'Failed sign-ins'
- ✅ Hadoop: Safe diagnosis finds 'Host not reachable'
- ✅ Thunderbird: Safe diagnosis finds 'Connection refused'
- ✅ Apache: Safe diagnosis finds 'Access denied'

![TC-288: Safe diagnosis on real incidents](images/tc-288.webp)

## TC-289 Memory search over 3,000 real pages

**✅ Passed** · 3.5 s

**Steps**

1. Add 3,000 real pages
2. Ask 200 real questions
3. Look for the right page

**Checked results**

- ✅ 3,000 real pages are indexed in a few seconds
- ✅ the right page for 200 real questions: first 199, in the first five 200
- ✅ the Memory panel shows results

![TC-289: Memory search over 3,000 real pages](images/tc-289.webp)

## TC-290 Session log after megabytes of real output

**✅ Passed** · 0.2 s

**Steps**

1. Print megabytes of logs
2. Look for every line in the session log on disk

**Checked results**

- ✅ the session log on disk has the lines of every log

![TC-290: Session log after megabytes of real output](images/tc-290.webp)

## TC-291 Tables: real outputs of 27 programs, compare every cell

**✅ Passed** · 10.7 s

**Steps**

1. Open 341 real outputs of 27 programs as a table
2. Compare rows and cells with the reference
3. Run df, free, ps, ls and mount on the server

**Checked results**

- ✅ 341 real outputs: no error, every row has a cell for every heading
- ✅ the lines become rows in 275 of 341 files
- ✅ 190,896 of 200,530 cells are what the reference says (95.2%; the rest is mostly units that the reference converts)
- ✅ df, ps, free, lsof, lsblk, lsmod, systemctl, iostat, mpstat, du, w, findmnt: every file
- ✅ live on the server: df -h
- ✅ live on the server: free -m
- ✅ live on the server: ps aux
- ✅ live on the server: ls -l /etc
- ✅ live on the server: mount

![TC-291: Tables: real outputs of 27 programs, compare every cell](images/tc-291.webp)

## TC-292 Errors, prompts and names in 32,000 real log lines

**✅ Passed** · 0.8 s

**Steps**

1. Look for errors in 32,000 real log lines
2. Compare with the experts' labels
3. Look for false prompts, files and images

**Checked results**

- ✅ jumping to errors finds all 1,158 lines that experts marked as errors
- ✅ none of 32,000 log lines is taken for a prompt
- ✅ no address is offered as a file, nothing in these logs as an image

![TC-292: Errors, prompts and names in 32,000 real log lines](images/tc-292.webp)

## TC-293 Info line: errors in the output of real logs

**✅ Passed** · 5.9 s

**Steps**

1. Print 300 lines of each of the 16 real logs
2. Compare the number of errors in the info line with the lines of the log

**Checked results**

- ✅ 300 lines of each of the 16 logs: the info line counts the same lines as the log itself has (611 in all)

![TC-293: Info line: errors in the output of real logs](images/tc-293.webp)

## TC-294 Command builder: ask in the words of real help pages

**✅ Passed** · 0.5 s

**Steps**

1. Ask the builder with the descriptions of real help pages
2. Look for the right program

**Checked results**

- ✅ 1,870 real descriptions: the builder offers something for 1,750
- ✅ for 994 the right program is among the first four (many ask for things the builder has no task for)

![TC-294: Command builder: ask in the words of real help pages](images/tc-294.webp)
