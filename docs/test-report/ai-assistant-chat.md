# AI assistant: chat

[Test report](README.md) · 23 test cases

## TC-228 Type and send while an approval is waiting

**✅ Passed** · 0.9 s

**Steps**

1. Let Brain ask for approval
2. Type another message and send it

**Checked results**

- ✅ approval open: message box and send button stay usable
- ✅ main button is Send now, second one is Queue, status explains it
- ✅ the card closes as 'Not run, you sent a new message'
- ✅ the same task goes on with the new instruction and asks for BRAVO
- ✅ BRAVO ran it, ALPHA never did
- ✅ both messages and the answer are in the chat
- ✅ nothing covers the message box or its buttons

![TC-228: Type and send while an approval is waiting](images/tc-228.webp)

## TC-229 Queue messages, edit and remove them

**✅ Passed** · 1.4 s

**Steps**

1. Queue three messages
2. Edit one
3. Move one
4. Remove one

**Checked results**

- ✅ while working: main button is Queue, second is Send now
- ✅ three queued messages are listed
- ✅ remove and edit in the queue
- ✅ they run one after another, in order
- ✅ queue box disappears when empty

![TC-229: Queue messages, edit and remove them](images/tc-229.webp)

## TC-230 Send now interrupts and redirects

**✅ Passed** · 1.6 s

**Steps**

1. Send a message with Send now during a task

**Checked results**

- ✅ Ctrl+Enter: the model is interrupted and answers the new message (0.1s)
- ✅ Send now on a queued message does the same

![TC-230: Send now interrupts and redirects](images/tc-230.webp)

## TC-231 Stop pauses the queue, Resume continues

**✅ Passed** · 1.8 s

**Steps**

1. Press Stop
2. Look at the queue
3. Choose Resume

**Checked results**

- ✅ Esc stops the task; the queue pauses instead of firing
- ✅ Resume sends it

![TC-231: Stop pauses the queue, Resume continues](images/tc-231.webp)

## TC-232 Edit any message, keep every version

**✅ Passed** · 1.8 s

**Steps**

1. Edit an earlier message
2. Switch between the versions

**Checked results**

- ✅ an earlier message can be edited; the chat continues from there
- ✅ version switch 2/2 appears
- ✅ ‹ brings the old branch back completely
- ✅ › returns to the new one
- ✅ ↑ in an empty box edits the last message, Esc cancels

![TC-232: Edit any message, keep every version](images/tc-232.webp)

## TC-233 Reload the window in the middle of a task

**✅ Passed** · 1.6 s

**Steps**

1. Reload during a task

**Checked results**

- ✅ after a reload: chat, waiting approval, queue and draft are all back
- ✅ the restored card works, then the queue continues

![TC-233: Reload the window in the middle of a task](images/tc-233.webp)

## TC-234 Two windows stay in step

**✅ Passed** · 2.4 s

**Steps**

1. Open the same chat in two windows

**Checked results**

- ✅ approved in one window: the card closes in the other

![TC-234: Two windows stay in step](images/tc-234.webp)

## TC-235 Conversations: rename, star, search, open; model picker

**✅ Passed** · 2.0 s

**Steps**

1. Rename, star, search and open conversations
2. Choose a model

**Checked results**

- ✅ rename and star
- ✅ search
- ✅ open brings the conversation back
- ✅ model picker changes the model

![TC-235: Conversations: rename, star, search, open; model picker](images/tc-235.webp)

## TC-236 Lost connection and small window

**✅ Passed** · 2.1 s

**Steps**

1. Cut the connection
2. Make the window small

**Checked results**

- ✅ engine not reachable: the text stays in the box
- ✅ small window: Stop, Send now and Queue are all visible

![TC-236: Lost connection and small window](images/tc-236.webp)

## TC-237 Two real SSH tabs (ALPHA / BRAVO) with pod output

**✅ Passed** · 3.9 s

**Steps**

1. Open two sessions
2. Print pod output

**Checked results**

- ✅ ALPHA-k8s1: real SSH tab connected with sample output
- ✅ BRAVO-k8s1: real SSH tab connected with sample output

![TC-237: Two real SSH tabs (ALPHA / BRAVO) with pod output](images/tc-237.webp)

## TC-238 Quick chips + new conversation

**✅ Passed** · 1.1 s

**Steps**

1. Click the quick buttons
2. Start a new conversation

**Checked results**

- ✅ K8s health chip runs a sweep and renders a table
- ✅ New conversation clears the chat

![TC-238: Quick chips + new conversation](images/tc-238.webp)

## TC-239 Conversation history, export, Stop

**✅ Passed** · 3.6 s

**Steps**

1. Open the history
2. Export
3. Press Stop

**Checked results**

- ✅ conversation history lists past chats
- ✅ chat saved straight to the Downloads folder
- ✅ Stop interrupts streaming

![TC-239: Conversation history, export, Stop](images/tc-239.webp)

## TC-240 AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode)

**✅ Passed** · 1.1 s

**Steps**

1. Choose Diagnose on a tab with errors

**Checked results**

