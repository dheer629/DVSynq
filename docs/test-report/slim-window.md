# Slim window

[Test report](README.md) · 97 test cases

## TC-395 Turn it on: earlier lines have a time too

**✅ Passed** · 2.2 s

**Steps**

1. Run a command
2. Type times beside in the box and press Enter
3. Look at the earlier line, the prompt and the width on the server

**Checked results**

- ✅ off at first: no margin, the terminal has its full width
- ✅ turned on in the box: lines that were there already have their time
- ✅ the text has moved to the right, the server knows the new width
- ✅ stty on the server says the same
- ✅ the prompt that waits has no time, nor have empty rows below it

![TC-395: Turn it on: earlier lines have a time too](images/tc-395.webp)

## TC-396 The time of Enter, and the same time in the log

**✅ Passed** · 13.4 s

**Steps**

1. Type a command, wait, press Enter
2. Run two lines with a pause between them
3. Compare with the log file
4. Show the seconds since the line before

**Checked results**

- ✅ a command has the time of Enter, not of its prompt
- ✅ two lines with 1.2 seconds between them
- ✅ the log has exactly the same time, with milliseconds and zone
- ✅ seconds since the line before
- ✅ a pause of 5 seconds or more is marked

![TC-396: The time of Enter, and the same time in the log](images/tc-396.webp)

## TC-397 Milliseconds, date, pause, UTC

**✅ Passed** · 4.5 s

**Steps**

1. Choose each kind
2. Switch to UTC and compare
3. Rest the mouse on a time and click it
4. Save in Settings

**Checked results**

- ✅ with the date
- ✅ UTC: the same moment in the other zone
- ✅ the log too, marked with Z
- ✅ the mouse on a time: the whole date and the zone
- ✅ a click offers the other kinds
- ✅ and the choice is saved
- ✅ Settings > Terminal shows it
- ✅ Save writes all of them

![TC-397: Milliseconds, date, pause, UTC](images/tc-397.webp)

## TC-398 Long lines in windows of other widths

**✅ Passed** · 3.6 s

**Steps**

1. Print three long lines at different moments
2. Make the window narrow and wide

**Checked results**

- ✅ the window becomes narrow and wide: each long line keeps its own time
- ✅ only the first row of a long line has a time

![TC-398: Long lines in windows of other widths](images/tc-398.webp)

## TC-399 Clear, full-screen programs, lines written twice

**✅ Passed** · 6.8 s

**Steps**

1. Open and close vi
2. Clear the scrollback
3. Run clear
4. Write a line a second time

**Checked results**

- ✅ a full-screen program has no times
- ✅ afterwards the earlier times are back
- ✅ the log says that it was there, without its pictures
- ✅ after Clear scrollback the times go on and are right
- ✅ after clear on the server too
- ✅ a line that is written again gets the new time, the others keep theirs

![TC-399: Clear, full-screen programs, lines written twice](images/tc-399.webp)

## TC-400 A new window knows the old times

**✅ Passed** · 7.7 s

**Steps**

1. Print two lines
2. Reload the window
3. Compare the times
4. Reload after vi and look at the prompt

**Checked results**

- ✅ after a reload of the window every line still has its real time
- ✅ and the terminal does not answer old questions of vi again: nothing new stands at the prompt

![TC-400: A new window knows the old times](images/tc-400.webp)

## TC-401 Copy, export, screenshot

**✅ Passed** · 1.3 s

**Steps**

1. Select lines and copy
2. Copy with times
3. Export with times
4. Take a screenshot of the terminal

**Checked results**

- ✅ selected text has no times in it
- ✅ Copy with times: whole lines, as in a log
- ✅ the same as the line in the log file
- ✅ export with times: the same lines with a time in front
- ✅ the export window offers it, and has it on while times are shown
- ✅ a screenshot of the terminal shows the times too

![TC-401: Copy, export, screenshot](images/tc-401.webp)

## TC-402 The log file reads like the screen

**✅ Passed** · 3.5 s

**Steps**

1. Correct a typing mistake
2. Show a progress bar
3. Send a very long command
4. Turn the times off
5. Stop the log

**Checked results**

- ✅ a typing mistake is not in the log, only what was sent
- ✅ a progress bar is one line: how it ended
- ✅ a long command is whole
- ✅ the first line names the host and the time zone
- ✅ without times: only the text
- ✅ the end: the prompt that was waiting, and when the log stopped

![TC-402: The log file reads like the screen](images/tc-402.webp)

## TC-403 A flood of output

**✅ Passed** · 5.5 s

**Steps**

1. Print 120,000 lines four times
2. Scroll to the top
3. Change the width with a full buffer

**Checked results**

- ✅ 120,000 lines: not noticeably slower with times
- ✅ the times are right although most lines have left the buffer
- ✅ also at the very top
- ✅ another width with a full buffer stays quick, and memory is bounded

![TC-403: A flood of output](images/tc-403.webp)

## TC-404 Side by side, other fonts and themes, and off again

**✅ Passed** · 2.9 s

**Steps**

1. Open a second terminal and the grid
2. Use a light theme and a large font
3. Turn it off
4. Write a wrong word into the settings

**Checked results**

- ✅ side by side: each terminal has its own times, nothing is cut off
- ✅ a larger font: each time stands beside its line and fits
- ✅ off again: the margin is gone and the width is back
- ✅ a wrong word in the settings file means off

![TC-404: Side by side, other fonts and themes, and off again](images/tc-404.webp)

## TC-405 Three hosts, one terminal, four old commands

**✅ Passed** · 1.8 s

**Steps**

1. Save three hosts in two folders
2. Open one
3. Send four commands before

**Checked results**

- ✅ one terminal is open

![TC-405: Three hosts, one terminal, four old commands](images/tc-405.webp)

## TC-406 Typing mistakes and short forms

**✅ Passed** · 3.1 s

**Steps**

1. Type six words with a mistake
2. Type a host with a mistake and a host with another number
3. Type lw2 for lon-web-02

**Checked results**

- ✅ 'kuberntes' still finds Action: Kubernetes
- ✅ it says that it guessed
- ✅ 'screnshot' still finds Action: Screenshot of this terminal
- ✅ 'settigns' still finds Action: Settings
- ✅ 'tunels' still finds Action: Tunnels
- ✅ 'restart deploymnet' still finds Command: Restart a deployment
- ✅ 'certifcate' still finds ertificate
- ✅ nonsense finds nothing
- ✅ a mistyped host is offered, but Enter would not open another host by a guess
- ✅ another number is another host: 03 is not taken for 01 or 02
- ✅ first letters: lw2 is lon-web-02

![TC-406: Typing mistakes and short forms](images/tc-406.webp)

## TC-407 It learns what you use, and forgets it when you say so

**✅ Passed** · 5.0 s

**Steps**

1. Open Session logs three times
2. Look at the order and at the empty box
3. Open a second window
4. Choose Forget what the box has learned

**Checked results**

- ✅ the start of the test: Session logs is not the first
- ✅ what you use often moves up
- ✅ the empty box shows used last, sessions and where to start
- ✅ it is kept on this PC, by name only
- ✅ after a restart of the window it is still known
- ✅ Forget empties the list

![TC-407: It learns what you use, and forgets it when you say so](images/tc-407.webp)

## TC-408 Only hosts, only commands, only features

**✅ Passed** · 1.6 s

**Steps**

1. Start with @, / and >
2. Click Commands and All
3. Look for a name that is made of code

