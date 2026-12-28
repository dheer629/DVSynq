# Slim window

[Test report](README.md) · 13 test cases

## TC-369 The default window has few controls

**✅ Passed** · 2.3 s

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
- ✅ the AI switch and the AI mark of each tab are there

![TC-369: The default window has few controls](images/tc-369.webp)

## TC-370 The box finds hosts, commands and actions

**✅ Passed** · 5.3 s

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

![TC-370: The box finds hosts, commands and actions](images/tc-370.webp)

## TC-371 The box connects

**✅ Passed** · 3.6 s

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

![TC-371: The box connects](images/tc-371.webp)

## TC-372 Nothing chosen in the box runs by itself

**✅ Passed** · 3.8 s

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

![TC-372: Nothing chosen in the box runs by itself](images/tc-372.webp)

## TC-373 Short menus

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
- ✅ all menus together have at most 72 entries (120 before)
- ✅ no entry is in two menus
- ✅ every action has a name and an explanation

![TC-373: Short menus](images/tc-373.webp)

## TC-374 One window for one job

**✅ Passed** · 5.3 s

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

![TC-374: One window for one job](images/tc-374.webp)

## TC-375 Diagnose: one window

**✅ Passed** · 2.5 s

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

![TC-375: Diagnose: one window](images/tc-375.webp)

## TC-376 Multi-tab: type, collect or mirror

**✅ Passed** · 0.8 s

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

![TC-376: Multi-tab: type, collect or mirror](images/tc-376.webp)

## TC-377 Bars come back when wanted, old layouts are taken over

**✅ Passed** · 2.2 s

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

![TC-377: Bars come back when wanted, old layouts are taken over](images/tc-377.webp)

## TC-378 Small and large windows

**✅ Passed** · 1.7 s

**Steps**

1. Open the box at 1024 x 640 and 1920 x 1080

**Checked results**

- ✅ 1024x640: the list is inside the window
- ✅ 1920x1080: the list is inside the window

![TC-378: Small and large windows](images/tc-378.webp)

## TC-379 Actions that are only in the box

**✅ Passed** · 2.8 s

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
- ✅ Local shell opens a tab or says why not

![TC-379: Actions that are only in the box](images/tc-379.webp)

## TC-380 Corner cases of the box and the slim view

**✅ Passed** · 12.0 s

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

![TC-380: Corner cases of the box and the slim view](images/tc-380.webp)

## TC-381 Every name of version 1.1.56 finds its feature

**✅ Passed** · 0.3 s

**Steps**

1. Type each old menu and palette name
2. Compare the first results with the feature

**Checked results**

- ✅ 122 names of version 1.1.56 find their feature

![TC-381: Every name of version 1.1.56 finds its feature](images/tc-381.webp)
