# Keys on every button and option

[Test report](README.md) · 15 test cases

## TC-060 Menus: an underlined letter on every entry

**✅ Passed** · 5.6 s

**Steps**

1. Open each menu with Alt and its letter
2. Type the underlined letter of every entry
3. Check that exactly this entry runs

**Checked results**

- ✅ the menu names show their letter
- ✅ Alt+F, file: each of 10 entries has its own underlined letter
- ✅ Alt+F, file: every letter runs its own entry
- ✅ Alt+F, file: the letter is part of the name
- ✅ Alt+E, edit: each of 9 entries has its own underlined letter
- ✅ Alt+E, edit: every letter runs its own entry
- ✅ Alt+E, edit: the letter is part of the name
- ✅ Alt+V, view: each of 21 entries has its own underlined letter
- ✅ Alt+V, view: every letter runs its own entry
- ✅ Alt+V, view: the letter is part of the name
- ✅ Alt+S, session: each of 13 entries has its own underlined letter
- ✅ Alt+S, session: every letter runs its own entry
- ✅ Alt+S, session: the letter is part of the name
- ✅ Alt+T, tools: each of 13 entries has its own underlined letter
- ✅ Alt+T, tools: every letter runs its own entry
- ✅ Alt+T, tools: the letter is part of the name
- ✅ Alt+H, help: each of 6 entries has its own underlined letter
- ✅ Alt+H, help: every letter runs its own entry
- ✅ Alt+H, help: the letter is part of the name

![TC-060: edit](images/tc-060-edit.webp)

![TC-060: file](images/tc-060-file.webp)

![TC-060: help](images/tc-060-help.webp)

![TC-060: session](images/tc-060-session.webp)

![TC-060: tools](images/tc-060-tools.webp)

![TC-060: view](images/tc-060-view.webp)

## TC-061 Right-click menus: an underlined letter on every entry

**✅ Passed** · 5.1 s

**Steps**

1. Open eight right-click and button menus
2. Type the letter of every entry

**Checked results**

- ✅ Session in the tree: each of 12 entries has its own underlined letter
- ✅ Session in the tree: every letter runs its own entry
- ✅ Session in the tree: the letter is part of the name
- ✅ Folder: each of 7 entries has its own underlined letter
- ✅ Folder: every letter runs its own entry
- ✅ Folder: the letter is part of the name
- ✅ Tab: each of 18 entries has its own underlined letter
- ✅ Tab: every letter runs its own entry
- ✅ Tab: the letter is part of the name
- ✅ Terminal: each of 11 entries has its own underlined letter
- ✅ Terminal: every letter runs its own entry
- ✅ Terminal: the letter is part of the name
- ✅ Panel: each of 8 entries has its own underlined letter
- ✅ Panel: every letter runs its own entry
- ✅ Panel: the letter is part of the name
- ✅ View button: each of 27 entries has its own underlined letter
- ✅ View button: every letter runs its own entry
- ✅ View button: the letter is part of the name
- ✅ Screenshots: each of 4 entries has its own underlined letter
- ✅ Screenshots: every letter runs its own entry
- ✅ Screenshots: the letter is part of the name
- ✅ Chat export: each of 7 entries has its own underlined letter
- ✅ Chat export: every letter runs its own entry
- ✅ Chat export: the letter is part of the name
- ✅ the tab menu shows the direct shortcuts
- ✅ the menu of another tab does not, because shortcuts act on the current tab
- ✅ Esc closes it

![TC-061: tab menu](images/tc-061-tab-menu.webp)

## TC-062 Menus and key tips never type into the terminal

**✅ Passed** · 2.4 s

**Steps**

1. Type letters with a menu or the keys open
2. Look at the terminal
3. Press Alt twice, Alt+Tab and another shortcut
4. Switch on Pass Ctrl and Alt keys to shell

**Checked results**

- ✅ arrow keys move the bar
- ✅ from the last entry to the first
- ✅ → opens the next menu
- ✅ letters typed for menus and key tips never reach the shell
- ✅ Alt shows the keys, Alt again hides them
- ✅ another shortcut still works while the keys are shown
- ✅ typing works as before afterwards
- ✅ Alt+Tab does not show them
- ✅ with 'Pass Ctrl and Alt keys to shell' Alt+F goes to the shell

![TC-062: Menus and key tips never type into the terminal](images/tc-062.webp)

## TC-063 Alt: a key on every button and field

**✅ Passed** · 5.8 s

**Steps**

1. Show all toolbars
2. Tap Alt
3. Type the key of each button
4. Check that exactly this button is pressed
5. Repeat for each panel

**Checked results**

- ✅ after the first letter only the matching keys stay
- ✅ Main window with all toolbars: 120 buttons and fields, each with its own key
- ✅ Main window with all toolbars: every key presses its own button
- ✅ panel tunnels: no visible button without a key
- ✅ panel snippets: no visible button without a key
- ✅ panel tools: no visible button without a key
- ✅ panel sftp: no visible button without a key
- ✅ panel kube: no visible button without a key
- ✅ panel pulse: no visible button without a key
- ✅ panel kb: no visible button without a key
- ✅ panel docs: no visible button without a key

