# What the kit found missing

[Test report](README.md) · 6 test cases

## TC-500 Every address, every kind of nonsense

**✅ Passed** · 11.8 s

**Steps**

1. Send 17 wrong bodies and 5 broken ones to each address of the program, in a cage that cannot write elsewhere
2. Send everything without the token
3. Start again

**Checked results**

- ✅ 105 addresses, 1533 wrong requests: each one is answered
- ✅ none takes longer than 12 s
- ✅ none breaks the program or gives a file away
- ✅ none makes it write outside of its folders
- ✅ the answers are words for people, not names of Python errors
- ✅ what was sent does not stop the next start
- ✅ afterwards the program still works
- ✅ without the token every address of the program is closed

![TC-500: Every address, every kind of nonsense](images/tc-500.webp)

## TC-501 Addresses that only scripts and browsers use

**✅ Passed** · 1.0 s

**Steps**

1. Read a terminal, the configuration and the chat state
2. Delete an attachment
3. Call the sign-in addresses with stolen codes

**Checked results**

- ✅ the whole text of a terminal as a file
- ✅ the configuration, without a password
- ✅ the state of the chat
- ✅ an attachment is deleted
- ✅ /auth/callback: a sign-in that nobody started is refused, in words
- ✅ /oauth/openai/callback: a sign-in that nobody started is refused, in words
- ✅ /oauth/openrouter/callback: a sign-in that nobody started is refused, in words
- ✅ /oauth/openrouter/callback/guess: a sign-in that nobody started is refused, in words
- ✅ the sign-in of OpenRouter: an address with a challenge, no secret in it
- ✅ the Windows file window on another system: said in words

![TC-501: Addresses that only scripts and browsers use](images/tc-501.webp)

## TC-502 Docks, dividers and the facts on the tabs

**✅ Passed** · 1.2 s

**Steps**

1. Hide and show each dock in the view menu
2. Double-click a divider
3. Hide a fact on the tabs and show everything

**Checked results**

- ✅ view menu: left dock
- ✅ ... and back
- ✅ view menu: right dock
- ✅ ... and back
- ✅ view menu: bottom dock
- ✅ ... and back
- ✅ view menu: Toolbar (all buttons)
- ✅ view menu: Slim view
- ✅ a double click on a divider: the default size again
- ✅ a fact is taken off the tabs
- ✅ Show everything

![TC-502: Docks, dividers and the facts on the tabs](images/tc-502.webp)

## TC-503 Command library and the table of an output

**✅ Passed** · 3.1 s

**Steps**

1. Copy a command
2. Double-click one
3. Copy a table as Markdown and JSON
4. Save it as CSV

**Checked results**

- ✅ a command of the library is copied
- ✅ a double click types it at the prompt, without Enter
- ✅ table: Copy as Markdown
- ✅ table: Copy as JSON
- ✅ table: Save as CSV, readable by Excel

![TC-503: Command library and the table of an output](images/tc-503.webp)

## TC-504 Files dropped on the windows that check them

**✅ Passed** · 4.4 s

**Steps**

1. Drop a manifest on Check YAML
2. Attach a version before
3. Drop a procedure on the validator

**Checked results**

- ✅ a manifest dropped on the window is checked
- ✅ with the version before: the change that Kubernetes refuses
- ✅ a procedure dropped on the validator is checked

![TC-504: Files dropped on the windows that check them](images/tc-504.webp)

## TC-505 Ctrl+S in windows, regex tester, this PC in Transfer

**✅ Passed** · 4.7 s

**Steps**

1. Press Ctrl+S in the Text workbench
2. Copy a grep command and find all
3. Refresh, go up, type paths and choose a place in Transfer

**Checked results**

- ✅ Ctrl+S in the Text workbench saves the text
- ✅ regex tester: the grep command
- ✅ regex tester: the hits in all tabs
- ✅ this PC in Transfer: refresh, up, a typed path
- ✅ a path that is not there: said in the list
- ✅ a place from the list

![TC-505: Ctrl+S in windows, regex tester, this PC in Transfer](images/tc-505.webp)
