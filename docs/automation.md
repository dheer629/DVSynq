# Automation

The **Snippets** panel on the left holds snippets, macros and scripts.

## Snippets

A snippet is a saved command. Click it to run it in the current tab, or **Shift+click** to run it in the checked tabs. The pin puts it on the button bar.

The [box at the top](getting-started.md#the-box-at-the-top) finds your snippets by name or text. **Tools → Commands → My commands** lists your snippets and macros too, with a search. There a command is only typed at the prompt. A command with several lines is shown first and runs after **Run**.

The [command library](devops-tools.md#command-library) can save a finished command as a snippet, in the folder **Deck**.

Placeholders ask for values before the command is sent:

```
kubectl --context {{context:london-k8s|oslo-k8s}} -n {{namespace}} logs {{pod}} --tail=200
```

`{{pod}}` asks for text. `{{context:london-k8s|oslo-k8s}}` offers a choice.

![A snippet asks for context, namespace and pod, and previews the command](images/snippets.webp)

A snippet stays with the terminals it was started for. If you switch tabs or a connection drops, the remaining lines are not sent.

## Macros

Right-click a tab and choose **Record macro**, work as usual, then stop and name it. Replay it from **Snippets** in any similar terminal.

## Mirror your typing

Everything you type goes to several terminals at once. Other programs call this MultiExec.

1. Press **Ctrl+Shift+B** for Multi-tab and select the terminals.
2. Choose **Mirror my typing**, or press **Ctrl+Shift+M**, and confirm the list.
3. To stop, click the warning, or press **Ctrl+Shift+M** again.

It also stops when you change the selection, switch to another tab or lose a connection.

> Turn it off before you type a password.

## Python scripts

**Tools → Commands → Scripts** runs Python with a `dt` object that controls your sessions:

```python
tab = dt.open("lon-web-01")
dt.wait_for(tab, r"\$ $", 20)
result = dt.run(tab, "uptime")
dt.log(result)
```

| Function | Purpose |
|---|---|
| `dt.open(session)` | Opens a saved session |
| `dt.sendline(tab, text)`, `dt.send(tab, text)` | Types into the terminal |
| `dt.wait_for(tab, regex, timeout)` | Waits for output |
| `dt.run(tab, command)` | Runs a command and returns its result |
| `dt.screen(tab, lines)` | Reads the screen |
| `dt.broadcast(text)` | Types into several terminals |
| `dt.tabs()`, `dt.sleep(s)`, `dt.log(...)` | Open tabs, pause, write to the script output |

![A script asks three servers for their uptime](images/scripts.webp)

Scripts are stored in `%APPDATA%\DVSynq\scripts`. They run with your rights, so review a script from someone else as you would any program. Do not put passwords in them.