![TC-063: keytips](images/tc-063-keytips.webp)

![TC-063: after q](images/tc-063-after-q.webp)

## TC-064 Alt in dialogs: a key on every option

**✅ Passed** · 9.2 s

**Steps**

1. Open 14 dialogs
2. Tap Alt
3. Type the key of each option

**Checked results**

- ✅ Settings: 34 buttons and fields, each with its own key
- ✅ Settings: every key presses its own button
- ✅ Settings: Esc hides the keys, the dialog stays open
- ✅ Session window: 48 buttons and fields, each with its own key
- ✅ Session window: every key presses its own button
- ✅ Session window: Esc hides the keys, the dialog stays open
- ✅ Screenshots: 14 buttons and fields, each with its own key
- ✅ Screenshots: every key presses its own button
- ✅ Export terminal output: 20 buttons and fields, each with its own key
- ✅ Export terminal output: every key presses its own button
- ✅ Export terminal output: Esc hides the keys, the dialog stays open
- ✅ Export configuration: 10 buttons and fields, each with its own key
- ✅ Export configuration: every key presses its own button
- ✅ Import: 6 buttons and fields, each with its own key
- ✅ Import: every key presses its own button
- ✅ New MOP: 21 buttons and fields, each with its own key
- ✅ New MOP: every key presses its own button
- ✅ Cheat sheet: 17 buttons and fields, each with its own key
- ✅ Cheat sheet: every key presses its own button
- ✅ Text workbench: 48 buttons and fields, each with its own key
- ✅ Text workbench: every key presses its own button
- ✅ Network tools: 7 buttons and fields, each with its own key
- ✅ Network tools: every key presses its own button
- ✅ Vault: 8 buttons and fields, each with its own key
- ✅ Vault: every key presses its own button
- ✅ New tunnel: 11 buttons and fields, each with its own key
- ✅ New tunnel: every key presses its own button
- ✅ Regex tester: 13 buttons and fields, each with its own key
- ✅ Regex tester: every key presses its own button
- ✅ JWT decoder: 8 buttons and fields, each with its own key
- ✅ JWT decoder: every key presses its own button

![TC-064: export terminal output](images/tc-064-export-terminal-output.webp)

![TC-064: session window](images/tc-064-session-window.webp)

![TC-064: settings](images/tc-064-settings.webp)

## TC-065 Hovering: name and keys of every button

**✅ Passed** · 17.8 s

**Steps**

1. Point at every button
2. Read its tooltip

**Checked results**

- ✅ hovering shows the name and the keys for each of 111 buttons
- ✅ the tooltip goes away
- ✅ #btn-settings: Ctrl+,
- ✅ #hb-recon: Ctrl+Shift+R
- ✅ [data-panel=kube]: Ctrl+Shift+4
- ✅ #hb-save: Ctrl+S
- ✅ #btn-palette: Ctrl+Shift+P
- ✅ #menubar [data-menu=file]: Alt+F
- ✅ no second tooltip from the browser, and the title is back afterwards

![TC-065: tooltip](images/tc-065-tooltip.webp)

## TC-066 New direct shortcuts

**✅ Passed** · 6.0 s

**Steps**

1. Press Ctrl+Shift+1 to 8, Ctrl+Shift+R, Ctrl+Shift+F9 and Ctrl+Shift+F10
2. Read the palette and the keyboard guide

**Checked results**

- ✅ Ctrl+Shift+1: sessions
- ✅ Ctrl+Shift+2: tunnels
- ✅ Ctrl+Shift+3: snippets
- ✅ Ctrl+Shift+4: kube
- ✅ Ctrl+Shift+5: pulse
- ✅ Ctrl+Shift+6: kb
- ✅ Ctrl+Shift+7: docs
- ✅ Ctrl+Shift+8: sftp
- ✅ Ctrl+Shift+R asks before it ends a live connection
- ✅ ... and reconnects
- ✅ Ctrl+Shift+F9 starts and stops a macro
- ✅ Ctrl+Shift+F10: screenshots of all tabs
- ✅ the command palette shows the keys
- ✅ Esc closes the palette
- ✅ the keyboard guide explains Alt and lists the new keys

![TC-066: palette](images/tc-066-palette.webp)

## TC-067 Session list with the standard keys

**✅ Passed** · 6.2 s

**Steps**

1. Move with the arrow keys, Home, End and letters
2. Press Enter, F2, Del, Alt+Enter, Shift+F10 and the menu key
3. Look at the saved sessions

**Checked results**

- ✅ F5 refreshes the list
- ✅ Home: the first entry
- ✅ → opens a folder
- ✅ → again goes into it
- ✅ Enter opens a folder, ↓ goes on
- ✅ ← goes to the folder
- ✅ ← closes it
- ✅ End: the last entry
- ✅ typing a name goes to it
- ✅ F2 renames a session and keeps the rest
- ✅ the renamed session stays chosen
- ✅ Alt+Enter: its settings
- ✅ Esc closes, and the focus is back in the list
- ✅ Shift+F10: its right-click menu
- ✅ the menu key does the same
- ✅ Del asks first
- ✅ ... and deletes
- ✅ F2 renames a folder, with everything in it
- ✅ ↓ goes from the filter to the first session
- ✅ Enter connects
- ✅ Esc empties the filter
- ✅ Esc again goes to the terminal

