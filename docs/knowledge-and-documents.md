# Knowledge and documents

## Search your runbooks

**View → Memory** searches your own documents on your PC. Add files with **↥**, or copy them to `%APPDATA%\DVSynq\kb`. New and changed files are picked up automatically.

![Search results from a procedure and a cheat sheet, with their source and line](images/memory-search.webp)

PDF, Word, Excel, PowerPoint, Markdown, images and any text file work. Text in images and scanned PDFs is recognised on your PC. Check recognised commands character by character before you use them, because 0 and O or 1 and l can be confused.

Each result names the document and line. Click it to open the source there. Brain uses the same search and cites the same way. The passages it uses are sent to your AI provider.

## Command history

The **Command history** tab lists commands that DVSynq sent or ran for you: from the command bar, Brain, Kube, Flow, Transfer and the command line. It shows the host and exit code. Click a command to put it in the command bar.

![Command history with commands from Brain, Kube and Transfer](images/command-history.webp)

Commands you type directly in a terminal are not recorded here. Use [session logs](terminal.md#session-logs) for those.

## Write a procedure (MOP)

A method of procedure lists the steps, checks and rollback of a change. Choose **Tools → New MOP**, or ask Brain to *write a MOP of what we did*.

![The New MOP window](images/mop.webp)

Enter one step per line as `title :: command`. Separate several commands with `;;`. You can save it as text for Notepad++, PDF, HTML, Markdown, or as a `.sh` or `.ps1` script. Read a script before you run it.

## Make a cheat sheet

Choose **Tools → New cheat sheet**. Enter one command per line as `command :: what it does`, and start a section with `##`.

![The New cheat sheet window](images/cheat-sheet.webp)

![The finished cheat sheet, ready to print](images/cheat-sheet-page.webp)

## Documents are searchable

New procedures and cheat sheets are also filed in Memory, in the folders `kb\MOP` and `kb\Cheatsheets`.

- Creating one again with the same title and environment replaces the old version.
- If you edited the filed copy yourself, it is kept and the new one gets a number.
- To leave one out, clear **Memory** in its window. To leave all out, use **Settings → General**.
