# Keyboard shortcuts

You do not have to learn these. DVSynq shows the keys where you need them:

- **Tap Alt.** Every button and field you can see gets a yellow key. Type it to press the button. This works in every dialog too. Esc goes back.
- **Point at a button.** The tooltip shows its name and its keys.
- **Open a menu** with Alt and its underlined letter, such as **Alt+F** for File. Then type the underlined letter of an entry. Right-click menus have letters too.

![Keys on every button after tapping Alt](images/key-tips.webp)

Press **Ctrl+/** for a searchable list. It is a tab of the [Help window](getting-started.md#help).

![The shortcuts tab of the Help window](images/keyboard-guide.webp)

## Sessions and tabs

| Keys | Action |
|---|---|
| Ctrl+T | The box at the top |
| Ctrl+N | New session |
| Ctrl+Shift+O | Change settings of the current session |
| Ctrl+Shift+D | Duplicate tab |
| Ctrl+Shift+R | Reconnect. Asks first when the session is connected |
| Ctrl+W, Ctrl+F4 | Close tab |
| Ctrl+Tab, Ctrl+Shift+Tab | Next, previous tab (also Ctrl+PgDn and Ctrl+PgUp, Ctrl+F6 and Ctrl+Shift+F6) |
| Ctrl+1 to Ctrl+8, Ctrl+9 | Tab by number, last tab |
| Alt+1 to Alt+9 | Tab by number |
| Ctrl+Shift+T | Reopen the closed tab |
| Ctrl+Shift+Space | Find an open terminal |
| Ctrl+Shift+U | Check tunnels |
| Ctrl+Shift+I, Ctrl+Shift+X | Import, export configuration |

## Several terminals

| Keys | Action |
|---|---|
| Ctrl+Shift+G | Grid view |
| Ctrl+Shift+B | Multi-tab commands |
| Ctrl+Shift+M | Mirror typing to the selected terminals |

## Find and edit

| Keys | Action |
|---|---|
| Ctrl+F | Find in this tab (also Ctrl+Shift+F) |
| F3, Shift+F3 | Next, previous match |
| Ctrl+Shift+H | Find in all tabs |
| F4, Shift+F4 | Next, previous result |
| Ctrl+H | Replace in a copy |
| Ctrl+G | Go to line |
| Ctrl+F2, F2, Shift+F2 | Set, next, previous bookmark |
| Ctrl+Shift+L | Filter lines |
| Ctrl+Shift+K | Compare tabs |
| Ctrl+Shift+Y | Text tools |
| Ctrl+Shift+J | Screenshot of this terminal |
| Ctrl+Shift+F10, Ctrl+Shift+F11 | Screenshots of all tabs, of the DVSynq window |
| Ctrl+Shift+F9 | Start, stop recording a macro |
| Ctrl+C | Copy the selection, or interrupt when nothing is selected |
| Ctrl+V | Paste |
| Ctrl+Shift+C, Ctrl+Shift+V | Copy, paste |
| Ctrl+A | Select all |
| Ctrl+O, Ctrl+S | Open a text file, save output or file |
| Ctrl+Shift+S | Save output as: choose terminals, type and place |
| Ctrl+P | Print the selection, or the output of this tab |
| Ctrl+Shift+Home, Ctrl+Shift+End | Start, end of the output (Shift+PgUp and Shift+PgDn by page, Ctrl+Shift+↑ and ↓ by line) |

## DevOps tools

| Keys | Action |
|---|---|
| Ctrl+Shift+Q | Commands |
| Ctrl+Shift+9 | Last output as a table or tree |
| Ctrl + click | Commands for a pod, address, service or file in the output |
| Ctrl+Alt+↑, Ctrl+Alt+↓ | Previous, next command in the output |
| Ctrl+Alt+PgUp, Ctrl+Alt+PgDn | Previous, next error |

## Brain

| Keys | Action |
|---|---|
| Ctrl+Shift+A | Open Brain |
| Ctrl+Shift+E | Explain the selection |
| Enter | Main button: Send, Queue or Send now |
| Ctrl+Enter | Second button: Send now or Queue |
| Shift+Enter | New line |
| ↑ in an empty box | Edit your last message |
| Esc in an empty box | Stop |
| Alt+Y, Alt+N | Approve, reject |

## Window

| Keys | Action |
|---|---|
| Ctrl+Shift+P | The box at the top: host, command or action |
| ↑ ↓, Enter, Esc in the box | Choose, open, back to the terminal |
| → at the end of the text, ← | What else you can do with the line, and back |
| `@`, `/`, `>`, `?` at the start | Only hosts, only commands, only features and settings, ask Brain |
| Ctrl+F1 | Toolbar |
| F6, Shift+F6 | Next, previous part of the window |
| F11 | Full screen |
| Shift+F10, menu key | Right-click menu |
| Alt, F10 | Show a key on every button and field |
| Alt+F, E, V, S, T, H | Open a menu |
| Alt+A, Alt+W | Menu of Brain, menu of tabs and views. They have no button on the menu bar |
| Ctrl+Shift+1 to Ctrl+Shift+8 | Show or hide Sessions, Tunnels, Snippets, Kubernetes, Health, Memory, Documents, Transfer |
| Ctrl+plus, Ctrl+minus, Ctrl+0 | Text size |
| Ctrl+Shift+Z | Terminals only |
| Ctrl+Shift+0 | Reset panels |
| Ctrl+comma | Settings |
| F1 | Help |
| Shift+F1 | Explain the selected button or field |

## Lists, files and dialogs

These work as in Windows Explorer and other Windows programs.

| Where | Keys | Action |
|---|---|---|
| Session list | ↑ ↓ Home End, ← → | Move, close or open a folder |
| Session list | Letters | Go to the name |
| Session list | Enter, Alt+Enter | Connect, settings |
| Session list | F2, Del | Rename, delete. Delete asks first |
| Transfer | ↑ ↓, Shift+↑ ↓, Ctrl+A | Select one, several, all |
| Transfer | Enter, Backspace | Open a folder or transfer a file, go up |
| Transfer | Ctrl+C, then Ctrl+V on the other side | Copy files between your PC and the server |
| Transfer | F2, Del, Ctrl+Shift+N, F5 | Rename, delete, new folder, refresh |
| Dialogs | Enter, Esc | Main button, close |
| Dialogs | Tab, Ctrl+Tab | Next field, next page |

## Keys and terminal programs

A full-screen program, such as `vim`, `nano`, `tmux` or `htop`, gets the function keys and **Ctrl with a letter** itself: Ctrl+O saves in nano, Ctrl+W changes the window in vim, Ctrl+A is the prefix of screen. At the shell prompt DVSynq uses them.

Three things stay with DVSynq also there: Ctrl+C copies when text is selected, Ctrl+V pastes, and every shortcut with Ctrl+Shift works. So search with **Ctrl+Shift+F** and close the tab with **Ctrl+Shift+W**.

If a terminal program needs a Ctrl or Alt key that DVSynq uses, turn on **Edit → Pass Ctrl and Alt keys to shell**.
