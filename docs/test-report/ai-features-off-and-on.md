# AI features off and on

[Test report](README.md) · 5 test cases

## TC-296 Turn AI features off while Brain waits for an approval

**✅ Passed** · 1.8 s

**Steps**

1. Let Brain ask for approval
2. Choose AI > Turn off AI features
3. Answer No, then Yes

**Checked results**

- ✅ while Brain works DVSynq asks first, and No changes nothing
- ✅ Yes: the task stops
- ✅ the command that waited for approval did not run
- ✅ the Brain panel and the AI menu are gone
- ✅ a message says where to turn them on again

![TC-296: Turn AI features off while Brain waits for an approval](images/tc-296.webp)

## TC-297 Off: no AI in any menu, panel, dialog or tooltip

**✅ Passed** · 10.0 s

**Steps**

1. Open every menu, panel and dialog, the command palette, About and Settings
2. Look for anything AI in texts and tooltips

**Checked results**

- ✅ no AI in: main window with all toolbars
- ✅ menu file: no line at the start, at the end or twice
- ✅ no AI in: menu file
- ✅ menu edit: no line at the start, at the end or twice
- ✅ no AI in: menu edit
- ✅ menu view: no line at the start, at the end or twice
- ✅ no AI in: menu view
- ✅ menu session: no line at the start, at the end or twice
- ✅ no AI in: menu session
- ✅ menu tools: no line at the start, at the end or twice
- ✅ no AI in: menu tools
- ✅ menu window: no line at the start, at the end or twice
- ✅ no AI in: menu window
- ✅ menu help: no line at the start, at the end or twice
- ✅ no AI in: menu help
- ✅ palette, 'ai': only the switch
- ✅ palette, 'brain': only the switch
- ✅ palette, '?why': only the switch
- ✅ palette, 'explain': only the switch
- ✅ no AI in: command palette
- ✅ no AI in: panel sessions
- ✅ no AI in: panel tunnels
- ✅ no AI in: panel snippets
- ✅ no AI in: panel tools
- ✅ no AI in: panel sftp
- ✅ no AI in: panel kube
- ✅ no AI in: panel pulse
- ✅ no AI in: panel kb
- ✅ no AI in: panel docs
- ✅ no AI in: panel search
- ✅ no AI in: panel multirun
- ✅ no AI button below the search results of Memory
- ✅ no AI in: menu of a tab
- ✅ no AI in: menu of the terminal
- ✅ no AI in: menu of a session
- ✅ no AI in: menu of the view button
- ✅ no AI in: screenshots
- ✅ text workbench is open
- ✅ no AI in: text workbench
- ✅ filter lines is open
- ✅ no AI in: filter lines
- ✅ compare is open
- ✅ no AI in: compare
- ✅ new MOP is open
- ✅ no AI in: new MOP
- ✅ cheat sheet is open
- ✅ no AI in: cheat sheet
- ✅ network tools is open
- ✅ no AI in: network tools
- ✅ scripts is open
- ✅ no AI in: scripts
- ✅ session logs is open
- ✅ no AI in: session logs
- ✅ export terminals is open
- ✅ no AI in: export terminals
- ✅ new tunnel is open
- ✅ no AI in: new tunnel
- ✅ session window is open
- ✅ no AI in: session window
- ✅ vault is open
- ✅ no AI in: vault
- ✅ shortcuts is open
- ✅ no AI in: shortcuts
- ✅ safe diagnosis is open
- ✅ no AI in: safe diagnosis
- ✅ About lists only the other modules
- ✅ Settings, AI agent: only the switch

![TC-297: Off: no AI in any menu, panel, dialog or tooltip](images/tc-297.webp)

## TC-298 Off: no request leaves, whatever is pressed or sent

**✅ Passed** · 1.5 s

**Steps**

1. Press the AI shortcuts
2. Send AI messages past the window
3. Open every AI address
4. Type a line with # in the command bar
5. Run dvsynq ask

**Checked results**

- ✅ Control+Shift+A only says that AI is off
- ✅ Control+Shift+E only says that AI is off
- ✅ messages sent past the window are refused by the engine
- ✅ every AI address answers 403
- ✅ a line with # goes to the shell as it is
- ✅ nothing was sent to the provider
- ✅ dvsynq ask in the console says that AI is off

![TC-298: Off: no request leaves, whatever is pressed or sent](images/tc-298.webp)

## TC-299 Off: everything else works

**✅ Passed** · 2.9 s

**Steps**

1. Use the terminal, Transfer, Multi-run, Memory search, New MOP and Safe diagnosis
2. Reload
3. Save the settings

**Checked results**

- ✅ terminal
- ✅ Transfer lists files
- ✅ one command on two tabs
- ✅ Memory search
- ✅ New MOP
- ✅ Safe diagnosis checks the evidence on this PC
- ✅ the colours for safe and dangerous commands
- ✅ after a reload AI is still off
- ✅ Save in Settings does not turn it on

![TC-299: Off: everything else works](images/tc-299.webp)

## TC-300 On again: chat, settings and panel as before

**✅ Passed** · 9.8 s

**Steps**

1. Turn it on in Settings, with the button next to the logo, the View menu and the command palette
2. Compare the colours of the button and of every open tab, in four themes
3. Look at the chat and the settings
4. Ask Brain

**Checked results**

- ✅ provider, model, mode and limits are untouched
- ✅ the switch in Settings works at once and shows the options
- ✅ the Brain panel is back where it was
- ✅ the chat is still there
- ✅ the AI menu is back
- ✅ Brain answers and still knows the chat
- ✅ full look: the button next to the logo says AI ON or AI OFF and changes colour
- ✅ full look: every open tab changes colour too
- ✅ full look: the space bar turns it on again
- ✅ minimal look: the button next to the logo says AI ON or AI OFF and changes colour
- ✅ minimal look: every open tab changes colour too
- ✅ minimal look: the space bar turns it on again
- ✅ View > AI features switches off and on
- ✅ the command palette too

![TC-300: On again: chat, settings and panel as before](images/tc-300.webp)