**Checked results**

- ✅ '@lon' finds only Folder and Open tab and Session
- ✅ '/pod' finds only Command and My command and Used before
- ✅ '>font' finds only Action and Document and Layout and Panel
- ✅ a click on Commands does the same
- ✅ All shows everything again, the text stays
- ✅ the letters you typed are marked
- ✅ a name made of code is shown as text

![TC-408: Only hosts, only commands, only features](images/tc-408.webp)

## TC-409 Every single setting is in the box

**✅ Passed** · 10.5 s

**Steps**

1. Look for five settings and press Enter
2. Go to each setting of the list
3. Turn AI off

**Checked results**

- ✅ 'scrollback' is found
- ✅ Enter opens Settings on Terminal, with the field selected
- ✅ 'font size' is found
- ✅ Enter opens Settings on Terminal, with the field selected
- ✅ 'fingerprint' is found
- ✅ Enter opens Settings on General, with the field selected
- ✅ 'temperature' is found
- ✅ Enter opens Settings on AI agent, with the field selected
- ✅ 'keyword highlighting' is found
- ✅ Enter opens Settings on Highlighting, with the field selected
- ✅ every setting of the list leads to its field
- ✅ with AI off there are no AI settings

![TC-409: Every single setting is in the box](images/tc-409.webp)

## TC-410 Commands you sent before

**✅ Passed** · 2.4 s

**Steps**

1. Look for an old command
2. Read the line below
3. Press Enter and read the prompt

**Checked results**

- ✅ a command you sent before is found
- ✅ several lines and transfers are left out
- ✅ with its colour: red for a command that deletes
- ✅ the line below says what Enter does, and where
- ✅ it stands at the prompt and has not run

![TC-410: Commands you sent before](images/tc-410.webp)

## TC-411 More than one thing to do with a result

**✅ Passed** · 2.5 s

**Steps**

1. Press the right arrow on a session and on a command
2. Copy the ssh command
3. Go back with the left arrow and Escape
4. Use the mouse

**Checked results**

- ✅ right arrow on a session: what else you can do
- ✅ left arrow goes back to the same line
- ✅ Copy as ssh command
- ✅ the small arrow does it with the mouse
- ✅ Escape goes one step back, not out
- ✅ the arrows still move in the text
- ✅ a command without blanks can be typed at the prompt or copied
- ✅ typed, not run

![TC-411: More than one thing to do with a result](images/tc-411.webp)

## TC-412 All hosts of a folder

**✅ Passed** · 0.7 s

**Steps**

1. Look for a folder
2. Press Enter once and then again

**Checked results**

- ✅ a folder is found
- ✅ Enter connects to nothing yet, it shows what is possible
- ✅ the second Enter opens both

![TC-412: All hosts of a folder](images/tc-412.webp)

## TC-413 Plain words instead of brackets

**✅ Passed** · 1.1 s

**Steps**

1. Look at a saved command with choices
2. Read its colour and the line below

**Checked results**

- ✅ a saved command shows &lt;namespace>, not {{namespace:shop\|pay}}
- ✅ its colour is that of the worst choice: restart changes something
- ✅ the line below shows the whole command

![TC-413: Plain words instead of brackets](images/tc-413.webp)

## TC-414 Corner cases of the better box

**✅ Passed** · 2.9 s

**Steps**

1. Search 5,000 sessions
2. Type strange signs and 3,000 letters
3. Use small and large windows
4. Damage the list of habits

**Checked results**

- ✅ 5,000 sessions: every kind of search in less than 0.3 s
- ✅ strange input never breaks it
- ✅ 1024x640: list and last line are inside the window
- ✅ 1920x1080: list and last line are inside the window
- ✅ Enter sooner than the box has settled, as on a busy PC: it stays closed
- ✅ Escape sooner than the box has settled, as on a busy PC: it stays closed
- ✅ a damaged list of habits: the box works without it
- ✅ nothing was asked from Brain, nothing ran

![TC-414: Corner cases of the better box](images/tc-414.webp)

## TC-415 The default window has few controls

**✅ Passed** · 2.4 s

**Steps**

1. Start a new installation
2. Count the buttons and fields
3. Open two sessions and count again

**Checked results**

- ✅ a new installation starts with at most 25 controls
- ✅ six menus
- ✅ two sessions open
- ✅ with two sessions open at most 25 controls
- ✅ format bar, command bar, toolbar and check boxes are hidden
- ✅ one switch at the top; AI and Safe are in the status bar

![TC-415: The default window has few controls](images/tc-415.webp)

## TC-416 Start on a slow PC

**✅ Passed** · 32.1 s

**Steps**

1. Let one script after the other arrive late
2. Check that the window starts each time

**Checked results**

- ✅ each of the 35 scripts may come late, the window still starts

![TC-416: Start on a slow PC](images/tc-416.webp)

## TC-417 The box finds hosts, commands and actions

**✅ Passed** · 5.0 s

**Steps**

1. Press Ctrl+Shift+P and Ctrl+T in a terminal
2. Search 14 things by name or by purpose
3. Press Escape
4. Click elsewhere

**Checked results**

- ✅ Control+Shift+P opens the box from a terminal
- ✅ Escape closes the list and returns to the terminal
- ✅ Control+t opens the box from a terminal
- ✅ Escape closes the list and returns to the terminal
- ✅ 'oslo' finds Open tab: OSLO
- ✅ 'pod logs' finds Pod logs
- ✅ 'restart deploy' finds Command: Restart a deployment
- ✅ 'screenshot' finds Action: Screenshot of this terminal
- ✅ 'sftp' finds Action: File transfer
- ✅ 'multiexec' finds Action: Mirror my typing
- ✅ 'runbook' finds Action: New MOP
- ✅ 'dark light' finds Action: Theme
- ✅ 'base64' finds Action: Text tools
- ✅ 'import' finds Action: Import
- ✅ 'check a port' finds Command: Is a port open
- ✅ 'nord' finds Theme: Nord
- ✅ 'why' finds Action: Diagnose
- ✅ 'bold' finds Action: Format bar
- ✅ no result is said plainly
- ✅ a click elsewhere closes the list

![TC-417: The box finds hosts, commands and actions](images/tc-417.webp)

## TC-418 The box connects

**✅ Passed** · 3.5 s

**Steps**

1. Type addresses in six forms
2. Press Enter
3. Type an unknown name
4. Choose a tab that is open

**Checked results**

- ✅ an address: connect first, then connect and save
- ✅ Enter opens a connection
- ✅ it goes to the right address
- ✅ 'web.example.net' is an address
- ✅ '192.0.2.7' is an address
- ✅ 'telnet://192.0.2.7:23' is an address
- ✅ 'ssh -p 2200 ops@192.0.2.7' is an address
- ✅ '[2001:db8::5]:22' is an address
- ✅ an unknown word offers a connection last
- ✅ Enter on an open tab goes to it, no second connection
- ✅ half an address opens nothing

![TC-418: The box connects](images/tc-418.webp)

## TC-419 Nothing chosen in the box runs by itself

**✅ Passed** · 3.7 s

**Steps**

1. Choose a saved command and a library command
2. Read the prompt
3. Ask Brain with ?
4. Open a terminal while typing in the box or the chat

**Checked results**

- ✅ a saved command is the first result
- ✅ it stands at the prompt and has not run
- ✅ a command of the library opens filled in, nothing is typed
- ✅ with its colour
- ✅ colours in the list: red for a command that deletes
- ✅ Brain is asked only with ?
- ✅ '?' asks Brain
- ✅ a terminal that opens never takes the keys from a field somebody types in

