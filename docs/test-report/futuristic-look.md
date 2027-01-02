# Futuristic look

[Test report](README.md) · 10 test cases

## TC-318 Futuristic look: every value in the header is true

**✅ Passed** · 7.7 s

**Steps**

1. Compare state, time online, size, graph and status bar with the connection
2. Wait and check that nothing is sent to the server

**Checked results**

- ✅ after installation: the info line without glow
- ✅ the line says Online and the session
- ✅ the time online is the time since the sign-in
- ✅ the size is the size of the terminal
- ✅ the graph counts what the server sent
- ✅ the status bar counts too
- ✅ nothing is sent to the server for it

![TC-318: Futuristic look: every value in the header is true](images/tc-318.webp)

## TC-319 Futuristic look: no line, click or text is hidden

**✅ Passed** · 3.7 s

**Steps**

1. Resize the window to three sizes
2. Look at the first and last line
3. Select text at a corner
4. Open split view

**Checked results**

- ✅ window 1600×940: the first and the last line are fully visible
- ✅ window 1100×640: the first and the last line are fully visible
- ✅ window 820×520: the first and the last line are fully visible
- ✅ text at the glowing corner can be selected with the mouse
- ✅ split view keeps one header for each terminal

![TC-319: Futuristic look: no line, click or text is hidden](images/tc-319.webp)

## TC-320 Futuristic look: large output is as quick as before

**✅ Passed** · 10.9 s

**Steps**

1. Print 3 MB with and without the look
2. Compare the time

**Checked results**

- ✅ 3 MB of output: 1.60 s with the look, 1.30 s without

![TC-320: Futuristic look: large output is as quick as before](images/tc-320.webp)

## TC-321 Futuristic look: on, off, themes and high contrast

**✅ Passed** · 8.0 s

**Steps**

1. Switch the look in the box and Settings, and the info line in the View menu
2. Reload
3. Try four themes and high contrast

**Checked results**

- ✅ Futuristic look in the box turns the glow off, the info line stays
- ✅ View > Info line turns the line off: more lines
- ✅ it stays off after a restart of the window
- ✅ Settings > General turns it on
- ✅ the command palette switches it twice
- ✅ windows-light: the look uses the colours of the theme
- ✅ dracula: the look uses the colours of the theme
- ✅ dvsynq: the look uses the colours of the theme
- ✅ high contrast always gets the plain look, with the info line

![TC-321: Futuristic look: on, off, themes and high contrast](images/tc-321.webp)

## TC-322 Info line: prompts of many systems

**✅ Passed** · 0.1 s

**Steps**

1. Read user, host, folder, branch and root from 15 kinds of prompts

**Checked results**

- ✅ user, host, folder, branch and root are read right from 22 kinds of prompts
- ✅ the command after a prompt is read right
- ✅ ordinary output is not taken for a prompt

![TC-322: Info line: prompts of many systems](images/tc-322.webp)

## TC-323 Info line: place, command, exit code and errors

**✅ Passed** · 36.8 s

**Steps**

1. Change the folder
2. Print errors
3. Run a long command
4. Turn on exit codes in the shell
5. Become root on another host
6. Compare each value with the line

**Checked results**

- ✅ user, host and folder come from the prompt
- ✅ errors in the last output are counted
- ✅ ... and only in the last output
- ✅ a running command is shown with its time
- ✅ then its result
- ✅ with exit codes from the shell: ✖ and the code
- ✅ ... and ✔ for success
- ✅ ... 127 is explained
- ✅ a folder reported by the shell does not invent a user
- ✅ root is marked, and that you went to another host
- ✅ ... and at the prompt of another system nothing counts as running
- ✅ ... nor at a prompt that is not known
- ✅ ... and not any more afterwards

![TC-323: Info line: place, command, exit code and errors](images/tc-323.webp)

## TC-324 Info line: a click leads to the next step

**✅ Passed** · 4.8 s

**Steps**

1. Click errors, place, command and name
2. Check that nothing is sent
3. Right-click and hide an item
4. Start and stop a log

**Checked results**

- ✅ a click on the errors goes to the last one
- ✅ a click on the place offers folder commands
- ✅ ... which only open filled in
- ✅ a click on the command opens its output as a table
- ✅ a click on the name opens the settings of the terminal
- ✅ none of these clicks sends anything to the server
- ✅ right-click lists what the line can show
- ✅ an item can be hidden and stays hidden
- ✅ Show everything brings it back
- ✅ a running log is shown
- ✅ ... until it is stopped

![TC-324: Info line: a click leads to the next step](images/tc-324.webp)

## TC-325 Info line: narrow windows, split view and tab tooltip

**✅ Passed** · 8.1 s

**Steps**

1. Use four window widths and split view
2. Look for facts that are cut off
3. Point at a tab

**Checked results**

- ✅ window 1600 wide: 12 facts, none cut off at the edge or on top of another
- ✅ window 1150 wide: 10 facts, none cut off at the edge or on top of another
- ✅ window 900 wide: 7 facts, none cut off at the edge or on top of another
- ✅ window 720 wide: 7 facts, none cut off at the edge or on top of another
- ✅ split view shows the most important facts in the header of each terminal
- ✅ the tooltip of a tab has them too

![TC-325: Info line: narrow windows, split view and tab tooltip](images/tc-325.webp)

## TC-326 Themes: ten new ones and the gallery

**✅ Passed** · 13.2 s

**Steps**

1. Open View > Theme
2. Filter by light
3. Click each new theme
4. Choose other terminal colours
5. Measure the contrast of every text

**Checked results**

- ✅ eleven themes with a style of their own
- ✅ View > Theme shows all 23 as pictures
- ✅ Light shows only light ones
- ✅ graphite: one click applies it to window and terminal
- ✅ linen: one click applies it to window and terminal
- ✅ paper: one click applies it to window and terminal
- ✅ arctic: one click applies it to window and terminal
- ✅ deep-sea: one click applies it to window and terminal
- ✅ pine: one click applies it to window and terminal
- ✅ ember: one click applies it to window and terminal
- ✅ aurora: one click applies it to window and terminal
- ✅ ink: one click applies it to window and terminal
- ✅ blueprint: one click applies it to window and terminal
- ✅ clear-sight: one click applies it to window and terminal
- ✅ no two of them look the same
- ✅ terminal colours can differ from the window
- ✅ graphite: every text of the window has a contrast of at least 4.5
- ✅ linen: every text of the window has a contrast of at least 4.5
- ✅ paper: every text of the window has a contrast of at least 4.5
- ✅ arctic: every text of the window has a contrast of at least 4.5
- ✅ deep-sea: every text of the window has a contrast of at least 4.5
- ✅ pine: every text of the window has a contrast of at least 4.5
- ✅ ember: every text of the window has a contrast of at least 4.5
- ✅ aurora: every text of the window has a contrast of at least 4.5
- ✅ ink: every text of the window has a contrast of at least 4.5
- ✅ blueprint: every text of the window has a contrast of at least 4.5
- ✅ clear-sight: every text of the window has a contrast of at least 4.5

![TC-326: Themes: ten new ones and the gallery](images/tc-326.webp)

## TC-327 Futuristic look: connection states

**✅ Passed** · 0.6 s

**Steps**

1. Close and reopen a connection
2. Turn on 'reduce motion'

**Checked results**

- ✅ a closed connection says Offline
- ✅ ... and no speed or time is shown
- ✅ after reconnecting it says Online and the time starts again
- ✅ with 'reduce motion' in Windows nothing moves

![TC-327: Futuristic look: connection states](images/tc-327.webp)
