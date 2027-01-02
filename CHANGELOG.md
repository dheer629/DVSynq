# Changelog

Notable changes to DVSynq AI. Dates are release dates. Downloads are on the [releases page](https://github.com/dheer629/DVSynq/releases).

## 1.18.0 (2027-01-02)

**One switch for what you see: Normal or DevOps.**

- **Normal** is a plain terminal, as in PuTTY: thin tabs with the names of the sessions, and nothing above the terminal.
- **DevOps** shows the Kubernetes context, running and failed commands, errors, tunnels, times and speed.
- Click the switch at the top or press **Ctrl+Shift+F12**. It replaces DETAILS / CLEAN. Your choice is kept.

A calmer window:

- One switch at the top instead of three. **AI on** and **Safe on** are in the status bar at the bottom right. When one is off, it stands out.
- No neon gradient, glowing corners or grid. The futuristic look is still there for those who want it: type `futuristic` in the box at the top.
- The current tab has a soft colour and a clear line. New output is a small dot. Tabs say **NO AI** when AI is off, and nothing when it is on.
- The info line uses the font of the window, and normal words instead of capitals.

Only the view changes. Commands, questions before red commands, tunnels and settings work as before.

## 1.17.0 (2027-01-02)

**Times on terminal lines and better logs.**

Beside the lines of a terminal:

- Each line can show when it was finished, also lines that are there already. Type `times` in the box at the top.
- For a command it is the moment you pressed Enter, not when its prompt appeared.
- Click a time to choose: milliseconds, the date, UTC, or the **seconds since the line before**, to see where a script was waiting. Pauses of 5 seconds or more are marked.
- The times are in the margin: copied text stays clean. **Copy with times**, the export and screenshots can include them.

In log files:

- The same times as in the terminal. Before, a command had the time of its prompt, which could be hours earlier.
- Choose milliseconds and time zone, or UTC. The first line of a log says which zone it uses.
- The log reads like the screen: typing mistakes are corrected, a progress bar is one line, `vi` and `top` no longer leave garbage.
- It notes when the connection ended and came back.

Corrected: after a reload of the window, a terminal answered old questions of programs such as `vi` a second time. The answers then stood as junk at your prompt.

## 1.16.1 (2027-01-02)

**Correction:** on a busy PC, the box at the top could open again by itself.

- If you typed and pressed Enter or Esc very quickly, your choice was carried out, and then the empty box came back and covered the terminal. It stays closed now.
- The guides, the README and the PDF describe everything that the box can do.
- GitHub now runs the tests of the default window too before a release. That is how this was found.

Everything else is as in [1.16.0](https://github.com/dheer629/DVSynq/releases/tag/v1.16.0).

## 1.16.0 (2027-01-02)

**The box at the top can do much more.** Ctrl + Shift + P, as before.

- **Typing mistakes:** `kuberntes` finds Kubernetes. `lw1` finds lon-web-01. With hosts it is careful: another number is never taken for a mistake, and Enter does not open a host that it only guessed.
- **Every single setting:** type `scrollback` or `font size`. Enter opens Settings at this place.
- **Commands you sent before**, and **whole folders**: see first what you can do, then connect to all.
- **More than one thing to do:** the right arrow on a line changes a session, opens its files, copies a command and more.
- **It learns:** what you use often comes first, and the empty box shows what you used last. Only names, only on your PC. `forget` empties the list.
- **Only hosts, commands or features:** start with `@`, `/` or `>`, or click.
- **The last line** shows the whole command, where it goes and what Enter does.
- Saved commands show `<namespace>` instead of `{{namespace:a|b}}`, with the colour of their worst choice.

As before, nothing chosen here runs on a server by itself.

## 1.15.1 (2027-01-01)

**Correction:** the menu entry that 1.15.0 announced.

- **Help → Is there a newer version?** was only in the box at the top and in *About DVSynq*. It is in the Help menu now, in place of *Releases and updates on GitHub*, which stays in *About* and in the box. The menus stay as short as before. A new test compares every menu path in the documentation with the menus.
- The message about a damaged file says what is wrong in plain words, with the line if you edited it by hand.
- All 120 pictures of the documentation were taken again, and the README, the user guide and the Help window were brought up to date.

Everything else is as in [1.15.0](https://github.com/dheer629/DVSynq/releases/tag/v1.15.0).

## 1.15.0 (2027-01-01)

**Built, checked, installed and repaired like a production tool.**

Your data:

- **A damaged file no longer means an empty list.** After a power cut or a broken disk, DVSynq uses its own copy of sessions, settings, identities, tunnels, snippets and passwords, and tells you so. It keeps the last saved state and one copy for each of the last seven days with a change. Passwords have no older copies: one that you delete is gone.
- **Passwords are safe from a virus scanner.** When another program held the password file at the start, DVSynq began without passwords, and the next one you saved wrote over all others. Now it waits, and otherwise stops with a clear message.
- A damaged command history no longer stops the start.
- Files are written through to the disk before they replace the old ones.

The program:

- **About DVSynq → Check the files** finds files that a virus scanner took away or that an update did not finish. The self test does the same.
- **Help → Is there a newer version?** asks GitHub once, when you click. DVSynq never looks by itself.
- After a crash, the next start tells you where the details are. Nothing is sent.
- The licences of all parts are in the program.

The setup:

- It asks before it closes an open DVSynq, because connections, tunnels and transfers end.
- Removing DVSynq also removes its folder from PATH. Your data stays.
- It refuses 32-bit Windows and versions before Windows 10.

The release:

- **Only tested files are published.** The program is built once. The same files are installed, updated, used and removed on Windows before the release. One red test, and nothing is published. 1.14.0 and 1.14.1 came out before their long test had ended.
- Files of a published version are never replaced.
- Every Python package is checked by its SHA-256. A list of all parts (`DVSynq-1.15.0.cdx.json`, CycloneDX) is beside the release.
- The BuildKit no longer contains the guides of all versions. It was 1.6 GB.

## 1.14.2 (2027-01-01)

**Correction:** a paste right after a copy could bring what was in the clipboard *before*.

- On a busy PC, Ctrl + V could overtake the Ctrl + C just before it. A paste now waits until the copy has arrived.
- The whole validation kit was run again with every processor busy, and passed.

Everything else is as in [1.14.1](https://github.com/dheer629/DVSynq/releases/tag/v1.14.1).

## 1.14.1 (2027-01-01)

**Correction:** the question before a red command on production looked only at what the screen showed.

- When you pressed Enter before the server had echoed the whole line, DVSynq judged only its beginning. `kubectl delete … --dry-run` was asked about although it changes nothing. It now judges everything you typed. No red command went out without the question.
- The validation kit can keep the PC busy while it tests (`--busy`). That is how this was found.

Everything else is as in [1.14.0](https://github.com/dheer629/DVSynq/releases/tag/v1.14.0): the validation kit, safe transfers, and logs on a full disk.

## 1.14.0 (2027-01-01)

**One kit that validates everything, and what it found.**

New:

- **Validation kit.** One command runs the code checks, the unit tests and all 35 suites with 485 test cases, and writes one page: what passed, and which addresses, functions and lines the tests reached. [How to use it](https://github.com/dheer629/DVSynq/blob/main/docs/testing.md#the-validation-kit).
- **Validation kit for your PC:** `DVSynq-Validation-Kit-1.14.0.zip`, below. Unpack it, double-click *Validate.cmd*, and read `DVSynq-check.html` two minutes later. It opens no session, sends nothing and leaves your data alone. A checklist has what only a person can check.
- Two new suites: long ways through the program with everything that can go wrong (a move to a new PC, kill -9 while it writes, a full disk, a bad line, 5,000 sessions, 30 busy terminals), and 1,500 wrong requests to every address of the program.

Corrected:

- **A transfer that was cut destroyed the file it was going to replace.** Uploads, downloads, files dropped on the panel, the editor and `dvsynq sftp put` now write beside the old file and replace it only when everything has arrived, with the same rights. Where that is not possible (a link, a file of another user), it works as before.
- **A session log that could not be written failed in silence,** for example on a full disk. The terminal now says so. A tab on a full disk can be closed.
- Two tabs with the same name, started in the same second, wrote into one log file. Names in Hindi, Japanese and other scripts are kept in the names of the logs.
- The backup of the configuration, called by a script with a path, could write over any file. It now takes only a folder, a new `.json` file or an older backup.
- The sign-in of OpenRouter could stop the program while a browser without a window was open.
- Mistakes of the program are written to `errors.log`, and the window says so in words instead of showing names of Python errors.

## 1.13.0 (2027-01-01)

**Every option of the session window and every shortcut was tried on real connections. This is what was wrong:**

Keys:

- **Programs such as vim, nano, tmux and htop now get their own keys.** Ctrl+W, Ctrl+O, Ctrl+A, Ctrl+F, Ctrl+G, Ctrl+N, Ctrl+T, Ctrl+H and F3 went to DVSynq: Ctrl+O in nano opened a window instead of saving, and Ctrl+W in vim asked to close the tab. At the shell prompt nothing changes. In such a program, search with Ctrl+Shift+F and close with Ctrl+Shift+W.
- F3 goes to the shell, too, when *Pass Ctrl and Alt keys to shell* is on.
- In the session list, a name with spaces is found by typing it.

Options of a session:

- **Local echo: Auto** showed nothing when a Telnet or raw server does not echo. What you type is now shown, can be corrected with Backspace, and goes out as whole lines, as in PuTTY. Echo stops while a server asks for a password.
- **Keepalives: 0** did not turn them off, and the general setting *Keepalive* had no effect on saved sessions.
- **Test proxy now** said that all is well with a wrong password. It now goes through the proxy to the server of the session.
- **A password that is not to be saved** was forgotten at once and asked for again. It is now used for this connection.
- In an open tab, *Change Settings* did not change the character set and the tab colour, and an empty window title kept the old one.
- Only columns or only rows set had no effect.
- The largest font is 72, as in the general settings. The window allowed 40.

Output as a table (Ctrl+Shift+9) also works after `clear; command`.

## 1.12.2 (2026-12-31)

**Correction of a detail.** Everything important is in [1.12.0](https://github.com/dheer629/DVSynq/releases/tag/v1.12.0) and [1.12.1](https://github.com/dheer629/DVSynq/releases/tag/v1.12.1): settings of PuTTY and SuperPuTTY, sessions only for tunnels, and no more freeze on a dead line.

- A request to the AI that was on its way while you turned AI features off ended without a word. It now says that AI features are off.

## 1.12.1 (2026-12-31)

**Correction: closing a tab on a dead line could still freeze DVSynq.**

- **1.12.0 corrected this only in part.** When the network was gone, a paste was still on its way and the tab had a remote forward (`-R`), closing that tab still froze the program. The same happened when you changed the size of the window. Neither waits for the server now, and the dead connection is cut at once.

Everything else is as in [1.12.0](https://github.com/dheer629/DVSynq/releases/tag/v1.12.0): all settings of PuTTY and SuperPuTTY are taken over, sessions only for tunnels, flow control for serial lines.

## 1.12.0 (2026-12-31)

**Closing a tab could freeze DVSynq. And every setting of PuTTY and SuperPuTTY now comes over.**

A whole SuperPuTTY setup was moved over and every session, tunnel and setting tried with real servers. This is what it led to:

Corrected:

- **Closing a tab with a remote forward (`-R`) after the network was gone froze the whole program,** because it waited for an answer of the server. It no longer waits.
- **A large paste into a program that reads nothing froze all terminals.** Each terminal now sends on its own. **Ctrl+C** also drops the part of a paste that is not sent yet.
- **Closing a tab with tunnels stopped the other terminals for up to half a second for each tunnel.** The ports are now free at once.
- **A session on `localhost` was sent into a SOCKS port** (`-D`) when no other session had that port, and ended with "Error reading SSH protocol banner". It now says why this cannot work and what to change. When a port is not forwarded at all, it names the forward that is missing.
- **The same local port in ExtraArgs and in the PuTTY session** gave two forwards that blocked each other. ExtraArgs win, as in PuTTY.
- **Serial sessions of SuperPuTTY** lost their line and settings.
- A password in ExtraArgs (`-pw`) is no longer copied into the notes of the session.
- A character set that is not in the list of the session window was replaced by UTF-8 when you saved.

New:

- **All settings of a PuTTY saved session are taken over:** compression, Backspace key, bell, character set, local echo, line ends, environment variables, cursor, window title, closing, logging, X display, data bits, parity, stop bits, flow control. [What comes over, and what does not](https://github.com/dheer629/DVSynq/blob/main/docs/sessions.md#settings-of-putty-and-superputty). Sessions imported earlier get them the next time you open them, if PuTTY is on this PC.
- **Sessions only for tunnels:** *don't start a shell or command at all*, for accounts without a shell.
- **Flow control** for serial lines.

## 1.11.1 (2026-12-31)

**Corrections. One of them protects your saved sessions: please update.**

A new test, a random user who clicks, types and drags for as long as we like, made more than 700 000 steps. These are the errors it led to:

- **A session could get the values of another one.** With a session window open, Ctrl+Shift+N or Ctrl+Shift+O opened a second one over it. Saving the upper one wrote the values of the lower one into it. Two windows with the same fields can no longer be open together.
- **Shortcuts reached the terminals behind an open window.** Ctrl+Shift+W, for example, closed the terminal there. An open window now has the keyboard for itself.
- **A very large number in Columns or Rows closed the whole program,** again each time the session was opened. Sizes, scrollback and keepalive now have limits. A session that is already saved this way opens again.
- **A port that does not exist** is explained in plain words.
- **Search with Regex:** an unfinished expression such as `(` gets a hint. Before, it failed again with each new line of output.
- **Search works in very long lines,** such as JSON of a megabyte without a line break. With a full scrollback it could go round for ever and use up the memory.
- **A connection that fails inside DVSynq** says so. The tab could stay on "connecting".
- **Command builder:** "All tasks" works in the command window too.
- **Work in the background** can no longer be dropped halfway by Python, and its errors are written to the log.
- Buttons whose window was closed in the meantime no longer show a strange message.

## 1.11.0 (2026-12-31)

**Small movements that show what happens, and press and hold for what cannot be undone.**

- **Press and hold to delete.** Sessions, folders, files, documents, tunnels, snippets, your own APIs and the command history are deleted only after you hold the button, or Enter, for a moment. A click, or Enter pressed once too often, does nothing. Snippets were deleted without any question before.
- **Press and hold to approve a NOT SAFE command** of the AI. Reject is still one click.
- **The mark of the current tab glides** to the next one: terminals, panels and the pages of a window.
- **Menus and windows open from the place you clicked.**
- **The box at the top grows** when you use it, and so do the search boxes in windows.
- **Grey lines** stand where files, Kubernetes answers and documents will appear, until the data takes over.
- **A button shows its progress** while it works. For uploads and downloads it shows how far they are.
- **Switches** are squeezed as they move, **main buttons** lean a little towards the mouse, **dragged panels and sessions** tilt with their speed.
- **The pin fills up** when you pin a session or a snippet. A pin stands beside each session under the mouse: one click is enough.
- **Help:** a command that you chose quickly in the search stays open. The texts of Help, when they came a moment later, threw it away.
- **One switch for all of it:** Settings → General → Motion: as Windows, on or off. The text of the terminal never moves.

## 1.10.2 (2026-12-31)

**An important correction of the production question. Please update.**

- **A red `kubectl`, `helm` or `flux` command for a production context always asks now.** Two cases since 1.7.0 went through without the question, on a tab that is not marked as production:
  - On a slow connection, Enter was pressed before the server had shown the whole line. DVSynq then read `shop-pr` instead of `shop-prod`.
  - Several commands were sent at once, the first for another context. A later one for the current production context was not noticed.
- Tabs marked **PROD** always asked and were not affected.
- **Dynamic (SOCKS) tunnels:** when a connection is refused, the program gets the reason. On Windows it sometimes got "connection reset".

## 1.10.1 (2026-12-31)

**Checked against every older version, and a faster session tree.**

- **The session tree is quick again with thousands of sessions.** The icons of 1.10.0 made it slower. With 3000 sessions in closed folders it is now drawn in about 2 milliseconds. 1.8.2 needed about 10, 1.10.0 about 35.
- **Renaming a folder keeps it open,** and the open folders in it too.
- **Compared with every version since 1.1.39:** no menu entry, setting, shortcut or AI tool got lost. Settings, sessions, tunnels and saved passwords of all of them open in this version, and an older version still opens the settings of this one.
- **Every build now tests a real update on Windows:** the published version is installed, holds a session with a password and is open, then the new installer goes over it. For this release it was also done from 1.1.43, 1.1.56, 1.5.2 and 1.8.2.

## 1.10.0 (2026-12-31)

**Icons, pins and a warm light theme.** The first download with the corrections of 1.9.0.

- **Line icons in two tones** for sessions, folders, panels and files. DVSynq finds the fitting one from the protocol and the name: a database, a cluster, a gateway, a web server, mail, monitoring, storage, a build server and more. They have their own colours for light and dark, and are readable in every theme.
- **Choose an icon yourself:** right-click a session or a folder → **Icon…**, 28 to choose from. **Automatic** goes back. A session with a tab colour shows its icon in that colour.
- **Pin sessions:** right-click → **Pin to the top**. Pinned sessions stand above the tree and stay in their folder too.
- **New theme Linen:** View → Theme. Warm light sides, a white work area, soft violet for what is selected, more room between the rows, and open folders as quiet headings. It has its own terminal colours. Your current theme stays until you choose it.
- The tree shows SERIAL, TELNET, LOCAL, RDP and VNC as a label. SSH, the normal case, has none any more.

## 1.9.0 (2026-12-30, published with 1.10.0)

Every function was tested again, this time also in the real window on Windows, and with code coverage to find what no test had ever run. This found serious mistakes in all earlier versions. **Please update.**

**Wrong place**

- **Two remote tunnels (R) in one session:** both server ports led to the destination of the last one. Each port now reaches its own destination. Stopping one, or pressing Diagnose, no longer ends the others.
- **A jump host that asks for its password:** its terminal could appear under the name of the target. Now the jump host asks under its own name, and the target opens.
- **Dropping files from Explorer** overwrote files of the same name on the server without a question. After switching tabs, the rest of the files went to the other server. Both are fixed.

**Sign-in**

- **Second factor:** questions such as "Verification code:" now appear in the terminal. Before, DVSynq answered every question with the password. A key plus a code works too, and so does changing an expired password.
- A wrong password is sent once, not twice.
- Proxies: user names and passwords with umlauts, SOCKS4 programs on a SOCKS port, a local proxy command on Windows, and a rare failure behind HTTP proxies.

**Windows**

- **PowerShell, cmd and Git Bash work.** In the installed program they closed right after they opened, because a file was missing. Shells in folders with spaces work too.
- Multi-tab and Brain see the output and the right exit code of commands in local shells.

**Files**

- **The editor keeps files intact:** encoding, Windows line ends and empty first lines stay. It asks when somebody else changed the file, and before it closes unsaved text. It does not save over programs.
- **The file panel could wait for ever** when two actions ran at the same moment.
- Renaming to a name that is taken asks, instead of only failing.
- The tail button could run a command that was hidden in a file name.

**Start**

- A wrong value in the settings file no longer stops DVSynq from starting. It uses the default and names the setting.
- If the start fails, a message says why.

## 1.8.2 (2026-12-30)

- **Fixed:** in the file transfer panel, the folder field could change while you typed. When the server's first answer came late, its folder was mixed into your path. The field now keeps what you type. **Esc** shows the current folder again.

## 1.8.1 (2026-12-30)

Checked with 32,000 real commands, hostile names, real scripts and manifests. What was wrong is corrected.

- **More dangerous commands are red.** Of 598 commands whose authors say that they delete or stop something, 522 are red now, 414 before. New are, among others, virtual machines (`qm`, `pct`), `kill`, `ipset del`, `rmmod`, `gitlab-ctl stop`, uninstalling packages, and deleting branches. The others are amber. None is green.
- **Fewer false alarms.** Help pages and lists such as `rm --help` or `killall --list` are not red any more.
- **Pasting a script:** the preview shows real commands first and does not count comments as unsafe.
- **Check YAML** called a manifest broken that `kubectl` accepts (`\'` in double quotes). It is now a warning.
- **Logs, search and Brain:** a colour code that arrived in two pieces could leave a few stray characters in the text.
- **Tab titles** no longer flicker when a server changes them many times a second.

## 1.8.0 (2026-12-30)

- **Hover help for everything.** Rest the mouse on a button, field, option or menu entry, and a box says what it does, often with an example. This now covers all settings, all session settings, tunnels, import and export, every tool window and all menus. Before, only the toolbars and panels had it.
- The words beside a field explain it too. **Shift+F1** explains the selected field without the mouse. **Settings → General → hover help** turns the boxes off.
- **Corrected:** the session settings said that a keepalive of 0 is off. It uses the value from Settings.

## 1.7.1 (2026-12-30)

- **A switch at the top: SAFE or NORMAL.** NORMAL turns the safety questions off. Commands run and several lines are pasted at once, as in PuTTY. DVSynq remembers your choice and starts with SAFE.
- In both modes a changed server key still stops the connection, and Brain still needs your approval for every command.
- **Fixed:** Brain could change some protections through its settings tool, such as the production guard and the paths of PuTTY and WinSCP. Now only you can.

## 1.7.0 (2026-12-30)

A security check of the whole program, and fewer ways to make an expensive mistake.

**Please update.** Up to 1.6.0 a web page or SVG picture that you attached to the chat and opened in the browser could control DVSynq, and a server could save a file outside your download folder. Both are fixed.

**Security**

- The window runs only the script files of DVSynq. HTML from a server, a file or the AI cannot become code.
- **Server keys:** a new key is shown, and a production system asks before it is trusted. A changed key shows the old and the new one, and `replace` accepts it. Two tabs that connected at the same moment could lose one of the keys; fixed.
- **Downloads:** the name of a file on a server could lead out of the folder you had chosen on Windows, for example `..\..\Startup\x.bat`. Such names are now changed to plain ones.
- **Files of others:** a program named in an imported session needs your yes. An imported configuration cannot turn protections off, replace the programs that DVSynq starts, or lead a saved password or key to another address. The import lists what was left out.
- **Brain** asks before it opens a web address that you did not name, an address in your network, or a file that can hold keys. A web page cannot lead it into your network.
- Hidden characters are taken out of pasted text.
- The build uses exact versions of all packages. They are checked every week for known weaknesses.

**Fewer mistakes**

- **Production guard:** type `yes`, or the name of the system when a command cannot be undone. Enter alone never runs anything. The question names the Kubernetes context and namespace. A production context counts on every tab.
- A red command for several terminals asks once, for their number.
- Several pasted lines are shown first, with the red commands on top.
- About 30 more kinds of destructive commands are red, for example emptied files, `patronictl remove`, `curl -X DELETE`, `restic forget`, and ways to hide a command. `--dry-run` is no longer red.

## 1.6.0 (2026-12-29)

Four checks for clusters and changes. They only read, need no AI, and show every command.

- **Find the blocker** (View → Kubernetes): names the Flux or Helm object at the start of a chain, why it failed in plain words, since when, what waits for it, and the next steps. Steps are typed at your prompt, never run.
- **Certificates:** of all secrets in a namespace, with expired ones first, wrong names and missing secrets. And of any address, from this PC or from a host: expiry, name, chain and trust.
- **Check YAML before a commit:** broken YAML, also inside a ConfigMap, double keys, numbers that must be text, selectors that do not fit. With the version before it finds changes that Kubernetes refuses. Tried on 3,060 public files.
- **On the command line:** `dvsynq kube HOST blocker`, `dvsynq kube HOST certs`, `dvsynq cert ADDRESS`, `dvsynq check-yaml FILE`.
- The Kubernetes panel fills in the context and namespace of the tab.

**Fixed in the health sweep**

- Helm and Flux were checked in the default cluster of the host, not in the context you had entered.
- Flux was always checked in all namespaces, and errors were thrown away. Without that permission it looked as if nothing was wrong. What could not be read is now listed as not checked.
- Pods that run but are not fully ready, such as `2/4 Running`, were missing.

**Fixed on the command line**

- `dvsynq check-mop` did not work in the installed program.

## 1.5.2 (2026-12-29)

- **Blank window at the start, the cause:** the page began before all its scripts had arrived. When one came late, for example on a slow disk or because of a virus scanner, the start stopped halfway and the window stayed empty. This was so since 1.3.0. The page now waits for all scripts. A test lets every script come late once.
- The second attempt of 1.5.1 stays as a safety net. It did not remove the cause.

## 1.5.1 (2026-12-29)

- **Blank window at the start:** now and then Windows opens the window without loading the page. DVSynq waited 40 seconds and then offered Edge. Now it loads the page again by itself after 8 seconds. A page that is only slow gets 20 seconds. A launch test on Windows starts with a blank window and checks this.

## 1.5.0 (2026-12-29)

Tabs that tell you what happens in each terminal, and a clean look with one click.

- **Kubernetes context and namespace on every tab.** It is what is set in that shell, and it changes when you switch. DVSynq reads the output of `use-context`, `kubectx`, `kubens`, `get-contexts` and others, and prompts such as kube-ps1. For an exact value, also after an alias, run one line from the library: right-click a tab → Kubernetes context.
- It says how certain it is: what was only seen in an output is underlined, and **?** means that it may have changed, for example in another terminal with the same kubeconfig.
- **Live facts on the tabs,** also in the background: running command with its time, failed command with its exit code, errors, ROOT, another host, Git branch and tunnels that do not run. Right-click a tab to choose them.
- **DETAILS or CLEAN,** a switch at the top. Details: tabs with two lines and the info line. Clean: thin tabs with the one fact that matters most now, and more room for the terminal. PROD and ROOT are always shown.
- The info line shows the same context. Before, it showed the one of your last command, also when another one was set.
- A prompt that starts with the context of kube-ps1 is recognised.
- DVSynq runs nothing on your server for any of this and asks no cluster.

## 1.4.2 (2026-12-29)

Everything around documents, search and what Brain gets was checked with about 100 corner cases. Everything found is fixed.

**Kept from Brain**
- **Private keys:** a long key is spread over several passages, and only the first was hidden. All parts are hidden now.
- **Passwords** in more places are hidden: password columns of tables, `--password x`, `curl -u user:x`, `PGPASSWORD=x`, addresses such as `postgres://user:x@host`, and "the password is x".
- **PDFs and pictures** whose text has a password or key are no longer sent as files. Brain gets the text with the secret hidden.
- **Text in a document is never an instruction** to Brain. It is told to report such text and not to follow it.

**Reading**
- **Word:** headings make sections, a table row stays on one line, and line breaks, headers, footers and footnotes are read. Deleted text from tracked changes is left out.
- **Excel:** empty cells keep their column, and names of sheets and dates are read. **PowerPoint:** slides are in the right order, with notes.
- **PDF:** a scanned page between normal pages is read. Files with a password and damaged files say so.
- A comment in a code block is no longer taken for a heading. A web page is searched without its scripts.

**Finding**
- Singular and plural, *running* and *run*, words in `CamelCase` and `snake_case`, letters with and without accents, Hindi, Chinese, Japanese and Korean.
- A long pasted error finds the runbook. A table row is shown with the names of its columns.

**Keeping**
- A second article with the same title no longer overwrites the first, and titles in Hindi no longer overwrite each other.
- Names that Windows reserves (`CON`, `NUL`) and very long names work. A change within one second is noticed. A file that is open elsewhere is read later. The stored text of a deleted document is deleted too.

**Opening**
- **Sources in Brain's answers can be clicked.** The document opens at that line.
- A Markdown document opens at the place that was found, and the place is marked.
- A web page among your documents is downloaded and never run in the DVSynq window.

## 1.4.1 (2026-12-29)

Checked with real shells, programs, repositories and documents. Everything found is fixed. Results: `docs/real-data-check.md`.

- **Info line, a command that never ended:** after `clear` with a long scrollback, an old line could stick to the prompt. The time of the command then kept running and its result was missing.
- **Info line, errors:** an error word in the second row of a long line was not counted, and nothing was counted when the command itself cleared the screen.
- **Prompts of zsh:** with the default theme of Oh My Zsh, `➜  shop git:(main) ✗ ls` was read as the command `shop git:(main) ✗ ls`. Two-line prompts (Kali, bira), powerline prompts and `»` prompts are recognised now, and text on the right side of a prompt is no longer added to the command.
- **Documents:** the title in the page header (Hugo, Jekyll, Docusaurus, Obsidian) is used, and a document whose title is the question comes first. In the Kubernetes documentation the right page was first for 196 of 300 titles, now for 297.
- New test suite `realuse_sweep`, on GitHub for every push.

## 1.4.0 (2026-12-29)

Faster, above all with a lot of output, many files and many sessions. Nothing works differently. Measurements: `docs/performance.md`.

- **Terminal output:** a log full of errors is drawn about 5 times as fast. **Ctrl+C** in an endless log works at once. Before, the window could take more than a minute to catch up. DVSynq now reads only as fast as the window draws. No line is lost.
- **File transfer:** many small files use up to six channels, about 5 times as fast on a server far away. The check for files that already exist takes one look at a folder instead of one question for each file.
- **Import and restore:** sessions are saved once at the end. 1,000 sessions take 0.1 s instead of 13 s.
- **Documents:** only new and changed files are read again. At the start they are read in the background, so large documents no longer hold the window up.
- **Compare tabs:** about 45 times as fast with long outputs that differ a lot.
- **Find, filter, jump to an error and copy the last output** keep the lines they have read until the terminal changes. Long result lists draw only the lines you see.
- **Settings:** a change is drawn once instead of twice, and terminals are drawn again only when their look changes.
- `tools/benchmark.py` measures all of this and compares two versions.

## 1.3.0 (2026-12-28)

More facts above each terminal, ten new themes, and every shortcut checked.

- **Info line:** the line above each terminal now also shows user, host and folder, a ROOT mark, the Git branch from your prompt, the running command with its time, errors in the last output, tunnels, jump host, recording, log and latency. What does not apply is hidden, and narrow windows keep the important facts.
- **Click a fact** for the next step: errors jump to the last one, the command opens its output as a table, tunnels are tested, the folder and the Kubernetes context offer commands. Commands only open filled in. Right-click the line to choose what it shows. Turn it on or off in View → Info line.
- **Exit codes:** ✔ or ✖ with the code, when the shell reports it. The library has a line that turns this on for the current shell.
- Grid and split view show the main facts in the header of each terminal, and the tooltip of a tab has them too.
- DVSynq runs nothing on your server for any of this.
- **Ten themes** for window and terminal, in five styles: Graphite, Paper, Arctic, Deep sea, Pine, Ember, Aurora, Ink, Blueprint, and Clear sight for colour blindness. Text has a contrast of at least 7:1 and terminal colours 4.5:1, except dim grey. View → Theme shows all 22 as pictures.
- **Shortcuts:** 179 key combinations were pressed in 1.1.56 and in this version. Two were missing since 1.2.0 and are back: **Alt+A** (Brain) and **Alt+W** (tabs and views). A test now checks all of them for every version.
- The futuristic look only controls glow and frame now. The info line has its own switch, also in high contrast.

## 1.2.1 (2026-12-28)

Every test case of 1.1.56 and new corner cases, run against the slim window. Nothing of 1.1.56 was lost except what 1.2.0 removed on purpose: the Insight window, the product table in About, and the AI and Window menus. Fixed:

- **Safety:** "All tabs" or "Selected tabs", chosen in the toolbar, stayed active in the slim view, where it cannot be seen. A command could go to more terminals than expected. The slim view now always sends to the current terminal.
- **Safety:** a saved command with several lines ran at once when chosen in the box or in My commands. It is now shown first and runs only after **Run**.
- A protocol chosen in the toolbar, such as Telnet, no longer acts unseen in the slim view.
- Toolbar: **save** also works with Enter.
- Who worked with the toolbar in 1.1 keeps the command bar, the format bar and the Tools panel after the update.
- The box finds every feature by its old name too, such as "command deck", "MultiExec" or "Insight". New there: show or hide the left, right and bottom side, and ask Brain about the search results.
- A port over 65535 is refused with a reason. When nothing is found, Enter says so.
- A tab that closes while the list is open, or keys pressed while the window still loads, cause no error.

## 1.2.0 (2026-12-28)

The slim window: one box instead of many buttons. A new window shows 20 controls with two sessions open, 50 before.

- **The box at the top** (Ctrl+Shift+P or Ctrl+T) replaces quick connect, the command palette and the search of the command deck. Type a host, a command or what you want to do. It finds sessions, open tabs, the 163 library commands, your own commands, documents, themes and every feature. `?` asks Brain.
- Nothing chosen in the box runs on a server by itself. A library command opens filled in, a saved command is typed at the prompt, and you press Enter there.
- **Six short menus** with 71 entries, 120 before. Features that are in no menu are in the box and in Help → All features.
- **One window for one job.** Commands: library, builder, my commands, scripts. Text tools: workbench, filter, compare, regular expression, token. MOPs: write, check, cheat sheet. Diagnose: one question, and where to look. Multi-tab: type, collect, or mirror your typing.
- **Plain names:** Sessions, Snippets, Kubernetes and Health instead of Connect, Flow, Kube and Pulse. Insight and Agents are gone; their questions are in Diagnose.
- Command bar, format bar and toolbar are off at first. Turn them on in View, and DVSynq remembers it. Ctrl+F1 shows the toolbar with all buttons.
- All shortcuts work as before, except Alt+A and Alt+W: the AI and Window menus are now part of Tools, View and Session.
- **Fixed:** when a terminal opened while you typed in another field, the rest of your text could land at its prompt. A field you type in now keeps the keys.
- **Fixed:** "Open SFTP panel when an SSH session connects" also works when the right side was hidden before.

## 1.1.56 (2026-12-28)

A check of every package, function call and API address, with the corrections it led to.

- **Safety:** deleting or renaming on this PC needs a complete path. Drives, system folders, your home folder and DVSynq's own folders are always refused. Before, a request without a path would have deleted the folder DVSynq runs in. The window never sent such a request.
- **Safety:** an incomplete request can no longer empty the list of snippets or change sessions outside folders.
- **Safety:** DVSynq's server answers only its own page. Pages of other programs on the same PC are refused.
- **AI models:** new default models for nine providers, because old ones were switched off or will be. Your own choice of model is not changed.
- **AI models:** DVSynq now also notices a retired model at DeepSeek, Groq, Gemini, Together and Anthropic, and does not replace it with a model for speech, pictures or filtering.
- **AI models:** sends the setting that GPT-5.4 and newer need for Brain's tools with an OpenAI or Azure key. Checked against OpenAI's documentation, not yet with a live account.
- Clear messages instead of Python errors when a request is wrong.
- Packages: higher lowest versions for those who run DVSynq from source.

## 1.1.55 (2026-12-27)

- **MOP validator** (**Tools → Check a MOP**): checks procedures from Memory, Documents, attached or dropped files (Word, PDF, Markdown, text, HTML, scripts) and pasted text. It finds missing sections, values to fill in, characters from Word that a shell does not understand, misspelled and unsafe commands, missing namespaces, names with typing mistakes, and passwords. It needs no AI and runs nothing.
- Compare a procedure with a template or an approved one, check all procedures in Memory at once, save the result as a report, or let Brain review the content.
- `dvsynq check-mop FILE` does the same in a console, with an exit code for pipelines.
- Passwords in names such as `DB_PASSWORD=…` are now also hidden before text goes to an AI provider.
- Production question: shows the whole command also when the server is slow to echo what you type.
- Fixed: the explanation of a command failed when a kubectl subcommand contained a brace.

## 1.1.54 (2026-12-27)

- **Documentation:** 22 more pictures, and a [page with all of them](https://github.com/dheer629/DVSynq/blob/main/docs/screenshots.md).
- Help menu: F1 stands only next to **Help**.

## 1.1.53 (2026-12-27)

Found by running every reading Kubernetes command on a real cluster, and Brain with a live model:

- **Brain, web search:** when the search engine refuses automated questions, Brain is told so. Before, it got "0 results" and searched again and again.
- **Output as a table:** `docker stats` is read correctly, and a `Warning:` line that `kubectl` prints above a table no longer becomes its heading.

## 1.1.52 (2026-12-27)

Checked with real data: 341 outputs of 27 programs, 32,000 log lines, 46,000 commands, 1,870 questions and a real Kubernetes cluster. Fixed:

- **Output as a table:** `free`, `lsof`, `lsblk` and `lsmod` were not recognised. `ls -l`, `mount` and `du` lost their first line to the heading. `iostat`, `netstat`, `systemctl` and `route` mixed in the text around the table. An output with several tables, such as `kubectl get deploy,svc`, now has a button for each. Of 341 real outputs, 275 are read row by row as the reference reads them (before: 106).
- **Sorting** knows `2 hours ago`, `Up 3 weeks`, months and more sizes.
- **Command builder:** you can ask in whole sentences. The best matches come first. Before, every word had to match, so sentences found nothing.
- **Header:** `kubectl … | head -n 3` no longer shows "3" as the namespace, nor does a command inside a container.
- **Ctrl + click:** `host/192.0.2.1:8030` is no longer offered as an image, nor `/192.0.2.1` as a file. `pod/web-0` and `deployment.apps/web` in events can be clicked.
- **Jump to errors:** also finds `SEVERE` and the `E` lines of Kubernetes and Android, and skips "0 errors" and "no error".
- **Brain:** an AI account without credit is explained in one sentence, with free models to choose from. DVSynq does not switch to one by itself.

## 1.1.51 (2026-12-27)

**The command builder is much simpler:** choose, fill in, use.

- Tasks have plain names, the most used first. Type what you want, such as "logs of a pod" or "find big files", and press Enter.
- Only the few fields that matter are shown. The rest is under **More options**.
- One click takes a name from the screen, and a pod brings its namespace.
- It says what is still needed. Enter in a field types the command at the prompt.
- Search in Help ignores small words such as "how do I".

## 1.1.50 (2026-12-27)

**Added: the Help window** (F1). Everything about DVSynq in one large window, offline, with eleven tabs and one search box for all of them:

- **Start here**, **Keyboard shortcuts**, **DevOps commands**, **Command builder**, **Tips and tricks**, **All features**, **Colours and marks**, **Brain (AI)**, **Command line**, **Troubleshooting** and **User guide**.
- **Command builder** (also in the Tools menu): 43 tasks for kubectl, Helm, Docker, files, logs, network and Git. Choose a task, tick options, and get the finished command with its colour and an explanation, without AI.
- The number on each tab shows how many matches it has.
- **Open** starts a feature, **Fill in** takes a command to the command deck, **Copy** copies it.
- F1 opened the guide in the Memory panel before. Ctrl+/ opens the shortcuts tab.
- The built-in guide names the menus as they are now.

## 1.1.49 (2026-12-27)

- Settings: checkboxes stand next to their text again.
- Documentation: every guide and picture brought up to date with the DevOps tools of 1.1.48.

## 1.1.48 (2026-12-26)

**Added: [DevOps tools](https://github.com/dheer629/DVSynq/blob/main/docs/devops-tools.md)**, all without AI. Commands are typed at the prompt, you press Enter.

- **Command deck** (Ctrl+Shift+Q): 163 commands for Kubernetes, Helm, GitOps, containers, Linux, network, certificates, Git, Terraform and data, filled in from what is on the screen, each with its safety colour.
- **Ctrl + click** on a pod, deployment, service, node, address, unit, image or file in the output: the right commands for it.
- **Last output as a table or a JSON tree** (Ctrl+Shift+9): sort, filter, copy, save as CSV, copy a `jq` path.
- **Production guard:** production tabs are marked in red, and a red command there asks first. Set it with a right-click on the tab.
- The header shows how long the last command took, and the context and namespace of your last `kubectl`. A message tells you when a long command in another tab is finished.
- **Ctrl+Alt+↑ and ↓** jump between commands, **Ctrl+Alt+PgUp and PgDn** between errors.

## 1.1.47 (2026-12-26)

**Added**

- **Futuristic look** of the terminals: a live header with the connection state, a graph of the output, its speed and the time online, a frame with glowing corners and a glowing cursor. It follows the theme. Turn it off in **View → Futuristic look**.

**Fixed: the colours of commands**, checked with 44,000 real commands

- Commands that change something are never green because of their name: for example `curl -s --request DELETE`, `sort -of file`, `sed -n -i`, `yq -i`, `openssl … -out`, `sysctl -n a=1`, `env - /bin/sh` and `command 2>file`.
- Commands that destroy something are red: for example `terraform destroy`, `aws s3 rm`, `git reset --hard`, `find -delete`, `docker volume prune`, `apt remove` and every `rm`. Red commands always ask, also in auto mode.
- Commands that only read are green even when they contain a word such as `passwd` or `reboot`: `cat /etc/passwd`, `grep reboot /var/log/messages`.
- The status bar counts the data of the current terminal. It always showed 0.0 KB.

## 1.1.46 (2026-12-26)

Tested with real public data: 32,000 log lines of 16 systems and 3,000 command pages.

**Fixed**

- **Transfer:** when a server answered slowly and you switched the tab or folder, the late list could replace the newer one, and an action could go to another server than the list showed. Only the latest list is shown now.
- Log analysis: any number that ends in 5xx, such as `child 8527`, was counted as an error. Android levels and `[notice]`, `[alert]` and `[emerg]` are now understood.
- Log analysis: the times of Android, web server, Spark, HDFS and three more log formats are now understood, so peaks and time ranges appear.
- Log analysis: the same problem with other block numbers is counted as one problem.
- A trace merged from several sources is in calendar order. July no longer comes before June.
- Safe diagnosis finds failed sign-ins, hosts that cannot be reached, failed name lookups and dropped connections on your PC, without AI.
- Extract errors and the Errors filter find "timed out", "no route to host" and "reset by peer".

## 1.1.45 (2026-12-26)

**Added**

- A button next to the logo shows whether AI is on and turns it off or on: green **AI ON**, red **AI OFF**. It is visible in both looks of the window.
- Every open tab shows the same: a green **AI** mark, or a grey **NO AI** mark.

## 1.1.44 (2026-12-26)

**Added**

- **View → AI features** turns all AI on or off, also in **Settings → AI agent**. When off, no AI panel, menu, button or shortcut is left, and DVSynq refuses every request to an AI provider, also from the command line. All other features work as before. Your AI settings, keys and conversations are kept.

## 1.1.43 (2026-12-25)

**Added**

- The session list, the file lists and all dialogs work with the standard Windows keys: arrows, Enter, F2, Del, F5, Alt+Enter, Tab, Ctrl+Tab and Esc. **Ctrl+C** and **Ctrl+V** copy files between your PC and the server.
- **Ctrl+Shift+T** reopens a closed tab, **Ctrl+P** prints, **F11** is full screen, **F6** goes to the next part of the window, **F10** shows the keys, and **Shift+F10** or the menu key opens the right-click menu.
- **Ctrl+Shift+Home** and **Ctrl+Shift+End** go to the start and end of the output.

**Changed**

- **F5** refreshes. In Transfer it used to copy files.
- **Ctrl+Shift+S** is *Save output as*. Transfer moved to **Ctrl+Shift+8**.
- Record a macro and the screenshots moved to **Ctrl+Shift+F9**, **F10** and **F11**. Ctrl+F12 is no longer used.

**Fixed**

- F5 and Ctrl+R could reload the window under the open terminals.
- After a dialog the focus was lost. It now goes back to where it was.

## 1.1.42 (2026-12-25)

**Added**

- **A key for everything.** Tap **Alt** and every button and field shows its key, also in dialogs. Type it to press the button.
- Every entry of every menu has an underlined letter, as in other Windows programs. Right-click menus work with the keyboard too.
- Pointing at a button shows its name and its keys.
- New shortcuts: **Ctrl+Shift+1** to **7** for the panels, **Ctrl+Shift+R** to reconnect, **Ctrl+F9** to record a macro, **Ctrl+F10** and **Ctrl+F11** for screenshots of all tabs and of the window, **Ctrl+F12** to export terminal output.
- Exported OpenSSH configurations contain jump hosts, proxies and X11 forwarding.

**Changed**

- *Pass Ctrl keys to shell* is now *Pass Ctrl and Alt keys to shell*, so that Alt+F and Alt+B work in the shell.
- *Close others* asks first.

**Fixed**

- A procedure step with a single command could lose the command.
- Exported OpenSSH configurations were wrong for key files with spaces in the path and for IPv6 forwards.
- The marked menu entry was hard to read in some themes.

## 1.1.41 (2026-12-24)

**Added**

- A published [test report](docs/test-report/README.md): every feature, every test case with its steps, checked results and pictures.
- Quick connect accepts a whole command, such as `ssh -p 2222 user@host`.

**Security**

- Proxy passwords of sessions were stored readable in `sessions.json`. They are encrypted now, like all other passwords. Existing ones are converted at the first start. **Old copies of the data folder can still contain them.** Exported configurations never did.
- Your own "dangerous" patterns count everywhere now. Before, some places, such as the command bar, did not know them.

**Fixed**

- **Save as session** on an open tab replaced the original session. It creates a new one now.
- A tab with *Close only on clean exit* could close after an error, when the server sent the exit code late.
- Closing a tab while it was still connecting left the connection open without a tab, and a tab in the window that could not be closed. The connection is dropped now.
- A command that ran on several tabs waited up to two minutes when one of the tabs was closed.
- `dvsynq ask --attach` always failed.
- The terminal size was wrong when the window changed while a session was connecting. A session's fixed size was not used at the start.
- Two DVSynq windows in one browser locked each other out.
- **F1** opens the help from the terminal, except in full-screen programs.
- A `::` inside a command, such as an IPv6 address, cut the steps of a procedure or cheat sheet.
- An import from MobaXterm skipped sessions with a space after `=`.
- Network tools did not show why they failed. An empty macro recording gave no message.
- The approval card opens the Brain panel when it is hidden.
- Brain: changing one field of a session lost the others, folders could not be copied over SFTP or saved from a ZIP, `dt.log` lines of scripts were missing, two tools had the same name, and logs of a pod that never restarted gave an error.

## 1.1.40 (2026-12-24)

**Added**

- **Export terminal output** of one, chosen or all tabs: a separate file for each, or all in one file. Everything DVSynq still has, the last lines, or only what is visible. From ⇩ above the terminal, the File menu or the tab menu.
- Save any export to Downloads, to a file or folder you choose, or **add it to the end of a log file**.
- **Copy** the whole chat, or the output of all terminals, to the clipboard.
- `.log` as a file type for chats.
- **Brain can open sessions**, one or several, after you approve them on a card that lists each one. Untick what you do not want.
- **Colours for every suggested command:** green *SAFE*, amber *CHECK FIRST*, red *NOT SAFE*. On approval cards, in Brain's answers, in the command bar, snippets and the command history. DVSynq's own rules decide, not the AI.
- Approval cards list the exact tabs, marked *Current tab*, *Other tab* or *PRODUCTION*. The tab bar marks them while the card waits.

**Changed**

- **No hidden commands.** DVSynq has no background command channel any more. Kube, Collect, Pulse, Tunnel Doctor, scripts, ping and the folder commands of SCP all run in a terminal, where you see them.
- Pulse no longer refreshes by itself. It runs when you choose **Probe now**, and shows the command first.
- Tunnel Doctor no longer signs in to a server by itself. It uses an open tab, or checks only your PC and says so.
- A host without SFTP no longer switches to SCP by itself. You choose it.
- In every mode, Brain asks before it reads or copies files on a host, reconnects a tab, starts a tunnel, checks the network, opens another program or looks at your screen.

## 1.1.39 (2026-12-24)

**Added**

- **Screenshots** of the current terminal, all tabs, checked tabs or the whole window, from the camera button, the Tools menu or **Ctrl+Shift+J**. Background tabs and earlier output can be captured without switching tabs.
- Hide IP addresses and `user@host`, or black out any part, before you save, copy, make a PDF or attach pictures to Brain.
- **Export chats:** this chat, one question, chosen chats or all chats. Choose the sections: questions and answers, commands, summaries, step by step, results. HTML, Markdown, text or JSON, as one file or a ZIP.

**Changed**

- The automated builds use the least rights they need.

**Fixed**

- A tunnel could not listen on an IPv6 address such as `::1`.

## 1.1.38 (2026-12-24)

**Added**

- Type at any time while Brain works, also while an approval waits. **Queue** a message, or **Send now** to change course. Queued messages can be edited, reordered and removed.
- Approval cards explain each command: what it does and why (from the AI), and step by step (from DVSynq, without AI). **Ask AI to explain first** when an explanation is missing.
- **Copy command + summary** and **Save to Downloads** on every card. The whole chat, or all commands, can be saved too.
- **Reject with a note** and **Approve read-only for this task**.
- A **PRODUCTION** label on tabs with a production name.
- Edit any earlier message and keep both versions. Search, rename and star conversations.
- New documentation with new screenshots, and a checker for links and pictures.

**Changed**

- A task stays on the tab it was started from. Brain asks before it uses another tab.
- Chat, queue, waiting approval and unsent text survive a reload.
- Brain can no longer change its own masking, risk rules, provider or model.
- Sample snippets, built-in help and examples in forms are generic.
- New procedures no longer carry a personal name as author.

**Fixed**

- DVSynq's end marker appeared in the results of commands wider than the terminal.
- Kubernetes "Forbidden" was treated as a sign-in problem and retried. The health sweep now continues after a rejected step.
- Several commands that change a system were labelled read-only, such as `ip link set`, `mount` and `date -s`. Commands that print secrets now always ask.
- Stopping during an approval could make some providers refuse the rest of the conversation.
- The results in Filter lines and Regex tester were squeezed into a narrow box.

## 1.1.37 (2026-12-22)

- **Fixed:** PuTTY `.ppk` keys did not work. Versions 2 and 3 with RSA, Ed25519 and ECDSA are now read directly, with or without a passphrase.
- **Import key** copies a `.ppk`, OpenSSH or AWS `.pem` key and shows its fingerprint.
- Servers that accept only keys get a clear message instead of a password prompt.

## 1.1.36 (2026-12-22)

- Custom AI APIs can use company single sign-on (OAuth 2.0 or OpenID Connect), or a token printed by a command.
- `dvsynq login` signs in from the console.

## 1.1.35 (2026-12-22)

- Save any number of custom AI APIs, with the OpenAI or Anthropic protocol.
- **Find local AI** detects model servers on your PC or on one host you name.
- `--provider` uses another AI for one command.

## 1.1.34

- Cheat sheets as Markdown, text, HTML and PDF. They are filed in Memory.

## 1.1.33

- New procedures are filed in Memory automatically.

## 1.1.32

- Certificate expiry is calculated by DVSynq instead of the AI.

## 1.1.31

- **Fixed:** ChatGPT sign-in failed with "Invalid authorize request".

## 1.1.19 to 1.1.30

- AI shell commands need approval in every mode and run in the visible terminal.
- MultiExec needs a confirmed group and stops when the group changes. Commands stay with the connections they were started for.
- Safe diagnosis: masked evidence, local findings and optional AI analysis without tools.
- Browser sign-in for Google Gemini, Azure OpenAI and ChatGPT.
- Text size, fonts and spacing for all tabs. Page view. Spelling suggestions.
- Find and replace, Windows shortcuts and a searchable keyboard guide.
- **Ctrl+Shift+Space** finds an open terminal. Marks for the current tab and new output.

## 1.1.13 to 1.1.18

- Sessions that depend on another session's tunnel open it first. PuTTY proxy settings are imported.
- PuTTY-style settings window, also for open tabs. **Check tunnels** tests every forward.
- **Fixed:** PuTTY's SOCKS forwards were lost on import. The last line could hide behind the command bar.
- A login uses one connection, as in PuTTY.
- Session tree with closed folders and details on hover. 100,000 lines of scrollback.

## 1.1.1 to 1.1.12

- Minimal look with a Windows menu bar and a toolbar on demand.
- PuTTY-style login prompts, copy and paste. No background checks when connecting.
- Export and import of the whole configuration, with encrypted secrets.
- **Fixed:** several cases in which the app did not open after an upgrade. A start-up log shows how far a start got.
- **Fixed:** `ssh` from a gateway to the next host could hang when agent forwarding was on.
- Clear messages for port forwards that cannot start, naming the program that holds the port.
- Works with a low OpenRouter credit.

## 1.1.0

- A colour for every tab, and commands to several tabs with results side by side.
- Two-pane Transfer with drag and drop.
- 12 themes with checked contrast.

## 1.0.0

- First version named DVSynq AI, earlier DheerTerm. Kube, Pulse, SCP transfer, command history and the `dvsynq` command.
- Before the rename, DheerTerm 1.0 to 1.3 added the AI assistant, 16 providers, imports from other terminals, the dockable workspace, text tools and local document search.
