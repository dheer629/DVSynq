# Brain, the AI assistant

Brain answers questions about what is on your screen, runs checks, compares hosts, repairs tunnels and writes documents. Set up an [AI provider](ai-providers.md) first, then press **Ctrl+Shift+A**.

![Brain found why a pod keeps restarting and lists its evidence](images/brain-answer.webp)

Try one of these:

- *Why does checkout keep restarting?*
- *Compare app.conf on lon-web-01 and osl-web-01.*
- *My tunnel to port 6443 fails. Find out why.*
- *Write a procedure of what we did.*

Brain can be wrong. Check its evidence against the terminal, especially before a change.

## Approve or reject a command

Brain never runs a shell command without your approval. The command appears on a card first, and after approval it runs in your terminal, where you can see it.

![An approval card](images/brain-card.webp)

| Part of the card | Written by |
|---|---|
| **What it does** | The AI |
| **Why it is needed** | The AI |
| **Step by step** | DVSynq, from the command itself and without AI |

Compare the three. If they do not match, reject the command. DVSynq says so when it does not know a program.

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
| **Auto** | Can do harmless steps in DVSynq itself without asking. Shell commands and dangerous actions still ask. |

## Which terminal Brain uses

A task stays on the tab where you sent the message, even if you look at another tab meanwhile. The line above the message box names it.

If Brain wants another tab, the card says **Not your current tab**. Run it there, use your current tab instead, or reject it.

![A card for another tab, marked as production](images/brain-other-tab.webp)

- Name a tab in your message, such as *compare with osl-web-01*, and Brain may read it without asking. Commands there still need approval.
- If you close the tab of a task, the task stops. It never moves to another tab.
- The **PRODUCTION** label appears when the tab's name, folder or host contains `prod`, `production`, `prd` or `live`. It depends on the name, so always read the target too.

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

3. Choose HTML, Markdown, text or JSON, and **Save to Downloads** or **Copy**. Several chats can be saved as one file, or as a ZIP with one file each.

The ⇩ menu also has the most common exports as single clicks. A file can contain host names and terminal output, so read it before you share it.

## Attach files

Use 📎, drag files in, or paste a screenshot with **Ctrl+V**. Logs, images, PDF, Word, Excel, PowerPoint and ZIP files work. **term** attaches the output of the current terminal. If a model cannot read images, DVSynq sends the text it recognised in them.

While you type, DVSynq suggests corrections for misspelled English words. This check runs on your PC and never changes your text by itself.

## Shortcuts to Brain

| From | How |
|---|---|
| Selected text | **Ctrl+Shift+E** explains it |
| The command bar | Start with `#` and describe what you want. Brain writes the command and you decide whether to send it. |
| Search, filter and compare windows | Their **Ask AI** button |
| **AI → Insight** | Ready-made investigations, such as restarts, hosts, tunnels and certificates |

## Safe diagnosis

Use **AI → Safe diagnosis** when you want to decide exactly which lines an AI sees. It has no tools and cannot run anything.

1. Paste output, or choose **Use last 300 lines**.
2. Choose **Review locally**. DVSynq masks known secrets and identifiers, numbers the lines and marks errors it recognises. Nothing has left your PC.
3. Stop here and save the report, or choose **Approve and send to AI**. Only the lines shown are sent.

![Safe diagnosis with masked, numbered lines and local findings](images/safe-diagnosis.webp)

Each cause in the answer refers to line numbers, so you can check it. Masking can miss private data. Read the lines before you approve.

## What is sent to the AI

Brain sends your message and the terminal output, files and documents it reads for the task to the provider you chose. Secrets are redacted and subscriber identifiers masked first, but this cannot catch everything. For confidential work, use a provider your organisation approved or an [AI on your own PC](ai-providers.md#ai-on-your-own-pc). More in [Security and privacy](../SECURITY.md).
