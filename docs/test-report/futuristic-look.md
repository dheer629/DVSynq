# Futuristic look

[Test report](README.md) · 5 test cases

## TC-278 Futuristic look: every value in the header is true

**✅ Passed** · 8.6 s

**Steps**

1. Compare state, time online, size, graph and status bar with the connection
2. Wait and check that nothing is sent to the server

**Checked results**

- ✅ the futuristic look is on after installation
- ✅ the header says ONLINE, the session and the protocol
- ✅ the time online is the time since the sign-in
- ✅ the size is the size of the terminal
- ✅ the graph counts what the server sent
- ✅ the status bar counts too
- ✅ nothing is sent to the server for it

![TC-278: Futuristic look: every value in the header is true](images/tc-278.webp)

## TC-279 Futuristic look: no line, click or text is hidden

**✅ Passed** · 3.6 s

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

![TC-279: Futuristic look: no line, click or text is hidden](images/tc-279.webp)

## TC-280 Futuristic look: large output is as quick as before

**✅ Passed** · 10.8 s

**Steps**

1. Print 3 MB with and without the look
2. Compare the time

**Checked results**

- ✅ 3 MB of output: 1.53 s with the look, 1.31 s without

![TC-280: Futuristic look: large output is as quick as before](images/tc-280.webp)

## TC-281 Futuristic look: on, off, themes and high contrast

**✅ Passed** · 6.8 s

**Steps**

1. Switch in the View menu, Settings and the command palette
2. Reload
3. Try four themes and high contrast

**Checked results**

- ✅ View > Futuristic look turns it off: no header, more lines
- ✅ it stays off after a restart of the window
- ✅ Settings > General turns it on
- ✅ the command palette switches it twice
- ✅ windows-light: the look uses the colours of the theme
- ✅ dracula: the look uses the colours of the theme
- ✅ dvsynq: the look uses the colours of the theme
- ✅ high contrast always gets the plain look

![TC-281: Futuristic look: on, off, themes and high contrast](images/tc-281.webp)

## TC-282 Futuristic look: connection states

**✅ Passed** · 0.6 s

**Steps**

1. Close and reopen a connection
2. Turn on 'reduce motion'

**Checked results**

- ✅ a closed connection says OFFLINE
- ✅ ... and no speed or time is shown
- ✅ after reconnecting it says ONLINE and the time starts again
- ✅ with 'reduce motion' in Windows nothing moves

![TC-282: Futuristic look: connection states](images/tc-282.webp)