![TC-419: Nothing chosen in the box runs by itself](images/tc-419.webp)

## TC-420 Short menus

**✅ Passed** · 1.4 s

**Steps**

1. Open every menu with the keyboard
2. Count the entries
3. Look for entries that appear twice

**Checked results**

- ✅ Alt+F opens a menu that fits on the screen
- ✅ Alt+E opens a menu that fits on the screen
- ✅ Alt+V opens a menu that fits on the screen
- ✅ Alt+S opens a menu that fits on the screen
- ✅ Alt+T opens a menu that fits on the screen
- ✅ Alt+H opens a menu that fits on the screen
- ✅ all menus together have at most 73 entries (120 before)
- ✅ no entry is in two menus
- ✅ every action has a name and an explanation

![TC-420: Short menus](images/tc-420.webp)

## TC-421 One window for one job

**✅ Passed** · 6.2 s

**Steps**

1. Open every page of Commands, Text tools and MOPs
2. Leave a page with unsaved text
3. Use My commands

**Checked results**

- ✅ commands: page build opens, one window at a time
- ✅ commands: page mine opens, one window at a time
- ✅ commands: page scripts opens, one window at a time
- ✅ commands: page library opens, one window at a time
- ✅ text: page filter opens, one window at a time
- ✅ text: page compare opens, one window at a time
- ✅ text: page regex opens, one window at a time
- ✅ text: page jwt opens, one window at a time
- ✅ text: page bench opens, one window at a time
- ✅ mop: page check opens, one window at a time
- ✅ mop: page cheat opens, one window at a time
- ✅ mop: page new opens, one window at a time
- ✅ typed text is not lost without a question
- ✅ My commands: search
- ✅ My commands types at the prompt, without Enter

![TC-421: One window for one job](images/tc-421.webp)

## TC-422 Diagnose: one window

**✅ Passed** · 4.1 s

**Steps**

1. Choose every place to look
2. Read the question for Brain
3. Check only the text
4. Turn AI off

**Checked results**

- ✅ places to look
- ✅ screen: one question to Brain with the problem
- ✅ host: one question to Brain with the problem
- ✅ cluster: one question to Brain with the problem
- ✅ hosts: one question to Brain with the problem
- ✅ tunnels: one question to Brain with the problem
- ✅ certs: one question to Brain with the problem
- ✅ a trace needs an ID
- ✅ trace: one question to Brain with the problem
- ✅ 'Check only the text' opens the window that runs nothing
- ✅ with AI off, Diagnose is the local check
- ✅ with AI off, the box has no AI entries

![TC-422: Diagnose: one window](images/tc-422.webp)

## TC-423 Multi-tab: type, collect or mirror

**✅ Passed** · 0.7 s

**Steps**

1. Send to two hosts
2. Mirror typing
3. Stop it
4. Turn Multi-tab off

**Checked results**

- ✅ Multi-tab shows the command bar and the check boxes
- ✅ Type: the command runs on both
- ✅ Mirror my typing asks and turns on
- ✅ keys go to both terminals
- ✅ a large stop button is shown
- ✅ it stops
- ✅ Multi-tab off: the bar is gone again

![TC-423: Multi-tab: type, collect or mirror](images/tc-423.webp)

## TC-424 Bars come back when wanted, old layouts are taken over

**✅ Passed** · 2.1 s

**Steps**

1. Show command bar and format bar
2. Toolbar on and off
3. Load a layout of version 1.1

**Checked results**

- ✅ View shows #cmdbar
- ✅ View shows #typebar
- ✅ Ctrl+F1: the toolbar with all buttons
- ✅ back in the slim view, the chosen bars are still there
- ✅ Find in all tabs shows only the search field
- ✅ it finds text in both terminals
- ✅ Esc closes it
- ✅ a layout of version 1.1 becomes slim once and keeps its sizes
- ✅ a bar turned on later stays on

![TC-424: Bars come back when wanted, old layouts are taken over](images/tc-424.webp)

## TC-425 Small and large windows

**✅ Passed** · 1.7 s

**Steps**

1. Open the box at 1024 x 640 and 1920 x 1080

**Checked results**

- ✅ 1024x640: the list is inside the window
- ✅ 1920x1080: the list is inside the window

![TC-425: Small and large windows](images/tc-425.webp)

## TC-426 Actions that are only in the box

**✅ Passed** · 3.8 s

**Steps**

1. Type the name of each action that is in no menu
2. Press it
3. Look at the result

**Checked results**

- ✅ New folder
- ✅ Page view
- ✅ Export chats
- ✅ Mark all matches
- ✅ Clear marks
- ✅ Ask Brain about the search results
- ✅ Times beside terminal lines
- ✅ Forget what the box has learned
- ✅ Local shell opens a tab or says why not

![TC-426: Actions that are only in the box](images/tc-426.webp)

## TC-427 Corner cases of the box and the slim view

**✅ Passed** · 12.3 s

**Steps**

1. Switch from the toolbar to the slim view with All tabs, Telnet and save chosen
2. Choose saved commands with several lines
3. Type wrong addresses, signs and very long text
4. Close a tab while the list is open
5. Press keys while the window loads

**Checked results**

- ✅ 'All tabs' chosen in the toolbar does not act unseen in the slim view
- ✅ nor does a protocol: a name finds the session, not a Telnet connection
- ✅ toolbar: 'save' and Enter keep the session
- ✅ and the tick is gone in the slim view
- ✅ a saved command with several lines is shown first and runs nothing
- ✅ Cancel runs nothing
- ✅ Run runs both lines, in this terminal only
- ✅ a command with a field asks for it
- ✅ 'user@host:99999' is refused with a reason
- ✅ 'user@host:0' is refused with a reason
- ✅ 'ssh -J jump host' is refused with a reason
- ✅ 'ssh://' is refused with a reason
- ✅ 'ssh -Z host' is refused with a reason
- ✅ 'ops@' is refused with a reason
- ✅ signs, HTML, other scripts and 5,000 letters do no harm
- ✅ a tab that closes while the list is open: the current terminal stays
- ✅ the box does not open behind a dialog
- ✅ fast keys: nothing reaches the shell
- ✅ 3,000 sessions are searched in less than 0.2 s
- ✅ who worked with the toolbar in 1.1 keeps bars and Tools panel
- ✅ keys pressed while the window still loads cause no error

![TC-427: Corner cases of the box and the slim view](images/tc-427.webp)

## TC-428 Every name of version 1.1.56 finds its feature

**✅ Passed** · 0.4 s

**Steps**

1. Type each old menu and palette name
2. Compare the first results with the feature

**Checked results**

- ✅ 122 names of version 1.1.56 find their feature

![TC-428: Every name of version 1.1.56 finds its feature](images/tc-428.webp)

## TC-429 Prompts of all Oh My Zsh themes in a real repository

**✅ Passed** · 197.4 s

**Steps**

1. Start zsh with each of the 143 themes in a real repository
2. Compare user, host, folder and branch with the truth
3. Type a command and compare what DVSynq read

**Checked results**

- ✅ 143 real zsh themes: the prompt is found in 93, user in 16, folder in 28, branch in 32
- ✅ the typed command is read right in all 93, never mixed with the prompt or text on its right
- ✅ never a wrong user, host, folder, branch or ROOT

