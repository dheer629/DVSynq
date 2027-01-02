# Long ways and faults

[Test report](README.md) · 8 test cases

## TC-492 A move to a new PC

**✅ Passed** · 7.2 s

**Steps**

1. Set up sessions, a tunnel, identities, snippets and settings
2. Export everything with a passphrase
3. Start DVSynq with an empty folder
4. Import with a wrong and the right passphrase
5. Open a session and use its tunnel

**Checked results**

- ✅ a short passphrase is refused
- ✅ one file, and no password in it can be read
- ✅ the new PC starts empty
- ✅ a wrong passphrase is refused, in words
- ✅ the right passphrase: all is taken over
- ✅ every session with folder, colour, notes and tunnels
- ✅ settings, theme and identities
- ✅ snippets
- ✅ a session opens with the password that moved, without a question
- ✅ and its tunnel carries data

![TC-492: A move to a new PC](images/tc-492.webp)

## TC-493 A change at night, from the plan to the report

**✅ Passed** · 5.6 s

**Steps**

1. Open three servers, one of them production
2. Write a MOP and check it
3. Run a command on two servers
4. Type a red command on production
5. Export the output
6. Save the report and search for it

**Checked results**

- ✅ three servers are open, the database is marked as production
- ✅ a MOP is written
- ✅ the validator reads it from Memory
- ✅ the old file is there
- ✅ the old file is there
- ✅ Multi-run: both servers answer with the new price
- ✅ seen in its own terminal
- ✅ seen in its own terminal
- ✅ a red command on the production server is asked about first
- ✅ the output of all three tabs in a file
- ✅ each tab wrote its session log
- ✅ the report is found in the knowledge base

![TC-493: A change at night, from the plan to the report](images/tc-493.webp)

## TC-494 Ended hard while it writes

**✅ Passed** · 17.8 s

**Steps**

1. End the program with kill -9 while it saves, eight times
2. Start it each time
3. Start a second copy on the same folder

**Checked results**

- ✅ ended hard 8 times while saving: it starts each time, and every session saved before is there (143)
- ✅ no file was damaged
- ✅ the saved password still works
- ✅ a second copy on the same folder sees the same sessions
- ✅ the first copy goes on

![TC-494: Ended hard while it writes](images/tc-494.webp)

## TC-495 A full disk

**✅ Passed** · 4.1 s

**Steps**

1. Fill the disk
2. Save a session and a setting
3. Print 9,000 lines with a log
4. Make room
5. Save again
6. Start again

**Checked results**

- ✅ saving a session on a full disk: an error in words
- ✅ the file that was there is untouched
- ✅ the same for the settings
- ✅ the terminal goes on although its log cannot be written
- ✅ and it says that the log stopped
- ✅ with room again, saving works at once
- ✅ the session that could not be saved is not half there
- ✅ after a new start all is there

![TC-495: A full disk](images/tc-495.webp)

## TC-496 A bad line and a server that restarts

**✅ Passed** · 38.3 s

**Steps**

1. Delay every packet by 150 ms
2. Cut the line four times
3. Let the server refuse
4. Cut an upload and a download that replace a file
5. Try again

**Checked results**

- ✅ with 150 ms on every packet it connects (4.0 s)
- ✅ typing arrives complete and in order
- ✅ cut 1: it connects again by itself, and the same tab works
- ✅ cut 2: it connects again by itself, and the same tab works
- ✅ cut 3: it connects again by itself, and the same tab works
- ✅ cut 4: it connects again by itself, and the same tab works
- ✅ while the server refuses, the window stays quick
- ✅ and when it is back, so is the tab
- ✅ a file that is there: asked first, not replaced
- ✅ an upload that was cut says so, and the old file is whole
- ✅ the second try gives the whole file, byte by byte
- ✅ with the rights of the old file, and nothing left beside it
- ✅ a download that was cut: the same

![TC-496: A bad line and a server that restarts](images/tc-496.webp)

## TC-497 Two windows

**✅ Passed** · 4.0 s

**Steps**

1. Open two windows
2. Save, type and delete in one
3. Look at the other one
4. Close and reload

**Checked results**

- ✅ a session saved in one window is in the other one
- ✅ so is an open terminal
- ✅ with the same text
- ✅ the other one can type there, too
- ✅ deleted there, gone here; the terminal stays
- ✅ one window closed: the other one goes on
- ✅ loaded again: the terminal and its text are back

![TC-497: Two windows](images/tc-497.webp)

## TC-498 5,000 sessions and 30 busy terminals

**✅ Passed** · 32.2 s

**Steps**

1. Import 5,000 sessions
2. Find one
3. Open 30 terminals
4. Print 20,000 lines in all of them at once
5. Type

**Checked results**

- ✅ 5,000 sessions come in (2.7 s)
- ✅ one of them is found while typing (0.23 s)
- ✅ 30 terminals are open
- ✅ all 30 print 20,000 lines at the same time, each one complete (8 s)
- ✅ typing is quick afterwards (0.22 s)
- ✅ memory of the program: 153 MB
- ✅ all closed

![TC-498: 5,000 sessions and 30 busy terminals](images/tc-498.webp)

## TC-499 Names in every script

**✅ Passed** · 18.5 s

**Steps**

1. Save and open sessions with names in Hindi, Japanese, Arabic, Cyrillic, emoji, HTML and shell signs
2. Write logs
3. Filter
4. Start again

**Checked results**

- ✅ 14 names are kept as they are
- ✅ and shown as text, never as HTML
- ✅ every one of them opens, prints and writes a log
- ✅ each has its own log, and none left its folder
- ✅ the filter finds every script
- ✅ after a new start they are unchanged

![TC-499: Names in every script](images/tc-499.webp)
