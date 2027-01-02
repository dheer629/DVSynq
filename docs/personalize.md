# Personalize

To find one setting, type its name in the [box at the top](getting-started.md#the-box-at-the-top), such as `font size` or `>motion`. Enter opens Settings at this place.

![Only features and settings that have to do with fonts](images/box-setting.webp)

## Panels

Drag a panel's tab to the left, right or bottom edge, onto another panel, or into the open to float it. The ⋮ menu offers the same. **View** shows and hides panels.

| To | Press |
|---|---|
| Hide everything except terminals | **Ctrl+Shift+Z** |
| Show or hide the toolbar | **Ctrl+F1** |
| Restore the default arrangement | **Ctrl+Shift+0** |

Three resets are easy to confuse: **Ctrl+0** resets the text size, **Reset** in the format bar resets fonts and colours, and **Ctrl+Shift+0** resets the panels. None of them clears a terminal.

![Two saved layouts](images/layouts.webp)

**Layouts** saves a set of open tabs under a name and opens it again. It reconnects the sessions but does not restore running programs or earlier output.

## Themes

Open **View → Theme** and click a picture. The window changes at once. **System** follows the light or dark mode of Windows. The terminal colours follow the theme, or you can choose them separately in the same window.

![The theme window with all 23 themes](images/theme-gallery.webp)

**Linen** is made for long days on a bright screen: warm light sides, a white work area, soft violet for what is selected, and open folders as quiet headings.

![The Linen theme with icons and pinned sessions](images/linen.webp)

Eleven themes also change the shapes of tabs, buttons and the info line:

| Style | Themes |
|---|---|
| **Flat**, surfaces without lines | Graphite (neutral grey), Pine (quiet green) |
| **Lines**, like a printed page | Paper (warm white), Ink (black on white), Clear sight (safe for colour blindness) |
| **Round** | Arctic (cool white), Deep sea (navy and teal) |
| **Blocks** | Ember (warm dark, amber), Blueprint (blue on a grid) |
| **Glow** | Aurora (violet and green) |
| **Soft** | Linen (warm light, violet) |

![All 23 themes](images/themes.webp)

![The workspace in the Windows light theme](images/theme-light.webp)

If Windows uses a high-contrast mode, DVSynq follows it. You can also set the theme in **Settings → General**.

![Themes and terminal colours in Settings](images/settings-general.webp)

## DevOps mode and Normal mode

The switch at the top chooses how much you see. So do **Ctrl+Shift+F12**, **View → DevOps mode** and `devops mode` in the [box at the top](getting-started.md#the-box-at-the-top). DVSynq remembers your choice.

| | **Normal** | **DevOps** |
|---|---|---|
| Tabs | One thin line: state and name | Two lines with [facts](#facts-on-the-tabs) |
| [Info line](#info-line) above the terminal | | Shown |
| [Times beside the lines](terminal.md#times-beside-the-lines) | | Shown, if you turned them on |
| Status bar | User, host and state | Also data sent and received, tunnels, the AI model |
| **PROD** mark, dot for new output, **AI** and **Safe** | Shown | Shown |

![Normal mode: thin tabs with the names of the sessions, and the terminal](images/normal-mode.webp)

![DevOps mode: Kubernetes context, a running and a failed command on the tabs, and the info line](images/devops-mode.webp)

- Only the view changes. Sessions, tunnels, shortcuts and questions before red commands work the same in both.
- In Normal mode, point at a tab to read its facts.
- Errors and warnings in the output keep their colours. Turn that off in **Settings → Highlighting**.

### Facts on the tabs

DevOps mode shows them. They change while you work, also on tabs in the background.

| Fact | Meaning |
|---|---|
| **ROOT** | You are root there |
| **✖ 1 helm upgrade** | The last command failed, with its exit code |
| **▶ helm upgrade 1 m 12 s** | A command runs for more than 3 seconds |
| **⇄ 1/2** | One of two port forwards does not run |
| **3 errors** | Lines with an error in the last output |
| **⎈ london-k8s / shop** | Kubernetes context and namespace |
| **↪ web-gw-1** | You went further, to another host |
| **⑂ main** | Git branch, if your prompt shows it |
| **⏱ 2 m 5 s** | The last command took more than 15 seconds |

Point at a tab for all of them in words. **Right-click a tab → Shown on the tabs** chooses the facts. Exit codes need a shell that reports them, see [below](#info-line).

### Kubernetes context and namespace

The tab shows what is **set** in that shell: what `kubectl` uses without `--context` and `-n`. Options of a single command do not change it. DVSynq never asks a cluster and never types anything for it. It knows it from:

1. **Your shell**, if you turn that on. This is exact, also after an alias, a script or another `KUBECONFIG`. **Right-click a tab → Kubernetes context → Show the current Kubernetes context on the tab, exactly**, then press Enter. The line runs `kubectl config view` before each prompt. That reads your kubeconfig file, does not contact the cluster, and takes a moment (about 0.05 to 0.1 seconds). It lasts until you close that shell. Add the line to `~/.bashrc` or `~/.zshrc` to keep it.
2. **The output of commands**: `use-context`, `set-context --current`, `get-contexts`, `current-context`, `kubectx`, `kubens`, `oc project`. An alias that prints nothing is not noticed.
3. **Your prompt**, if it shows the context, as kube-ps1 and starship do.

| You see | Meaning |
|---|---|
| ⎈ london-k8s / shop | Certain: from your shell or your prompt |
| *⎈ london-k8s / shop*, underlined | Last seen in an output, or used by your last command |
| ⎈ london-k8s / shop **?** | It may have changed since, for example by a switch in another terminal with the same kubeconfig |
| ⎈ london-k8s / **?** | The namespace is not known |

> Look at the context in the command itself before you change something in production. In `tmux` and `screen` the report of the shell does not reach DVSynq.

## Info line

In DevOps mode, the line above each terminal tells you where you are and what happened. Items that do not apply are hidden.

![The info line: Online, the session, user, host and folder, the Kubernetes context, the last command, errors, a graph of the output, its speed, the time online and the size](images/futuristic.webp)

| Item | Meaning | Click |
|---|---|---|
| **Online**, **Connecting**, **Sign in**, **Offline**, **Failed** | State of the connection | |
| **PRODUCTION**, **ROOT** | A [production system](devops-tools.md#production-guard), or you are root here | |
| Session | Its name | Settings of this terminal |
| `user@host:folder` | From your prompt. **↪** means that you went further, to another host | Folder commands, file transfer |
| **⑂** | Git branch, if your prompt shows it | Git commands |
| **⎈** | Kubernetes [context and namespace](#kubernetes-context-and-namespace) | Kubernetes commands and panel |
| **▶**, **⏱**, **✔**, **✖ 2** | Running command with its time; time of the last one; success; exit code | Its output as a table |
| **2 errors** | Lines with an error in the last output | Go to the last one |
| **⇄ 2/3** | Two of three port forwards run | Test the tunnels |
| **via** | Jump host or proxy | |
| **● REC**, **▤ LOG** | A macro is recorded, a log is written | Stop it |
| Graph, **↓**, **Up**, 142×43 | Output of the last 40 seconds, its speed, time since you signed in, columns and lines | |

- **Right-click** the line to choose its items. Turn it off in **View → Info line**.
- In the grid and split views the main facts are in the header of each terminal. The tooltip of a tab has them too.
- A click never runs a command. Commands open filled in, and you decide.
- DVSynq reads the prompt, your typed commands and the output in its own window. It runs nothing on your server for the line. An unusual prompt shows less.

**Exit codes** need a shell that reports them. For bash, open **Tools → Commands**, search for `exit codes` and run the line. It lasts until you close that shell. Add it to `~/.bashrc` to keep it. Shells that send the codes of iTerm2 or VS Code work without it.

## Futuristic look

Some themes, such as DVSynq and Aurora, can add glowing corners, a faint grid and a glowing cursor in DevOps mode. This is off at first. To turn it on, type `futuristic` in the box at the top, or use **Settings → General**. High contrast always uses the plain look. If Windows is set to show no animations, nothing moves.

## Motion

Small movements show what happens: the mark of the current tab glides to the next one, menus open from the place you clicked, the box at the top grows when you use it, grey lines hold the place of data that is still on its way, buttons show their progress, and a dragged panel tilts with its speed. The text of the terminal never moves.

![A button that shows its progress](images/motion-progress.webp)

**Settings → General → Motion** has three choices:

| Choice | What it does |
|---|---|
| **As Windows** | No movement when *Animation effects* is off in Windows (Settings → Accessibility → Visual effects) |
| **On** | Always |
| **Off** | Never |

## Press and hold

What cannot be undone needs a held button: deleting sessions, folders, files, documents, tunnels, snippets or the command history, and approving a **NOT SAFE** command of the AI. Hold the button, or **Enter**, until it is filled. A single click or key does nothing, **Esc** cancels. This stays the same when motion is off.

![Press and hold to delete](images/hold-to-delete.webp)

## Tab colours

Every tab gets its own colour. **Settings → General → Tab colours** can use one colour per folder instead, or none. A colour set in a session always applies.

## Highlighting

DVSynq colours errors red, warnings yellow and success green. Change the rules in **Settings → Highlighting**.

![Highlighting rules in Settings](images/settings-highlighting.webp)

## Command bar, format bar, toolbar

They are off at first. Turn them on in **View**. DVSynq remembers your choice. To start every time with the slim window, keep **Always start in the slim view** on in **Settings → General**. The toolbar is then hidden at each start, and the bars you chose stay.
