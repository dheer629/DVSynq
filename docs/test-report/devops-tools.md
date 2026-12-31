# DevOps tools

[Test report](README.md) · 8 test cases

## TC-316 Command deck

**✅ Passed** · 5.2 s

**Steps**

1. Print a list of pods
2. Open the deck, search a command and fill it in
3. Count the bytes sent to the server
4. Try spaces, quotes and line breaks in a value

**Checked results**

- ✅ Ctrl+Shift+Q opens the deck with more than 150 commands
- ✅ typing words finds the command
- ✅ the pods on the screen are offered, also one without a hash in its name
- ✅ ... and the namespaces
- ✅ the exact command is shown, with its colour
- ✅ Enter types it at the prompt ...
- ✅ ... and does not run it
- ✅ with text at the prompt a second command is copied, not mixed in
- ✅ line breaks never get through
- ✅ a command that destroys is red
- ✅ odd characters stay text for the shell
- ✅ Save as snippet adds one and keeps all others
- ✅ the area buttons narrow the list

![TC-316: Command deck](images/tc-316.webp)

## TC-317 Ctrl + click on what the output shows

**✅ Passed** · 11.1 s

**Steps**

1. Ctrl + click a pod, unit, address, file and image
2. Choose a command from the menu
3. Click a path that covers two lines

**Checked results**

- ✅ Ctrl + click on a pod: commands for it
- ✅ the namespace of its line is used
- ✅ a normal click opens nothing
- ✅ nginx.service: Status of a service
- ✅ 192.0.2.44: Is a port open
- ✅ /var/log/nginx/error.log: Follow a system log file
- ✅ registry.example.net/shop/web:4.12.0: Layers of an image
- ✅ address and port go into the command
- ✅ a path over two screen lines is taken as a whole

![TC-317: Ctrl + click on what the output shows](images/tc-317.webp)

## TC-318 Output as a table and as a JSON tree

**✅ Passed** · 11.1 s

**Steps**

1. Open pods, df and ps as a table
2. Sort, filter and copy
3. Open JSON and run a copied path in jq

**Checked results**

- ✅ the last output becomes a table
- ✅ AGE sorts by time, not by letters
- ✅ RESTARTS sorts by number, highest first
- ✅ filter with words and -words
- ✅ Copy as JSON takes the rows you see
- ✅ several tables in one output: a button for each, the longest first
- ✅ ... and a click shows the other one
- ✅ real output of df: a table
- ✅ df: every row has all columns
- ✅ real output of ps: a table
- ✅ ps: every row has all columns
- ✅ real output of ls: a table or a clear message
- ✅ JSON opens as a tree, and a copied path works in the real jq

![TC-318: Output as a table and as a JSON tree](images/tc-318.webp)

## TC-319 Question before a red command on production

**✅ Passed** · 8.2 s

**Steps**

1. Mark a session as production
2. Run red commands: typed, pasted, from the history and the command bar
3. Answer No and Yes
4. Turn the question off

**Checked results**

- ✅ a normal system: no question
- ✅ right-click on the tab marks it: red PROD
- ✅ the mark is saved with the session, and only there
- ✅ a command that only reads runs without a question
- ✅ a red command asks and names the system and the command
- ✅ No: it is not run and stays at the prompt
- ✅ Yes: it runs
- ✅ also for a command from the history of the shell (↑)
- ✅ also when Enter comes before the server has echoed the text
- ✅ ... and the whole command is shown, not the part on the screen
- ✅ also for pasted lines
- ✅ also from the command bar
- ✅ the check takes 3 ms
- ✅ the question can be turned off in Settings
- ✅ the mark can be removed

![TC-319: Question before a red command on production](images/tc-319.webp)

## TC-320 Time of a command and Kubernetes context

**✅ Passed** · 6.6 s

**Steps**

1. Run a command of two seconds
2. Run kubectl with a context
3. Let a long command end in another tab

**Checked results**

- ✅ the header shows how long the last command took
- ✅ ... and the context and namespace of the last kubectl
- ✅ the deck uses them too
- ✅ a long command that ends in another tab is announced

![TC-320: Time of a command and Kubernetes context](images/tc-320.webp)

## TC-321 Jump between commands and errors

**✅ Passed** · 5.1 s

**Steps**

1. Print several outputs with an error
2. Press the keys
3. Try them in a full-screen program

**Checked results**

- ✅ Ctrl+Alt+↑ goes to the command before
- ✅ ... and to the one before that
- ✅ Ctrl+Alt+↓ goes forward
- ✅ Ctrl+Alt+PgDn goes to the next error
- ✅ a full-screen program keeps its keys

![TC-321: Jump between commands and errors](images/tc-321.webp)

## TC-322 DevOps features: quiet and quick

**✅ Passed** · 4.6 s

**Steps**

1. Wait and check that nothing is sent
2. Print 60,000 lines and read the screen

**Checked results**

- ✅ nothing is sent to the server by itself
- ✅ 60,000 lines in 0.3 s, and reading the screen takes 36 ms

![TC-322: DevOps features: quiet and quick](images/tc-322.webp)

## TC-323 Large output: complete, and Ctrl+C works at once

**✅ Passed** · 9.2 s

**Steps**

1. Print 300,000 numbered lines and check that none is missing
2. Print a log with errors without end and press Ctrl+C
3. Print a large output while the window is minimized

**Checked results**

- ✅ 300,000 lines arrive
- ✅ no line is missing, twice or out of order
- ✅ the engine keeps the same lines
- ✅ Ctrl+C stops an endless log within 5 s (0.5 s)
- ✅ the reader goes on afterwards
- ✅ and the terminal answers
- ✅ a minimized window does not hold the server up
- ✅ ... and shows everything afterwards

![TC-323: Large output: complete, and Ctrl+C works at once](images/tc-323.webp)