![TC-429: Prompts of all Oh My Zsh themes in a real repository](images/tc-429.webp)

## TC-430 Exit codes of real commands

**✅ Passed** · 15.5 s

**Steps**

1. Turn on exit codes with the line of the library
2. Run 26 commands
3. Compare each code with bash

**Checked results**

- ✅ 26 real commands: the same exit code as bash itself reports

![TC-430: Exit codes of real commands](images/tc-430.webp)

## TC-431 Screens of real programs, compared with tmux

**✅ Passed** · 36.3 s

**Steps**

1. Run vim, less, nano, git, ls and Midnight Commander
2. Run the same in tmux
3. Compare every line of the screen

**Checked results**

- ✅ vim: the 49 lines are the same as in tmux
- ✅ vim, two windows: the 49 lines are the same as in tmux
- ✅ less: the 49 lines are the same as in tmux
- ✅ nano: the 49 lines are the same as in tmux
- ✅ git log as a graph: the 49 lines are the same as in tmux
- ✅ git show with colours: the 49 lines are the same as in tmux
- ✅ ls in colour: the 49 lines are the same as in tmux
- ✅ Midnight Commander: the 49 lines are the same as in tmux

![TC-431: Screens of real programs, compared with tmux](images/tc-431.webp)

## TC-432 A real documentation tree with many small files, both ways

**✅ Passed** · 11.7 s

**Steps**

1. Upload 1,860 files with their folders
2. Download them again
3. Compare every checksum

**Checked results**

- ✅ upload of a real tree with 1860 files in 4 s: every checksum is right
- ✅ download of the same tree: every checksum is right
- ✅ the terminal and its connection still work

![TC-432: A real documentation tree with many small files, both ways](images/tc-432.webp)

## TC-433 Compare: real changes, against git

**✅ Passed** · 1.8 s

**Steps**

1. Compare two versions of 222 real files
2. Count added and removed lines with git

**Checked results**

- ✅ 222 real changes (6187 lines): as many lines added and removed as git diff --minimal finds

![TC-433: Compare: real changes, against git](images/tc-433.webp)

## TC-434 Knowledge: the real Kubernetes documentation

**✅ Passed** · 25.1 s

**Steps**

1. Read 1,792 real pages
2. Search for the titles of 300 of them
3. Add one more document

**Checked results**

- ✅ 1792 real pages are read in 9.0 s
- ✅ one more document: found after 0.5 s
- ✅ search for the title of 300 pages: the page itself is among the first three for 300, first for 298
- ✅ the slowest search takes 0.17 s

![TC-434: Knowledge: the real Kubernetes documentation](images/tc-434.webp)

## TC-435 MOP validator: real runbooks

**✅ Passed** · 0.3 s

**Steps**

1. Check 119 real runbooks
2. Look for their commands in the result

**Checked results**

- ✅ 119 real runbooks are checked without an error in 0.3 s
- ✅ 45 kubectl, curl and systemctl lines in their code blocks: every one is seen as a command

![TC-435: MOP validator: real runbooks](images/tc-435.webp)

## TC-436 Context on the tab: from the output of commands

**✅ Passed** · 9.0 s

**Steps**

1. Run get-contexts, use-context, set-context, kubens and own functions
2. Try a switch that fails, options of one command and text from a file

**Checked results**

- ✅ nothing is shown before it is known
- ✅ get-contexts: the line with the star
- ✅ use-context: the new context at once, the namespace is not guessed
- ✅ set-context --current: the namespace too
- ✅ it says that it was seen in the output of a command
- ✅ the info line says the same
- ✅ a switch that failed changes nothing
- ✅ --context and -n of one command do not change what is set
- ✅ ... the tooltip has them
- ✅ a change to another context changes nothing here
- ✅ text from a file that looks like it is not believed
- ✅ an own function that prints the answer of kubectl is understood
- ✅ kubens
- ✅ a switch without an answer: the old value gets a question mark
- ✅ other tabs show nothing they do not know

![TC-436: Context on the tab: from the output of commands](images/tc-436.webp)

## TC-437 Context on the tab: reported by the shell

**✅ Passed** · 11.3 s

**Steps**

1. Run the line from the command library in three tabs
2. Switch with an alias that prints nothing and with another KUBECONFIG
3. Switch in one of two tabs that share a file

**Checked results**

- ✅ the line from the library is typed, not run
- ✅ then the shell reports the truth, also after a silent switch
- ✅ every tab has its own
- ✅ it is marked as certain
- ✅ an alias that prints nothing: found at the next prompt
- ✅ another KUBECONFIG
- ✅ ... and back
- ✅ a tab with the same file shows the same
- ✅ a switch in this tab
- ✅ the other tab with the same user and host gets a question mark: it may have changed there too
- ✅ ... and is right again after Enter
- ✅ the text is inside its tab

![TC-437: Context on the tab: reported by the shell](images/tc-437.webp)

## TC-438 Context on the tab: other shells, prompts and odd cases

**✅ Passed** · 15.6 s

**Steps**

1. Wait and check that nothing runs
2. Try zsh, kube-ps1, long names and names that cannot be names
3. Use the right-click menu
4. Close the connection

**Checked results**

- ✅ nothing is sent and kubectl is not called while you do nothing
- ✅ exit codes and the context work together
- ✅ no context set: nothing is shown
- ✅ ... and it comes back
- ✅ a prompt that shows the context (kube-ps1)
- ✅ a context with colons in its name
- ✅ names that cannot be names are ignored
- ✅ ... and nothing of them is in the page
- ✅ zsh, for another user and host: its own value
- ✅ ... and back: the value of the first shell
- ✅ right-click → Shown on the tabs turns it off
- ✅ ... and on
- ✅ right-click: copy, switch and set, all through the library
- ✅ a closed connection shows nothing

![TC-438: Context on the tab: other shells, prompts and odd cases](images/tc-438.webp)

## TC-439 Live tabs: running, failed, root and another host

**✅ Passed** · 12.2 s

**Steps**

1. Run a command in a tab in the background
2. Let commands fail and print errors
3. Change the prompt to root on another host

**Checked results**

- ✅ a running command and its time, also in a tab in the background
- ✅ ... and the time goes on
- ✅ it goes when the command has ended
- ✅ a failed command with its exit code
- ✅ ... the tooltip explains it
- ✅ errors in the output of a command that ended well
- ✅ the next good command clears it
- ✅ root, another host and the Git branch, from the prompt
- ✅ ... and not the context of the first user and host
- ✅ nothing else to say: the folder
- ✅ all tabs have the same height

![TC-439: Live tabs: running, failed, root and another host](images/tc-439.webp)

## TC-440 DevOps mode and Normal mode

**✅ Passed** · 9.4 s

**Steps**

1. Click Normal at the top
2. Run and fail a command
3. Reload the window
4. Press Ctrl+Shift+F12
5. Type devops mode in the box
6. Turn on times in Normal mode

**Checked results**

- ✅ DevOps mode: facts on the tab, info line and times beside the lines
- ✅ there is one switch at the top
- ✅ it marks DevOps
- ✅ one click: thin tabs, no info line
- ✅ the terminal gets the room
- ✅ the switch marks Normal
- ✅ no facts on any tab, no times, no glow
- ✅ a tab has its name and the cross, nothing else
- ✅ the status bar says who, where and connected
- ✅ the mark of a production system stays
- ✅ a failure and root put nothing on the tab
- ✅ the tooltip still tells them
- ✅ the mode is kept after a restart of the window
- ✅ Ctrl+Shift+F12 in a terminal brings everything back
- ✅ ... and sends nothing to the server
- ✅ the box finds it: devops mode
- ✅ the box finds it: normal mode
- ✅ who asks for times in Normal mode gets DevOps mode