![TC-067: tree](images/tc-067-tree.webp)

## TC-068 File lists with the keys of Windows Explorer

**✅ Passed** · 9.8 s

**Steps**

1. Select with the arrow keys
2. Copy with Ctrl+C and Ctrl+V in both directions
3. Press F2, Del, F5, Enter, Alt+↑ and Ctrl+Shift+N
4. Look at the files on the server and this PC

**Checked results**

- ✅ Ctrl+Shift+8 opens Transfer
- ✅ arrow keys choose a file
- ✅ Shift+↓ chooses more
- ✅ Ctrl+C here and Ctrl+V on the server side upload both files
- ✅ typing a letter chooses, F2 renames on the server
- ✅ ... and back to this PC
- ✅ F5 refreshes the list
- ✅ ... and copies nothing
- ✅ Del on several files asks once and names them
- ✅ ... and deletes them
- ✅ Ctrl+Shift+N: new folder
- ✅ Enter opens a folder
- ✅ Alt+↑ goes up

![TC-068: files](images/tc-068-files.webp)

## TC-069 Dialogs with the standard keys

**✅ Passed** · 2.0 s

**Steps**

1. Press Ctrl+Tab, Tab, Enter and Esc in dialogs
2. Check where the focus goes

**Checked results**

- ✅ Ctrl+Tab and Ctrl+Shift+Tab change the page
- ✅ Ctrl+PgDn too, and the terminal tab stays
- ✅ Tab stays inside the dialog
- ✅ Esc closes it, also when nothing has the focus
- ✅ the focus is back in the terminal
- ✅ Enter in a text box of several lines makes a new line
- ✅ Enter in a field presses the main button
- ✅ in the list of forwards Enter adds the forward

![TC-069: Dialogs with the standard keys](images/tc-069.webp)

## TC-070 F5, F6, F10, F11, Shift+F10, menu key, scrolling

**✅ Passed** · 8.0 s

**Steps**

1. Press each key at the prompt and in a full-screen program
2. Scroll with the keyboard
3. Check that F5 never reloads the window

**Checked results**

- ✅ F6 goes through the parts of the window
- ✅ Shift+F6 goes back
- ✅ Ctrl+F6 and Ctrl+Shift+F6: next and previous tab
- ✅ F10 is the same as Alt
- ✅ Shift+F10 opens the menu of the terminal
- ✅ the menu key too, and it pastes nothing
- ✅ F11: full screen on and off
- ✅ Ctrl+Shift+Home, End, ↓ and Shift+PgDn scroll
- ✅ a full-screen program gets F6, F10 and F11 itself
- ✅ F5 and Ctrl+R never reload the window under the terminals

![TC-070: F5, F6, F10, F11, Shift+F10, menu key, scrolling](images/tc-070.webp)

## TC-071 Print, save as, close and reopen

**✅ Passed** · 4.0 s

**Steps**

1. Press Ctrl+P with and without a selection
2. Press Ctrl+Shift+S
3. Close a tab and press Ctrl+Shift+T

**Checked results**

- ✅ Ctrl+P prints the output of this tab
- ✅ ... or only the selection
- ✅ Ctrl+Shift+S: save as, with type and place
- ✅ Ctrl+W closes
- ✅ Ctrl+Shift+T opens the closed tab again
- ✅ Alt+Enter: the settings of the current session
- ✅ nothing to reopen is explained

![TC-071: Print, save as, close and reopen](images/tc-071.webp)

## TC-072 Keys are readable in every theme

**✅ Passed** · 12.0 s

**Steps**

1. Choose each of the 22 themes
2. Measure the contrast of the keys

**Checked results**

- ✅ keys and the marked entry are readable in all 22 themes

![TC-072: light](images/tc-072-light.webp)

## TC-073 Every shortcut does what it did before

**✅ Passed** · 103.2 s

**Steps**

1. Press 179 key combinations with the focus in a terminal, in the slim view and with all toolbars
2. Compare what happens with the list recorded from version 1.1.56

**Checked results**

- ✅ slim view: 137 of 179 key combinations do something, each as recorded
- ✅ all toolbars: 137 of 179 key combinations do something, each as recorded

![TC-073: Every shortcut does what it did before](images/tc-073.webp)

## TC-074 Alt+A and Alt+W open their menus

**✅ Passed** · 2.2 s

**Steps**

1. Press Alt+A and Alt+W in the slim view
2. Look at the entries
3. Turn AI off and press them again

**Checked results**

- ✅ Alt+A opens its menu although it has no button
- ✅ Alt+W opens its menu although it has no button
- ✅ Alt+W also lists the open tabs
- ✅ with AI off there is no Brain menu
- ✅ ... and the other one still works
- ✅ the menus write nothing in the terminal

![TC-074: alt a](images/tc-074-alt-a.webp)

![TC-074: alt w](images/tc-074-alt-w.webp)
