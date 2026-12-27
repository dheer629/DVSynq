# Help window

[Test report](README.md) · 6 test cases

## TC-283 Help: every tab

**✅ Passed** · 4.3 s

**Steps**

1. Press F1
2. Open each of the ten tabs
3. Jump to a part of the guide
4. Close with Esc

**Checked results**

- ✅ F1 opens Help on Start here
- ✅ the window is large
- ✅ there are eleven tabs
- ✅ start: at least 15 entries, only this tab is shown
- ✅ keys: at least 60 entries, only this tab is shown
- ✅ cmds: at least 160 entries, only this tab is shown
- ✅ build: at least 40 entries, only this tab is shown
- ✅ tricks: at least 40 entries, only this tab is shown
- ✅ menus: at least 95 entries, only this tab is shown
- ✅ marks: at least 20 entries, only this tab is shown
- ✅ brain: at least 20 entries, only this tab is shown
- ✅ cli: at least 30 entries, only this tab is shown
- ✅ fix: at least 20 entries, only this tab is shown
- ✅ guide: at least 40 entries, only this tab is shown
- ✅ no tab is wider than the window
- ✅ Ctrl+Tab goes to the next tab
- ✅ the index of the guide jumps to its part
- ✅ the guide shows formatted text, not marks
- ✅ Esc closes it, and nothing was sent to the server

![TC-283: Help: every tab](images/tc-283.webp)

## TC-284 Help: one search for all tabs

**✅ Passed** · 3.8 s

**Steps**

1. Press Ctrl+/
2. Search for keys, commands and problems
3. Compare the number on the tab with the matches
4. Search for nonsense

**Checked results**

- ✅ Ctrl+/ opens the shortcuts
- ✅ no shortcut has these words: Help goes to a tab that has them
- ✅ "tunnel": fix shows only matches, and the number on the tab is right
- ✅ "ctrl+shift+j": keys shows only matches, and the number on the tab is right
- ✅ "certificate expiry": cmds shows only matches, and the number on the tab is right
- ✅ "uniq": tricks shows only matches, and the number on the tab is right
- ✅ "Vault": menus shows only matches, and the number on the tab is right
- ✅ nothing found is said, and the text is not run as HTML
- ✅ an empty search shows everything again

![TC-284: Help: one search for all tabs](images/tc-284.webp)

## TC-285 Help: all features are explained

**✅ Passed** · 0.0 s

**Steps**

1. Compare the list with every menu
2. Look for entries without an explanation

**Checked results**

- ✅ every menu entry has an explanation
- ✅ and none is missing
- ✅ the keys in the list are the keys in the menus

![TC-285: Help: all features are explained](images/tc-285.webp)

## TC-286 Help: every button

**✅ Passed** · 17.0 s

**Steps**

1. Press every button in the tabs
2. Copy a command and fill one in
3. Check that nothing runs

**Checked results**

- ✅ 30 buttons in the tabs do their work without an error
- ✅ Put in Brain writes the question and does not send it
- ✅ every command has its colour
- ✅ Copy leaves Help open
- ✅ Fill in opens the command deck with this command
- ✅ it is typed at the prompt and not run
- ✅ Open starts the feature

![TC-286: Help: every button](images/tc-286.webp)

## TC-287 Help: command builder

**✅ Passed** · 5.4 s

**Steps**

1. Choose a task and fill in options
2. Compare the command, its colour and its explanation
3. Try spaces, quotes, ~ and * in values
4. Type a command at the prompt, then press Enter
5. Copy it and save it as a snippet

**Checked results**

- ✅ it starts with a finished command
- ✅ what is missing is shown in the command
- ✅ and it is not typed before it is filled in
- ✅ pods and namespaces on the screen are offered
- ✅ options appear in the right place, text is quoted
- ✅ colour and explanation of every step, without AI
- ✅ it warns when a command can never finish
- ✅ a task that deletes is red and starts as a test only
- ✅ text is quoted, but ~ and * in a path still work
- ✅ Copy
- ✅ Save as snippet adds one
- ✅ Reset
- ✅ Search finds tasks by their options
- ✅ Type at the prompt closes Help and types it, without Enter
- ✅ the command works on the server

![TC-287: Help: command builder](images/tc-287.webp)

## TC-288 Help: without AI, small window, light theme

**✅ Passed** · 3.4 s

**Steps**

1. Turn AI off and look for the Brain tab
2. Open Help in a small window and a light theme

**Checked results**

- ✅ AI off: no Brain tab
- ✅ ... and no button that needs AI
- ✅ it also fits a small window and a light theme
- ✅ asked again, the open window changes its tab

![TC-288: Help: without AI, small window, light theme](images/tc-288.webp)
