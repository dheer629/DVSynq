# Knowledge and documents

## Search your runbooks

**View → Memory** searches your own documents on your PC. Add files with **↥**, or copy them to `%APPDATA%\DVSynq\kb`. New and changed files are picked up automatically.

![Search results from a procedure and a cheat sheet, with their source and line](images/memory-search.webp)

PDF, Word, Excel, PowerPoint, Markdown, images and any text file work. Text in images and scanned PDFs is recognised on your PC. Check recognised commands character by character before you use them, because 0 and O or 1 and l can be confused.

Each result names the document and line. Click it to open the source there. Brain uses the same search and cites the same way: click a source in its answer to check it. The passages it uses are sent to your AI provider.

![A source opened at the line that was found](images/memory-source.webp)

- **Word forms and names:** *drain nodes* finds *drain the node*, *crash loop back off* finds `CrashLoopBackOff`, and *Mullerweg* finds *Müllerweg*. Hindi, Chinese, Japanese and Korean text is found too. The search does not translate, and it looks for words, not for meaning.
- **Tables:** a row of an Excel or CSV file is shown with the names of its columns.
- **Files that cannot be read** are listed with the reason, for example a PDF or Office file with a password, or an old `.doc`. A file that is open in another program is read a little later.
- **Same title:** a second article with the title of an earlier one gets a number. Uploading a file with the name of an earlier one replaces it.

### Passwords in documents

You see your documents as they are. For Brain, DVSynq hides passwords, private keys and password columns of tables in the text. A PDF or picture whose text has such a secret is not sent as a file. Brain gets the text with the secret hidden. This cannot catch everything, so keep passwords out of runbooks. The switch is **Settings → AI agent → redact secrets before sending to AI**. It is on by default.

## Command history

The **Command history** tab lists commands that DVSynq sent or ran for you: from the command bar, Brain, Kubernetes, snippets, Transfer and the command line. It shows the host and exit code. Click a command to put it in the command bar. What you type directly into a terminal is not recorded.

The [box at the top](getting-started.md#the-box-at-the-top) finds these commands too. Type `/` and a word, such as `/nginx`, and Enter puts the command at your prompt. Commands with several lines and file transfers are only in this tab.

![Command history with commands from Brain, Kubernetes and Transfer](images/command-history.webp)

Commands you type directly in a terminal are not recorded here. Use [session logs](terminal.md#session-logs) for those.

## Write a procedure (MOP)

A method of procedure lists the steps, checks and rollback of a change. Choose **Tools → New MOP**, or ask Brain to *write a MOP of what we did*.

![The New MOP window](images/mop.webp)

Enter one step per line as `title :: command`. Separate several commands with `;;`. You can save it as text for Notepad++, PDF, HTML, Markdown, or as a `.sh` or `.ps1` script. Read a script before you run it.

## Check a procedure before the change

**Tools → Check a MOP** reads a procedure and tells you what is missing, risky or wrong. It needs no AI, and it never runs a command.

![A procedure that is not ready: characters from Word, a value to fill in and no rollback](images/mop-check.webp)

1. Choose a procedure from Memory or Documents, attach or drop files, or paste the text. Word, Excel, PowerPoint, PDF, Markdown, text, HTML, scripts and scanned pages work.
2. Read the points to fix first. Click a line number to see the line in the document.
3. Correct the document and press **Check again**. Attach a corrected file again.

**All procedures in Memory** checks every one of them and shows the results in a list.

![All procedures in Memory with their results](images/mop-check-all.webp)

| DVSynq looks for | Examples |
|---|---|
| Missing parts | Rollback, verification, pre-checks, impact, environment, expected results, empty sections, gaps in the step numbers |
| Commands that cannot work | `–n` and `“ ”` from Word, open quotes, options without a value, `kubectl gte`, `<namespace>`, variables that are never set |
| Commands that can do harm | `rm -rf $DIR/`, `DELETE` without `WHERE`, `--force`, `curl … \| bash`, a changed file without a copy, a missing namespace or cluster |
| Names | Two spellings of one namespace, or a name that is almost the same as one in your other documents or sessions |
| Passwords and keys | They are covered in the result and in the report |

**Compare with** takes a template or an approved procedure and lists the sections and commands that are missing or different. Blanks such as `<version>` in a template stand for any value.

**✦ Review with Brain** adds what rules cannot see, such as a wrong order or a rollback that does not undo every change. The document is then sent to your AI provider.

**Save report** writes the result as Markdown to Downloads. In a script or pipeline, use [`dvsynq check-mop`](command-line.md).

> A document without remarks is not proof that the change is right. DVSynq does not look up whether names, versions and files exist, and it does not find commands that a document describes only in words.

## Make a cheat sheet

Choose **Tools → New cheat sheet**. Enter one command per line as `command :: what it does`, and start a section with `##`.

![The New cheat sheet window](images/cheat-sheet.webp)

![The finished cheat sheet, ready to print](images/cheat-sheet-page.webp)

## Documents are searchable

New procedures and cheat sheets are also filed in Memory, in the folders `kb\MOP` and `kb\Cheatsheets`.

- Creating one again with the same title and environment replaces the old version.
- If you edited the filed copy yourself, it is kept and the new one gets a number.
- To leave one out, clear **Memory** in its window. To leave all out, use **Settings → General**.
