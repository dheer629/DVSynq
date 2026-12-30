# Brain, the AI assistant

Brain answers questions about what is on your screen, runs checks, compares hosts, repairs tunnels and writes documents. Set up an [AI provider](ai-providers.md) first, then press **Ctrl+Shift+A**.

![Brain found why a pod keeps restarting and lists its evidence](images/brain-answer.webp)

Try one of these:

- *Why does checkout keep restarting?*
- *Compare app.conf on lon-web-01 and osl-web-01.*
- *My tunnel to port 6443 fails. Find out why.*
- *Write a procedure of what we did.*

Brain can be wrong. Check its evidence against the terminal, especially before a change.

## Turn AI off

The button next to the logo shows whether AI is on. Click it to turn all AI off or on. It works at once and for every tab.

![Button next to the logo: green AI ON, and red AI OFF with every open tab marked NO AI](images/ai-button.webp)

| | Button | Every open tab |
|---|---|---|
| AI is on | Green, **AI ON** | Green mark **AI** |
| AI is off | Red outline, **AI OFF** | Grey mark **NO AI** |

The same switch is in **Tools → AI features** and in **Settings → AI agent**.

![The switch in Settings with AI features turned off](images/ai-off.webp)

- The Brain panel and every AI button, menu entry, shortcut and result in the box disappear.
- DVSynq sends nothing to an AI provider. `dvsynq ask`, `dvsynq ai` and `dvsynq login` stop with a message.
- If Brain is working, DVSynq asks first and then stops the task.
- Terminals, Transfer, Tunnels, Kubernetes, Health, the [DevOps tools](devops-tools.md), Memory search, procedures and all other tools work as before. **Tools → Diagnose** then opens the local part of [Safe diagnosis](#safe-diagnosis).
- Your provider, keys and conversations are kept. Turn the switch on again and they are back.

Restoring a configuration can turn AI off, but never on.

## Approve or reject a command

Brain never runs a shell command without your approval. The command appears on a card first, and after approval it runs in your terminal, where you can see it.

![An approval card](images/brain-card.webp)

| Part of the card | Written by |
|---|---|
| **What it does** | The AI |
| **Why it is needed** | The AI |
| **Step by step** | DVSynq, from the command itself and without AI |

Compare the three. If they do not match, reject the command. DVSynq says so when it does not know a program.

The colour and the label come from DVSynq's own rules, not from the AI. Commands in Brain's answers, the command bar, snippets and the command history use the same colours, line by line.

| Label | Meaning |
|---|---|
| 🟢 **SAFE** | Only reads |
| 🟠 **CHECK FIRST** | Changes something, can show secrets, or DVSynq does not know it |
| 🔴 **NOT SAFE** | Can delete, stop or restart something |

The rules can be wrong. Read the command, also when it is green.

![Suggested commands in green, amber and red](images/brain-colours.webp)

| Button | Result |
|---|---|
| **Approve** (**Alt+Y**) | Runs the command once, in the terminal named on the card |
| **Reject** (**Alt+N**) | Does not run it |
| **Reject with a note** | Does not run it and tells Brain what to do instead |
| **Approve read-only for this task** | Also approves further read-only commands in the same terminal until this task ends. Changes, and commands that print secrets, still ask. |
| **Ask AI to explain first** | Appears when the AI gave no explanation. Nothing runs until it has. |

You can edit the command on the card. It is then checked and explained again before it runs.

### Have a command checked by somebody else

**Copy command + summary** copies the command, target, risk, both explanations and the steps as one text. **Save to Downloads** writes the same to a file. Both also work after you have answered, and then include the result.

### Approval modes

Choose the mode at the top of the panel.

| Mode | Behaviour |
|---|---|
| **Read-only** | Refuses every change |
| **Ask before changes** (default) | Asks before every shell command and every change |
| **Auto** | Can do harmless steps in DVSynq itself without asking. The list below still asks. |

In every mode, Brain asks before it:

- runs a command, on a host or on your PC
- opens, duplicates or reconnects a session
- lists, reads, changes or copies files on a host
- creates, starts or repairs a tunnel, or checks a network address
- opens another program or takes a picture of your screen

Read-only mode refuses the ones that change something. There are no background commands: each one runs in a terminal you can see.

## Which terminal Brain uses

A task stays on the tab where you sent the message, even if you look at another tab meanwhile. The line above the message box names it.

**Will run in** on the card lists every tab with its number, marked **Current tab** or **Other tab**. The tab bar marks the same tabs with **Brain asks** until you answer. Click a tab on the card to look at it first.

If Brain wants another tab, the card says **Not your current tab**. Run it there, use your current tab instead, or reject it.

![A card for another tab, marked as production](images/brain-other-tab.webp)

- Name a tab in your message, such as *compare with osl-web-01*, and Brain may read it without asking. Commands there still need approval.
- If you close the tab of a task, the task stops. It never moves to another tab.
- The **PRODUCTION** label appears when the tab's name, folder or host contains `prod`, `production`, `prd` or `live`, or when you marked the session yourself. See [Production guard](devops-tools.md#production-guard).

### Open sessions

Ask Brain to open a session, or several: *Open all web servers in Shop/London*. It can also suggest this when a task needs a host that is not open. Nothing opens before you approve.

![Card that asks to open three sessions](images/brain-open-sessions.webp)

The card shows each session's address, folder, **PRODUCTION** label, jump host and the commands it runs on opening. Untick what you do not want, then choose **Open**. Your view stays on your tab, and every command in a new tab still asks.

## Keep typing while Brain works

The message box stays open during a task. The main button always says what Enter does.

| Brain is | Enter | Ctrl+Enter |
|---|---|---|
| idle | Sends | Sends |
| working | **Queues** the message for after this task | **Sends it now**, and Brain changes course |
| waiting for approval | **Sends it now**. The card is declined and nothing runs. | **Queues** it |

![A new instruction typed while an approval waits. Enter sends it now.](images/brain-send-now.webp)

![Two messages in the queue](images/brain-queue.webp)

- Edit, reorder, remove or send queued messages. The queue pauses after an error or **Stop**, until you choose **Resume**.
- **Stop**, or **Esc** in an empty box, ends the task. A command already running in the terminal continues. Press **Ctrl+C** there.

## Edit, retry and find conversations

- Point at one of your messages and choose ✎ to change it. Both versions are kept, and **‹ 1/2 ›** switches between them. Commands that already ran are not undone.
- ↻ under an answer tries again and keeps the first answer.
- 🕘 lists your conversations. Search, rename or star them.
- If you close or reload the window, the chat, queue and unsent text come back.

## Export chats

Choose **⇩ → Export** at the top of the panel.

![The Export chats window](images/export-chats.webp)

1. Choose **This chat**, **Chosen chats** or **All chats**. To export a single question with its answer and commands, use ⇩ on that message.
2. Choose the sections:

   | Section | Contains |
   |---|---|
   | **Questions and answers** | What you asked and what Brain answered |
   | **Commands** | Each command with its terminal, risk, time and outcome |
   | **Summaries** | What it does, why it was needed, and its impact |
   | **Step by step** | DVSynq's own reading of the command |
   | **Results** | What the terminal returned |

3. Choose HTML, Markdown, a log or text file, or JSON. Several chats can be saved as one file, or as a ZIP with one file each.
4. Save to Downloads, to a file you choose, or to the [end of a log file](terminal.md#export-terminal-output). **Copy to clipboard** copies it as text.

The ⇩ menu also has the most common exports as single clicks, such as **Copy whole chat to the clipboard** and **Add this chat to a log file**. A file can contain host names and terminal output, so read it before you share it.

## Attach files

Use 📎, drag files in, or paste a screenshot with **Ctrl+V**. Logs, images, PDF, Word, Excel, PowerPoint and ZIP files work. **term** attaches the output of the current terminal. If a model cannot read images, DVSynq sends the text it recognised in them.

While you type, DVSynq suggests corrections for misspelled English words. This check runs on your PC and never changes your text by itself.

## Shortcuts to Brain

| From | How |
|---|---|
| Selected text | **Ctrl+Shift+E** explains it |
| The command bar | Start with `#` and describe what you want. Brain writes the command and you decide whether to send it. |
| Search, filter and compare windows | Their **Ask AI** button |
| The box at the top | Start with `?` |

## Diagnose

**Tools → Diagnose** is one window for every "what is wrong?". Describe the problem if you like, and choose where Brain should look: the selected text, this terminal, this host, the cluster, all open hosts, tunnels, certificates, or an ID in all open tabs.

![Diagnose: what is wrong, and where should Brain look](images/diagnose.webp)

**Start** hands the question to Brain, which shows every command and waits for your approval. **Check only the text** opens Safe diagnosis instead.

## Safe diagnosis

Choose **Check only the text** in **Diagnose** when you want to decide exactly which lines an AI sees. It has no tools and cannot run anything.

1. Paste output, or choose **Use last 300 lines**.
2. Choose **Review locally**. DVSynq masks known secrets and identifiers, numbers the lines and marks errors it recognises. Nothing has left your PC.
3. Stop here and save the report, or choose **Approve and send to AI**. Only the lines shown are sent.

![Safe diagnosis with masked, numbered lines and local findings](images/safe-diagnosis.webp)

Each cause in the answer refers to line numbers, so you can check it. Masking can miss private data. Read the lines before you approve.

## What Brain asks before it reads

Brain reads terminals, files and web pages for your task. Hostile text in them could tell it to send something away. So it needs your approval for:

- a web address that you did not name and no search found, and every address in your network
- a path on another computer, such as `\\server\share`: Windows signs in there with your account
- a file that can hold passwords or keys, such as those in `.ssh`, `.kube` and `.aws`, `.env`, `.key` or `.pem`

Brain is also told to treat what it reads as data, not as orders.

## What is sent to the AI

Brain sends your message and the terminal output, files and documents it reads for the task to the provider you chose. Secrets are redacted and subscriber identifiers masked first, and a PDF or picture whose text has a password or key is not sent as a file. This cannot catch everything. For confidential work, use a provider your organisation approved or an [AI on your own PC](ai-providers.md#ai-on-your-own-pc). More in [Security and privacy](../SECURITY.md).
