# MOP validator

[Test report](README.md) · 5 test cases

## TC-311 Check a MOP: from Memory (RAG)

**✅ Passed** · 1.6 s

**Steps**

1. Choose a bad and a good procedure from Memory
2. Check all at once
3. Open one from the list

**Checked results**

- ✅ Memory, Documents and other files can be chosen
- ✅ without a result the buttons wait
- ✅ a bad procedure from Memory: not ready
- ✅ the corrected characters are offered
- ✅ a good procedure: no problem found, all 8 parts present
- ✅ similar procedures of Memory are named
- ✅ all procedures at once, each with its result
- ✅ one click opens the details, and back again
- ✅ the list is back

![TC-311: Check a MOP: from Memory (RAG)](images/tc-311.webp)

## TC-312 Check a MOP: details, lines, commands, report

**✅ Passed** · 1.3 s

**Steps**

1. Show only what must be fixed
2. Click a line number
3. Open the list of commands
4. Copy a correction
5. Copy and save the report

**Checked results**

- ✅ only the points to fix
- ✅ the line number shows the line in the document
- ✅ all commands in order with their colour
- ✅ the correction is on the clipboard
- ✅ the report is Markdown with findings and commands
- ✅ the report is saved in Downloads

![TC-312: Check a MOP: details, lines, commands, report](images/tc-312.webp)

## TC-313 Check a MOP: attached, dropped and pasted

**✅ Passed** · 1.1 s

**Steps**

1. Attach a Word file, a Markdown file and an old .doc
2. Drop a file
3. Paste text

**Checked results**

- ✅ three attached files, one that cannot be read says what to do
- ✅ Word: sections and commands without any markup
- ✅ Markdown: the missing rollback
- ✅ a dropped file
- ✅ pasted text
- ✅ nothing of these files is kept

![TC-313: Check a MOP: attached, dropped and pasted](images/tc-313.webp)

## TC-314 Check a MOP: reference, Documents and Memory panels

**✅ Passed** · 1.0 s

**Steps**

1. Compare with an approved procedure
2. Use the buttons in Documents and Memory

**Checked results**

- ✅ compared with an approved procedure: its command is missing here
- ✅ the button of a document checks it
- ✅ the same from a file open in Memory

![TC-314: Check a MOP: reference, Documents and Memory panels](images/tc-314.webp)

## TC-315 Check a MOP: Brain review, without AI, small window

**✅ Passed** · 1.6 s

**Steps**

1. Ask Brain for a review
2. Turn AI off
3. Make the window small
4. Count what was sent to the terminals

**Checked results**

- ✅ Brain gets the document by name, and is told to run nothing
- ✅ pasted text goes along as an attachment
- ✅ with AI off everything works, only the Brain button is gone
- ✅ it fits a small window
- ✅ no command was sent to a terminal in the whole test

![TC-315: Check a MOP: Brain review, without AI, small window](images/tc-315.webp)