- ✅ agent run finished
- ✅ tools ran on the real tab (read_terminal + search_tabs)
- ✅ streaming (SSE) requests used
- ✅ tool calls round-tripped to the model
- ✅ search_tabs opened the Search results panel
- ✅ answer rendered as table + code block with Run/Copy

![TC-240: AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode)](images/tc-240.webp)

## TC-241 AI helper ✦? Explain selection (OpenAI, JSON mode)

**✅ Passed** · 1.1 s

**Steps**

1. Select text
2. Choose Explain

**Checked results**

- ✅ run finished
- ✅ selection sent and explained
- ✅ non-streaming JSON request (OpenAI)

![TC-241: AI helper ✦? Explain selection (OpenAI, JSON mode)](images/tc-241.webp)

## TC-242 AI helper ✦🔎 Analyse search results (Anthropic)

**✅ Passed** · 1.5 s

**Steps**

1. Search in all tabs
2. Choose Analyse

**Checked results**

- ✅ run finished
- ✅ Anthropic Messages protocol used
- ✅ search hits sent and analysed

![TC-242: AI helper ✦🔎 Analyse search results (Anthropic)](images/tc-242.webp)

## TC-243 AI helpers in Filter lines + Compare tabs (Azure OpenAI)

**✅ Passed** · 2.6 s

**Steps**

1. Use the AI buttons in Filter lines and Compare tabs

**Checked results**

- ✅ Filter -> Ask AI finished
- ✅ filtered lines analysed
- ✅ Azure api-key header
- ✅ Compare -> Ask AI finished
- ✅ diff explained

![TC-243: AI helpers in Filter lines + Compare tabs (Azure OpenAI)](images/tc-243.webp)

## TC-244 AI helper # natural language -> command (Ollama, no key)

**✅ Passed** · 1.5 s

**Steps**

1. Type # and a wish in the command bar

**Checked results**

- ✅ run finished
- ✅ command bar filled with the generated literal command (not executed)
- ✅ local provider (Ollama) needs no API key

![TC-244: AI helper # natural language -> command (Ollama, no key)](images/tc-244.webp)

## TC-245 Attachments (image + log) and text-only model fallback

**✅ Passed** · 3.9 s

**Steps**

1. Attach a picture and a log
2. Use a model without vision

**Checked results**

- ✅ image + log sent as multimodal parts
- ✅ request carried image_url part
- ✅ text-only model: auto-retried without the image, still answered

![TC-245: Attachments (image + log) and text-only model fallback](images/tc-245.webp)

## TC-246 AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture

**✅ Passed** · 3.5 s

**Steps**

1. Attach an image, a log, a PDF, an Excel file, a ZIP and terminal text

**Checked results**

- ✅ 6 attachments pending (5 files + terminal capture)
- ✅ uploaded + classified
- ✅ XLSX text extracted locally
- ✅ PDF text extracted locally

![TC-246: AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture](images/tc-246.webp)

## TC-247 Brain spelling: offline suggestions, DevOps words ignored

**✅ Passed** · 3.3 s

**Steps**

1. Type misspelt words and DevOps words

**Checked results**

- ✅ spelling suggestions appear under the AI box
- ✅ suggestions are correct (plese → please, chek → check)
- ✅ commands and DevOps words are not flagged
- ✅ clicking a suggestion fixes that word only
- ✅ dictionary catches words outside the common-typo list (deploymnet → deployment)

![TC-247: Brain spelling: offline suggestions, DevOps words ignored](images/tc-247.webp)

## TC-248 Export all chats, chosen sections, ZIP

**✅ Passed** · 2.9 s

**Steps**

1. Choose Export chats
2. Take all chats, only commands and summaries
3. Save as ZIP

**Checked results**

- ✅ the window offers this chat, chosen chats and all chats
- ✅ all chats, only commands and summaries
- ✅ the chosen sections are remembered
- ✅ one file per chat in a ZIP

![TC-248: Export all chats, chosen sections, ZIP](images/tc-248.webp)

## TC-249 Export chosen chats and a single question

**✅ Passed** · 0.5 s

**Steps**

1. Export two chosen chats
2. Export one question

**Checked results**

- ✅ from Conversations: only the chosen chat
- ✅ ⇩ on a message offers only this question

![TC-249: Export chosen chats and a single question](images/tc-249.webp)

## TC-250 Chat: drop, paste and remove files, copy, regenerate, MOP, save

**✅ Passed** · 3.1 s

**Steps**

1. Drop and paste files
2. Remove one
3. Send
4. Copy the answer and its table
5. Regenerate
6. Choose MOP
7. Save the chat

**Checked results**

- ✅ a file dropped on the chat is attached
- ✅ a pasted file is attached
- ✅ ✕ removes one attachment
- ✅ the question goes out with the file
- ✅ Copy puts the answer on the clipboard
- ✅ Copy table: ready to paste in Excel
- ✅ Save the table as CSV, with quotes where needed
- ✅ Regenerate asks again and shows the new answer
- ✅ the MOP button asks for a procedure of this chat
- ✅ Save whole chat to Downloads (text)
- ✅ Save whole chat to Downloads (JSON)

![TC-250: Chat: drop, paste and remove files, copy, regenerate, MOP, save](images/tc-250.webp)