![TC-440: DevOps mode and Normal mode](images/tc-440.webp)

## TC-441 Live tabs: readable in every theme

**✅ Passed** · 7.8 s

**Steps**

1. Measure the contrast of every fact in all themes

**Checked results**

- ✅ the text can be read in every theme, in both modes

![TC-441: Live tabs: readable in every theme](images/tc-441.webp)

## TC-442 Health sweep: nothing looks healthy that was not checked

**✅ Passed** · 1.6 s

**Steps**

1. Sweep a namespace with a half ready pod and failed Flux objects
2. Repeat it with an account that may not read nodes
3. Ask a cluster that does not answer

**Checked results**

- ✅ a pod that is running but only half ready is counted
- ✅ Flux objects that are not ready are counted, in the cluster that was asked for
- ✅ a program that is missing on the host is 'not checked', not a fault
- ✅ the ones that are ready are not listed
- ✅ no pill says 0 for a part that was not read
- ✅ nodes that the account may not read: 'nodes ?', and why
- ✅ ... the rest is still checked
- ✅ a cluster that does not answer is never healthy
- ✅ ... and the sweep stops instead of trying nine times

![TC-442: Health sweep: nothing looks healthy that was not checked](images/tc-442.webp)

## TC-443 Find the blocker of Flux and Helm

**✅ Passed** · 1.9 s

**Steps**

1. Look for the blocker of three waiting objects
2. Type one of the next steps
3. Repeat it with limited rights and in an empty namespace

**Checked results**

- ✅ one object is named: the one at the start
- ✅ what waits for it
- ✅ the reason in plain words
- ✅ since when
- ✅ what Flux said is there too
- ✅ the half ready pod is listed
- ✅ the suspended but ready one is no blocker
- ✅ next steps with their colour
- ✅ a step is typed at the prompt and does not run
- ✅ the same with an account for this namespace only
- ✅ an empty namespace: no blocker, and no praise

![TC-443: Find the blocker of Flux and Helm](images/tc-443.webp)

## TC-444 Certificates in the secrets of a namespace

**✅ Passed** · 1.4 s

**Steps**

1. Read the certificates of a namespace
2. Look for keys and secret values on the screen

**Checked results**

- ✅ it asks for a namespace first
- ✅ the expired certificate
- ✅ a certificate used for a name that is not in it
- ✅ a secret that is used and does not exist
- ✅ no key and no secret value is on the screen
- ✅ the same with an account for this namespace only

![TC-444: Certificates in the secrets of a namespace](images/tc-444.webp)

## TC-445 Certificate of an address

**✅ Passed** · 1.3 s

**Steps**

1. Check a chain, a wrong name and an expired one
2. Look from another host
3. Try a closed port, another protocol and text that is no address

**Checked results**

- ✅ the chain, and the authority that is missing
- ✅ the wrong name
- ✅ an expired one, seen from the host
- ✅ ... with the command in its terminal
- ✅ nothing listens there
- ✅ a port that speaks something else
- ✅ text that is no address is refused

![TC-445: Certificate of an address](images/tc-445.webp)

## TC-446 Check YAML before a commit

**✅ Passed** · 3.0 s

**Steps**

1. Paste broken YAML inside a ConfigMap
2. Compare a Job with the version before
3. Attach several files
4. Run dvsynq check-yaml

**Checked results**

- ✅ broken YAML inside a ConfigMap, with the line of the file
- ✅ a click shows the line in the file
- ✅ a change of a Job that Kubernetes refuses
- ✅ an allowed change: only shown
- ✅ several files, the bad ones first
- ✅ the report can be copied
- ✅ nothing ran in the terminal for it
- ✅ dvsynq check-yaml: exit code 1
- ✅ ... and 0 for a good file

![TC-446: Check YAML before a commit](images/tc-446.webp)

## TC-447 The Kubernetes panel follows the tab

**✅ Passed** · 0.1 s

**Steps**

1. Switch the context in the tab
2. Write another namespace

**Checked results**

- ✅ context and namespace of the tab are filled in
- ✅ what you wrote yourself stays

![TC-447: The Kubernetes panel follows the tab](images/tc-447.webp)

## TC-448 A hostile file that you attach and open

**✅ Passed** · 2.5 s

**Steps**

1. Attach a web page, an SVG picture and an XHTML page with scripts
2. Open each in a window
3. Look whether it could read DVSynq

**Checked results**

- ✅ report.html: its script cannot read DVSynq
- ✅ picture.svg: its script cannot read DVSynq
- ✅ page.xhtml: its script cannot read DVSynq
- ✅ a page in Memory is only offered as a download

![TC-448: A hostile file that you attach and open](images/tc-448.webp)

## TC-449 A page of another program in the same browser

**✅ Passed** · 1.4 s

**Steps**

1. Open a page of another address in the same browser
2. Read, change a setting, open the live connection, show DVSynq inside it

**Checked results**

- ✅ it cannot read
- ✅ it cannot change a setting
- ✅ it cannot open the live connection
- ✅ it cannot show DVSynq inside itself

![TC-449: A page of another program in the same browser](images/tc-449.webp)

## TC-450 Text of a server never becomes code

**✅ Passed** · 5.7 s

**Steps**

1. Put HTML with a script into the window
2. Use a window title and a file name with HTML
3. Send the escape codes that read and write the clipboard

**Checked results**

- ✅ HTML that gets into the page does not run
- ✅ text cannot be turned into a program
- ✅ a window title and a file name of the server stay text
- ✅ a server can neither write nor read the clipboard
- ✅ ... and no answer is typed into the shell

![TC-450: Text of a server never becomes code](images/tc-450.webp)

## TC-451 A new server key and a changed one

**✅ Passed** · 4.9 s

**Steps**

1. Connect and answer with Enter, no and yes
2. Give the server another saved key
3. Answer yes, then replace
4. Connect to a production system

**Checked results**

- ✅ the key is shown, nothing is trusted yet
- ✅ Enter alone: not connected
- ✅ no: not connected
- ✅ yes: connected, and the key is saved
- ✅ a changed key is a warning with the old and the new key
- ✅ yes is not enough: not connected
- ✅ replace: connected, other servers keep their key
- ✅ standard setting: a usual server connects and shows its new key
- ✅ ... a production system asks

![TC-451: A new server key and a changed one](images/tc-451.webp)

## TC-452 A configuration file of somebody else

**✅ Passed** · 1.9 s

**Steps**

1. Import a file that turns protections off and starts a program
2. Connect and answer with Enter, then yes

**Checked results**

- ✅ the import says what it did not take over
- ✅ ... and the protections are as before
- ✅ a program from the file waits for your answer
- ✅ Enter alone: it is not started
- ✅ yes: it starts, and is not asked again

![TC-452: A configuration file of somebody else](images/tc-452.webp)

## TC-453 A paste that is not what it looks like

**✅ Passed** · 1.8 s

**Steps**

1. Paste text with hidden characters and an early end mark
2. Paste four lines with one red command

**Checked results**

- ✅ hidden characters and the end mark of a paste are taken out
- ✅ ... and DVSynq says so
- ✅ several lines: the lines are shown, the red ones first
- ✅ No: nothing is pasted

