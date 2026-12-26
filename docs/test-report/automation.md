# Automation

[Test report](README.md) · 8 test cases

## TC-154 DVSynq Flow: snippets, macros, MultiExec and scripts in one panel

**✅ Passed** · 2.3 s

**Steps**

1. Open the Flow panel
2. Use a snippet, a macro, MultiExec and a script

**Checked results**

- ✅ inactive dock tabs' close buttons can't be hit by a click on the tab
- ✅ switching Flow/Tools tabs repeatedly never closes a panel
- ✅ Flow panel: snippets, macros, scripts & automation
- ✅ empty selection cannot broadcast
- ✅ MultiExec toggled from Flow
- ✅ Python scripts opened from Flow

![TC-154: DVSynq Flow: snippets, macros, MultiExec and scripts in one panel](images/tc-154.webp)

## TC-155 Button bar snippet

**✅ Passed** · 0.4 s

**Steps**

1. Pin a snippet
2. Click its button

**Checked results**

- ✅ button-bar snippet ran df -h

![TC-155: Button bar snippet](images/tc-155.webp)

## TC-156 Command builder snippet with {{placeholder}} choices

**✅ Passed** · 0.4 s

**Steps**

1. Run a snippet with placeholders
2. Choose the values

**Checked results**

- ✅ builder filled placeholder and ran it (real svc-b.log)

![TC-156: Command builder snippet with {{placeholder}} choices](images/tc-156.webp)

## TC-157 Snippet stops on focus change without retargeting

**✅ Passed** · 0.7 s

**Steps**

1. Start a multi-line snippet
2. Change the tab while it runs

**Checked results**

- ✅ first line reached original tab
- ✅ focus change cancelled remaining lines
- ✅ new focus received no lines

![TC-157: Snippet stops on focus change without retargeting](images/tc-157.webp)

## TC-158 Snippet menu: every entry; delete a macro

**✅ Passed** · 4.2 s

**Steps**

1. Create a snippet
2. Use every entry of its menu
3. Delete a macro

**Checked results**

- ✅ new snippet
- ✅ Snippet menu > Send to active
- ✅ Snippet menu > Send to all
- ✅ Snippet menu > Send to selected
- ✅ Snippet menu > Pin to button bar
- ✅ Snippet menu > Unpin
- ✅ Snippet menu > Edit
- ✅ Snippet menu > Ask AI
- ✅ Snippet menu > Delete
- ✅ a macro can be deleted

![TC-158: Snippet menu: every entry; delete a macro](images/tc-158.webp)

## TC-159 Macro record + replay

**✅ Passed** · 4.0 s

**Steps**

1. Record keys
2. Play them in another tab

**Checked results**

- ✅ macro recorded
- ✅ macro replayed

![TC-159: Macro record + replay](images/tc-159.webp)

## TC-160 SecureCRT-style Python script (dt API)

**✅ Passed** · 0.4 s

**Steps**

1. Write a Python script with dt.open, dt.run and dt.log
2. Run it

**Checked results**

- ✅ Python script opened a session and ran a real command

![TC-160: SecureCRT-style Python script (dt API)](images/tc-160.webp)

## TC-161 Scripts window: new, save, run, open, delete, write with AI

**✅ Passed** · 1.5 s

**Steps**

1. Create a script
2. Save, run, open and delete it
3. Let Brain write one

**Checked results**

- ✅ New gives an empty script
- ✅ Save and Run shows the output
- ✅ Save keeps the change
- ✅ a click in the list opens it
- ✅ Delete removes it
- ✅ AI: write script asks Brain, and says not to run it

![TC-161: Scripts window: new, save, run, open, delete, write with AI](images/tc-161.webp)
