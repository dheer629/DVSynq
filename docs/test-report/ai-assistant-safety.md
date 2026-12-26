# AI assistant: safety

[Test report](README.md) · 10 test cases

## TC-275 Reject with a note

**✅ Passed** · 0.7 s

**Steps**

1. Reject a command and write why

**Checked results**

- ✅ the note reaches the AI and the command did not run
- ✅ the note is shown in the chat

![TC-275: Reject with a note](images/tc-275.webp)

## TC-276 Approve read-only commands for this task

**✅ Passed** · 0.9 s

**Steps**

1. Choose Allow read-only commands for this task
2. Let Brain try a change

**Checked results**

- ✅ read-only command: card offers approval for the whole task
- ✅ the next read-only command ran without asking, marked pre-approved
- ✅ a change still asks, without that option
- ✅ Alt+N rejects

![TC-276: Approve read-only commands for this task](images/tc-276.webp)

## TC-277 Every command explained; copy it, save it, save the chat

**✅ Passed** · 1.4 s

**Steps**

1. Read the explanation of each step
2. Copy it
3. Save it
4. Save the chat

**Checked results**

- ✅ no explanation from the AI: the card says so and offers to ask
- ✅ then the card has What it does, Why it is needed and DVSynq's own step by step
- ✅ Copy: command, what, why, steps, target and risk in one text
- ✅ Save writes the same text to Downloads
- ✅ the message does not cover the message box
- ✅ Approve and Reject stay in view while the card is read from the top
- ✅ editing the command marks the AI text as outdated
- ✅ the edited command is explained again before it runs
- ✅ Save whole chat to Downloads (Markdown)
- ✅ Save all commands + summaries

![TC-277: Every command explained; copy it, save it, save the chat](images/tc-277.webp)

## TC-278 Brain opens sessions only after approval, several with one card

**✅ Passed** · 2.0 s

**Steps**

1. Ask Brain to open one session, then several
2. Untick one
3. Reject

**Checked results**

- ✅ one card lists every session with its address, folder and production label; nothing is open yet
- ✅ commands that run by themselves on opening are shown
- ✅ the button follows the ticks
- ✅ exactly the ticked sessions are open and connected
- ✅ your view stays on your tab
- ✅ already open: the card says so
- ✅ rejected: no new tab

![TC-278: Brain opens sessions only after approval, several with one card](images/tc-278.webp)

## TC-279 Stay on the current tab, ask before another one

**✅ Passed** · 2.7 s

**Steps**

1. Let Brain ask for another tab
2. Look at the card and the tab bar
3. Choose Use this tab instead

**Checked results**

- ✅ the current tab is named above the message box
- ✅ both commands ran on ALPHA although BRAVO was in view
- ✅ the card lists the tab with its number and 'Other tab'; the tab bar marks it
- ✅ a read-only command is green and says SAFE
- ✅ a command for BRAVO is marked 'Not your current tab' with clear buttons
- ✅ Alt+Y does not approve another tab
- ✅ the mark goes away once answered
- ✅ 'Use ALPHA instead' reviews and runs it on ALPHA
- ✅ reading another tab's screen asks too
- ✅ after Allow it is read

![TC-279: Stay on the current tab, ask before another one](images/tc-279.webp)

## TC-280 Colour code: safe, check first, not safe

**✅ Passed** · 4.2 s

**Steps**

1. Ask for commands
2. Look at each line
3. Type commands in the command bar
4. Look at the cards

**Checked results**

- ✅ each suggested command has its own colour: green, amber, red
- ✅ the block says NOT SAFE in words
- ✅ other code is not coloured
- ✅ the text for copy and run is unchanged
- ✅ command bar: 'uptime' shows SAFE
- ✅ command bar: 'systemctl restart nginx' shows NOT SAFE
- ✅ command bar: 'some-unknown-tool --x' shows CHECK FIRST
- ✅ approval card for 'rm -rf /srv/x' is danger
- ✅ approval card for 'touch /tmp/x' is check

![TC-280: Colour code: safe, check first, not safe](images/tc-280.webp)

## TC-281 AI commands are shown in the target terminal and run only after approval (auto and ask)

**✅ Passed** · 2.6 s

**Steps**

1. Use Ask and Auto mode
2. Approve a command
3. Look at the terminal

**Checked results**

- ✅ auto: the command waits for approval and has not run
- ✅ auto: the approval card names the target terminal
- ✅ auto: after approval it runs in the visible terminal
- ✅ auto: it ran once, only in ALPHA
- ✅ ask: the command waits for approval and has not run
- ✅ ask: the approval card names the target terminal
- ✅ ask: after approval it runs in the visible terminal
- ✅ ask: it ran once, only in ALPHA

![TC-281: AI commands are shown in the target terminal and run only after approval (auto and ask)](images/tc-281.webp)

## TC-282 Approval modes: readonly / ask (reject + approve) / auto / dangerous

**✅ Passed** · 5.5 s

**Steps**

1. Use Read-only, Ask and Auto
2. Try a dangerous command in each

**Checked results**

- ✅ readonly: write command denied, nothing changed
- ✅ ask: approval card shows command + reason
- ✅ ask + Reject: command not run
- ✅ ask + Approve: command ran on the real host
- ✅ auto: command waits for approval
- ✅ auto: approved command ran
- ✅ auto: dangerous command (rm -rf) STILL needs approval + impact warning

![TC-282: Approval modes: readonly / ask (reject + approve) / auto / dangerous](images/tc-282.webp)

## TC-283 Privacy masking on / off

**✅ Passed** · 2.2 s

**Steps**

1. Send text with secrets, with masking on and off
2. Read what the provider received

**Checked results**

- ✅ privacy ON: IMSI never leaves the PC (pseudonymised)
- ✅ privacy OFF: sent as typed

![TC-283: Privacy masking on / off](images/tc-283.webp)

## TC-284 Access: start token, no secrets in the window's data, no path escape

**✅ Passed** · 0.0 s

**Steps**

1. Call every address without the start token
2. Look for passwords in the data and on disk
3. Ask for paths outside the folders

**Checked results**

- ✅ without the start token every address is refused
- ✅ the state sent to the window has no password or key
- ✅ paths outside the folders are refused
- ✅ the server listens on this PC only
- ✅ saved passwords are encrypted on disk