![TC-453: A paste that is not what it looks like](images/tc-453.webp)

## TC-454 Red commands on production

**✅ Passed** · 9.1 s

**Steps**

1. Answer with Enter, yes and the name of the system
2. Use kubectl without context, with a context and with --dry-run
3. Press Enter before the server has shown the whole line
4. Send several commands for different contexts

**Checked results**

- ✅ Enter, pressed once too often, is not a yes
- ✅ yes: it runs
- ✅ what cannot be undone wants the name of the system, not yes
- ✅ the name: it runs
- ✅ kubectl: context and namespace are in the question, also when they are not known
- ✅ ... known: they are named, and that the command does not say it
- ✅ a production context asks on a tab that is not production
- ✅ a rehearsal (--dry-run) does not ask
- ✅ a slow line, Enter is faster than the echo ('kubectl --context shop-pr'): it still asks and names shop-prod
- ✅ a slow line, Enter is faster than the echo ('kubectl --context shop-'): it still asks and names shop-prod
- ✅ a slow line, Enter is faster than the echo ('kubectl --con'): it still asks and names shop-prod
- ✅ a slow line, Enter is faster than the echo (''): it still asks and names shop-prod
- ✅ a slow line, Enter is faster than the echo ('kubectl --context=eu-li'): it still asks and names eu-live
- ✅ current shop-prod: kubectl --context dev get pods ⏎ kubectl delete ns shop goes to shop-prod
- ✅ current shop-prod: kubectl --context dev get pods && kubectl delete ns shop goes to shop-prod
- ✅ current dev: kubectl get pods; helm uninstall web --kube-context shop-prod goes to shop-prod
- ✅ current dev: kubectl delete deploy web \ ⏎   --context shop-prod goes to shop-prod
- ✅ current dev: kubectl patch cm x -p 'a;b' --context 'shop-prod' goes to shop-prod
- ✅ current shop-prod: kubectl --context de ⏎ kubectl --context dev delete ns shop goes to dev
- ✅ current dev: kubectl delete ns shop goes to dev

![TC-454: Red commands on production](images/tc-454.webp)

## TC-455 A red command for several terminals

**✅ Passed** · 3.7 s

**Steps**

1. Send it to two terminals
2. Answer with Enter, yes and 2

**Checked results**

- ✅ Enter alone: it runs nowhere, after one question
- ✅ yes: it runs nowhere, after one question
- ✅ their number: it runs on both, after one question
- ✅ the terminals are named

![TC-455: A red command for several terminals](images/tc-455.webp)

## TC-456 The switch SAFE: on and off

**✅ Passed** · 7.3 s

**Steps**

1. Click Safe on in the status bar
2. Run a red command on production and paste two lines
3. Connect to a new server and to one with a changed key
4. Reload the window
5. Click the switch again

**Checked results**

- ✅ it says Safe on at first
- ✅ one click: Safe off, and it is saved
- ✅ a red command on production runs without a question
- ✅ several lines are pasted at once, as in PuTTY
- ✅ hidden characters are still taken out
- ✅ a new production server connects and shows its key
- ✅ a CHANGED key still stops the connection
- ✅ it stays off after a restart of the window
- ✅ SAFE again: it asks
- ✅ window 1500 wide: the switches cover nothing
- ✅ window 1000 wide: the switches cover nothing
- ✅ window 900 wide: the switches cover nothing

![TC-456: The switch SAFE: on and off](images/tc-456.webp)

## TC-457 Every option of every window has a help text

**✅ Passed** · 31.4 s

**Steps**

1. Open each of the 44 windows with all its pages
2. Look for a control without help

**Checked results**

- ✅ 2298 controls in 44 windows, all with help
- ✅ the second step of the command builder too

![TC-457: Every option of every window has a help text](images/tc-457.webp)

## TC-458 Bars, panels and menus

**✅ Passed** · 6.3 s

**Steps**

1. Open every panel, menu and right-click menu
2. Look for an entry without help

**Checked results**

- ✅ full view: every button and field of the bars and panels
- ✅ minimal view: every button and field of the bars and panels
- ✅ every entry of the menus
- ✅ every entry of the right-click menus of sessions, folders, tabs and terminals

![TC-458: Bars, panels and menus](images/tc-458.webp)

## TC-459 How the help appears

**✅ Passed** · 6.1 s

**Steps**

1. Rest the mouse on a field, on the words beside it and on a menu entry
2. Press Shift+F1 in a field
3. Type

**Checked results**

- ✅ resting on a field explains it
- ✅ the box does not cover the field
- ✅ nor the fields and buttons beside it
- ✅ resting on the words beside a field explains it too
- ✅ it goes away with the mouse
- ✅ Shift+F1 explains the field with the cursor
- ✅ typing removes the box, and the text arrives
- ✅ a menu entry says what it does, beside the menu

![TC-459: How the help appears](images/tc-459.webp)

## TC-460 Settings: turn it off and on

**✅ Passed** · 5.7 s

**Steps**

1. Turn hover help off
2. Rest on a button
3. Turn it on again

**Checked results**

- ✅ the settings are explained
- ✅ it can be turned off
- ✅ ... then no box appears
- ✅ ... only when you ask with Shift+F1
- ✅ on again

![TC-460: Settings: turn it off and on](images/tc-460.webp)

## TC-461 The texts

**✅ Passed** · 1.0 s

**Steps**

1. Look for texts of options that are gone, long texts and texts about Brain while AI is off

**Checked results**

- ✅ no text for an option that is gone
- ✅ 594 texts, all short enough to read at a glance
- ✅ written alike: no final full stop in a single sentence, no double spaces
- ✅ with AI off no help text speaks of Brain

![TC-461: The texts](images/tc-461.webp)

## TC-462 Safety colours against the words of the authors

**✅ Passed** · 0.6 s

**Steps**

1. Read 31,358 commands with their descriptions from help pages and 652 from another collection
2. Compare the colour with what the authors say the command does

**Checked results**

- ✅ tldr: of 598 commands that delete or stop something, in the words of their authors, none is green
- ✅ tldr: 522 of them are red, the others amber
- ✅ tldr: 3 of 2007 commands that only show something are red
- ✅ cheat: of 54 commands that delete or stop something, in the words of their authors, none is green
- ✅ cheat: 43 of them are red, the others amber
- ✅ cheat: 0 of 127 commands that only show something are red

![TC-462: Safety colours against the words of the authors](images/tc-462.webp)

## TC-463 Real commands typed on a production system

**✅ Passed** · 40.1 s

**Steps**

1. Type 40 reading and 80 destructive real commands at a stand-in for a shell on a production tab
2. Answer with Enter alone
3. Switch to NORMAL and type them again

**Checked results**

- ✅ 40 real reading commands on production: all arrive, no question
- ✅ 80 real destructive commands: each one asks
- ✅ Enter alone: not one of them arrives
- ✅ the switch says NORMAL: the same 80 arrive, unchanged, without a question

![TC-463: Real commands typed on a production system](images/tc-463.webp)

## TC-464 Files with hostile names

**✅ Passed** · 4.3 s

**Steps**

1. Create 326 files with hostile names on the server
2. Download the folder
3. Compare every file
4. Type its path while the server answers slowly
5. Look at the list in the panel

**Checked results**

- ✅ 326 files with hostile names are downloaded, none lost, none mixed up
- ✅ all of them in the chosen folder
- ✅ the names DVSynq makes for Windows are valid there and all different
- ✅ an answer of the server does not change the path that is being typed
- ✅ leaving the field without Enter shows the real folder again
- ✅ Esc does the same
- ✅ the panel lists them and no script in a name runs

![TC-464: Files with hostile names](images/tc-464.webp)

## TC-465 Hostile names, titles and pasted text

**✅ Passed** · 6.4 s

**Steps**

1. Save 513 sessions with hostile names
2. Send 507 hostile window titles
3. Paste every string

**Checked results**

- ✅ 513 hostile session names are shown letter by letter
- ✅ 507 window titles from the server: the last one counts, the terminal goes on
- ✅ pasted: no control or direction character is left
- ✅ ... and visible text is never changed
- ✅ no script ran and no window opened

![TC-465: Hostile names, titles and pasted text](images/tc-465.webp)

## TC-466 Real scripts pasted into the terminal

**✅ Passed** · 14.4 s

**Steps**

1. Paste seven real scripts with 2,225 lines
2. Compare each file on the server

**Checked results**

- ✅ changelog.sh: DVSynq says 593 lines, as wc does
- ✅ ... and it arrives byte for byte
- ✅ check_for_upgrade.sh: DVSynq says 351 lines, as wc does
- ✅ ... and it arrives byte for byte
- ✅ install.sh: DVSynq says 605 lines, as wc does
- ✅ ... and it arrives byte for byte
- ✅ its line that deletes a folder is named first, before comments
- ✅ require_tool.sh: DVSynq says 161 lines, as wc does
- ✅ ... and it arrives byte for byte
- ✅ theme_chooser.sh: DVSynq says 98 lines, as wc does
- ✅ ... and it arrives byte for byte, without its 94 escape characters
- ✅ uninstall.sh: DVSynq says 70 lines, as wc does
- ✅ ... and it arrives byte for byte
- ✅ upgrade.sh: DVSynq says 347 lines, as wc does
- ✅ ... and it arrives byte for byte

![TC-466: Real scripts pasted into the terminal](images/tc-466.webp)

## TC-467 Manifests of the Kubernetes documentation

**✅ Passed** · 3.3 s

**Steps**

1. Check 405 manifests of the Kubernetes documentation
2. Break one and look for the line

**Checked results**

- ✅ 405 manifests of the Kubernetes project: no mistake is reported where there is none
- ✅ one of them with one space too many: the line is found

![TC-467: Manifests of the Kubernetes documentation](images/tc-467.webp)

## TC-468 Server keys, compared with ssh-keygen

**✅ Passed** · 1.4 s

**Steps**

1. Compare the fingerprints of the server keys with ssh-keygen and ssh-keyscan

**Checked results**

- ✅ ecdsa-sha2-nistp256: the same fingerprint as ssh-keygen
- ✅ ssh-ed25519: the same fingerprint as ssh-keygen
- ✅ ssh-rsa: the same fingerprint as ssh-keygen
- ✅ the key shown at the first connection is the one that ssh-keyscan reads

![TC-468: Server keys, compared with ssh-keygen](images/tc-468.webp)

## TC-469 Editing a file on a server changes only what you change

**✅ Passed** · 2.4 s

**Steps**

1. Open an old file with umlauts and Windows line ends
2. Change a number and save
3. Compare every byte on the server
4. Let somebody else change the file and save again
5. Close with unsaved text
6. Open a file with empty first lines and a program

**Checked results**

- ✅ an old file is shown right, and its encoding and line ends are named
- ✅ after saving only the changed number is different, byte for byte
- ✅ somebody changed the file meanwhile: DVSynq asks, and No keeps the other change
- ✅ Yes writes your text
- ✅ closing with unsaved text asks first
- ✅ and closes after Yes
- ✅ empty first lines stay
- ✅ a program can be looked at, not saved

![TC-469: Editing a file on a server changes only what you change](images/tc-469.webp)

## TC-470 A new name that is taken

**✅ Passed** · 1.6 s

**Steps**

1. Rename a file to a name that is taken
2. Answer No, then Yes

**Checked results**

- ✅ a new name that is taken: DVSynq asks
- ✅ No: both files are as before
- ✅ Yes: the file is replaced

![TC-470: A new name that is taken](images/tc-470.webp)

## TC-471 Files dropped from Explorer

**✅ Passed** · 3.2 s

**Steps**

1. Drop files from this PC on the server side, one name is taken
2. Answer No, then Yes
3. Drop five large files and switch to another tab at once
4. Drop files on the side of this PC

**Checked results**

- ✅ a file of the same name is on the server: DVSynq asks and names it
- ✅ No: nothing is copied and nothing overwritten
- ✅ Yes: both are there
- ✅ you switch to another tab during the upload: every file still goes where you dropped it
- ✅ on this PC: the existing file stays, and the message counts only what was copied

![TC-471: Files dropped from Explorer](images/tc-471.webp)

## TC-472 Two remote tunnels in one session

**✅ Passed** · 0.4 s

**Steps**

1. Open a session with two remote tunnels to two services
2. Ask both ports from the server
3. Run the test of the tunnel doctor
4. Stop one tunnel

**Checked results**

- ✅ each port of the server reaches its own service
- ✅ the test of the tunnel doctor on the same connection is answered, and both go on
- ✅ one is stopped: the other goes on

![TC-472: Two remote tunnels in one session](images/tc-472.webp)

## TC-473 A file whose name is a command

**✅ Passed** · 1.9 s

**Steps**

1. Create a file whose name contains a command
2. Press tail, change its rights, delete it

**Checked results**

- ✅ tail of a file whose name is a command: the file is shown and the command does not run
- ✅ its rights change, and it can be deleted

![TC-473: A file whose name is a command](images/tc-473.webp)

## TC-474 Every action of the menus, with and without a terminal

**✅ Passed** · 25.7 s

**Steps**

1. Run every action of the menus with an open terminal
2. Close all tabs and run every action again

**Checked results**

- ✅ 107 actions with a terminal: none fails
- ✅ 107 actions without a terminal: none fails

![TC-474: Every action of the menus, with and without a terminal](images/tc-474.webp)

## TC-475 Every session shows the icon of its kind

**✅ Passed** · 0.1 s

**Steps**

1. Add 13 sessions of different kinds and folders
2. Compare the icon of each with the expected one
3. Load a session with a wrong icon and colour

**Checked results**

- ✅ 13 sessions: each has the icon of its name or protocol
- ✅ folders too: Production has its own icon, Racks the folder
- ✅ all drawings are different and none is empty
- ✅ a strange icon or colour in a file is harmless

![TC-475: Every session shows the icon of its kind](images/tc-475.webp)

## TC-476 Choose an icon

**✅ Passed** · 0.9 s

**Steps**

1. Right-click a session, Icon, choose one
2. The same for a folder
3. Rename the folder above
4. Choose Automatic

**Checked results**

- ✅ the chosen icon is saved and shown
- ✅ a folder too
- ✅ renaming the folder above keeps it
- ✅ Automatic brings the found one back

![TC-476: Choose an icon](images/tc-476.webp)

## TC-477 Pin sessions to the top

**✅ Passed** · 0.5 s

**Steps**

1. Pin two sessions
2. Go through the tree with the arrow keys
3. Filter
4. Unpin one

**Checked results**

- ✅ two pinned sessions are at the top, in order
- ✅ they stay in their folder, and the current one is marked in both places
- ✅ the arrow keys go through the pinned ones and on into the folders
- ✅ while you filter, each session is there once
- ✅ Unpin removes it from the top

![TC-477: Pin sessions to the top](images/tc-477.webp)

## TC-478 The icons in every theme

**✅ Passed** · 3.7 s

**Steps**

1. Choose each of the 23 themes
2. Measure the contrast of the eight icon colours

**Checked results**

- ✅ every icon colour can be seen in every theme (3:1 or more)

![TC-478: The icons in every theme](images/tc-478.webp)

## TC-479 Thousands of sessions

**✅ Passed** · 1.4 s

**Steps**

1. Add 3000 sessions in 30 folders
2. Measure the drawing of the tree
3. Open a folder
4. Rename the folder above with F2
5. Filter for one session

**Checked results**

- ✅ 3000 more sessions in closed folders: the tree is drawn in a moment
- ✅ an open folder shows all its sessions, a closed one still shows how many it has
- ✅ a renamed folder keeps its open folders open
- ✅ the filter finds a session in a closed folder

![TC-479: Thousands of sessions](images/tc-479.webp)

## TC-480 The mark of the current tab glides

**✅ Passed** · 0.7 s

**Steps**

1. Change the terminal tab
2. Change the page of the settings window
3. Change the tab of a panel

**Checked results**

- ✅ the mark slides from the old tab to the new one
- ✅ it ends, and the tab has its own colour again
- ✅ the pages of a window too
- ✅ and the tabs of the panels

![TC-480: The mark of the current tab glides](images/tc-480.webp)

## TC-481 Menus open from the click, the box at the top grows

**✅ Passed** · 1.1 s

**Steps**

1. Right-click a session
2. Open a menu at the edge of the window
3. Click the box at the top and leave it

**Checked results**

- ✅ a menu grows from the point of the click
- ✅ at the edge of the window from its other corner
- ✅ the box at the top grows when it is used, and shrinks again

![TC-481: Menus open from the click, the box at the top grows](images/tc-481.webp)

## TC-482 Switches and buttons

**✅ Passed** · 1.5 s

**Steps**

1. Click the switch SAFE
2. Move the mouse over a main button
3. Click a button with a long job and look at its progress

**Checked results**

- ✅ a switch is squeezed while it moves
- ✅ and it switches
- ✅ the main button leans towards the mouse, a few pixels only
- ✅ and goes back
- ✅ a button that works shows it
- ✅ and how far it is
- ✅ when it is done the window closes

![TC-482: Switches and buttons](images/tc-482.webp)

## TC-483 Press and hold to delete

**✅ Passed** · 10.6 s

**Steps**

1. Click, click twice, press Enter once, let go too early, leave the button
2. Hold it with the mouse and with Enter
3. Press Esc, also while it is held
4. Read the button in all 23 themes
5. Delete a session from the tree

**Checked results**

- ✅ a click, also two, deletes nothing
- ✅ Enter, pressed once, neither
- ✅ let go too early: nothing
- ✅ the mouse leaves the button: nothing
- ✅ held: yes
- ✅ Enter, held: yes
- ✅ Esc: no
- ✅ Esc while it is held: no
- ✅ the button can be read in every theme, empty and full
- ✅ Del in the session tree asks this way
- ✅ and deletes when it is held

![TC-483: Press and hold to delete](images/tc-483.webp)

## TC-484 Press and hold to approve a red command

**✅ Passed** · 0.4 s

**Steps**

1. Look at the buttons of a red and of an ordinary command of the AI

**Checked results**

- ✅ a NOT SAFE command of the AI is approved by holding
- ✅ an ordinary one with a click
- ✅ Reject never has to be held

![TC-484: Press and hold to approve a red command](images/tc-484.webp)

## TC-485 Waiting for data, and dragging

**✅ Passed** · 0.9 s

**Steps**

1. Open the file list of a server
2. Drag a panel fast, then rest

**Checked results**

- ✅ grey lines stand where the data will be, and a screen reader hears it
- ✅ the data takes over at once
- ✅ the file list of a server does this
- ✅ a dragged panel tilts in the direction it is moved, 11 degrees at most
- ✅ and hangs straight when it rests
- ✅ nothing is left of it

![TC-485: Waiting for data, and dragging](images/tc-485.webp)

## TC-486 The pin fills up

**✅ Passed** · 1.6 s

**Steps**

1. Click the pin of a session, twice
2. Click the pin of a snippet

**Checked results**

- ✅ a click on the pin of a session pins it, and the pin fills up
- ✅ it fills once, not each time the tree is drawn
- ✅ a second click takes it down
- ✅ the pin of a snippet too, and nothing is run

![TC-486: The pin fills up](images/tc-486.webp)

## TC-487 Motion off, and as Windows says

**✅ Passed** · 2.5 s

**Steps**

1. Switch motion off
2. Let Windows show no animations
3. Print 4000 lines and look for movement in the terminal

**Checked results**

- ✅ Off: nothing glides or grows
- ✅ but what cannot be undone must still be held
- ✅ Automatic: when Windows shows no animations, DVSynq has none
- ✅ and moves again when Windows does
- ✅ the text of the terminal has no movement

![TC-487: Motion off, and as Windows says](images/tc-487.webp)

## TC-488 Two windows never share their fields

**✅ Passed** · 1.1 s

**Steps**

1. Edit a session, press Ctrl+Shift+N and Ctrl+Shift+O
2. Save and compare all sessions
3. Open the export window twice

**Checked results**

- ✅ Control+Shift+N does not open a second session window over the first
- ✅ Control+Shift+O does not open a second session window over the first
- ✅ nothing else can either, and it says which window is in the way
- ✅ Save changes the session of this window, and no other
- ✅ the export window is open once too

![TC-488: Two windows never share their fields](images/tc-488.webp)

## TC-489 An open window has the keyboard

**✅ Passed** · 2.1 s

**Steps**

1. Open Settings
2. Press 13 shortcuts that close, copy or change terminals
3. Close Settings and press one again

**Checked results**

- ✅ with a window open, no shortcut closes, copies or changes the terminals behind it, or takes the keyboard away
- ✅ without a window they work

![TC-489: An open window has the keyboard](images/tc-489.webp)

## TC-490 A random user

**✅ Passed** · 210.4 s

**Steps**

1. Click, double-click, right-click, type difficult texts, press keys and shortcuts, drag and resize for 200 seconds
2. Look for errors, wrong texts, frozen windows and leftovers
3. Start the window again and connect

**Checked results**

- ✅ thousands of random clicks, keys, drags and difficult texts: no error in the window, the server or its log
- ✅ afterwards the window starts as always
- ✅ and a session still connects

![TC-490: A random user](images/tc-490.webp)

## TC-491 Impossible numbers

**✅ Passed** · 34.8 s

**Steps**

1. Save a session with 99999999999 columns and rows, open it
2. The same with 1
3. Use port 99999
4. Open the command builder, choose a task, go back
5. Search for an unfinished regular expression
6. Search in one line of 1.4 million characters

**Checked results**

- ✅ a terminal of 99999999999 x 99999999999 becomes 1000 x 200 and the window lives
- ✅ a terminal of 1 x 1 becomes 10 x 3 and the window lives
- ✅ a port that does not exist is explained in plain words
- ✅ an error inside DVSynq while it connects is shown, the tab does not say connecting for ever
- ✅ searching works in a line of more than a million characters
- ✅ an unfinished regular expression in the search gets a hint
- ✅ All tasks in the command window goes back to the list

![TC-491: Impossible numbers](images/tc-491.webp)
