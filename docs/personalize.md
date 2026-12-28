# Personalize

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

Choose one of 12 themes in **Settings → General**. **System** follows the light or dark mode of Windows. The terminal colours follow the theme, or you can choose them separately.

![Themes and terminal colours in Settings](images/settings-general.webp)

![All 12 themes](images/themes.webp)

![The workspace in the Windows light theme](images/theme-light.webp)

If Windows uses a high-contrast mode, DVSynq follows it.

## Futuristic look

Every terminal has a thin live header, glowing corners and a glowing cursor in the colours of the theme.

![A terminal with the live header: ONLINE, the session, the Kubernetes context, the time of the last command, a graph of the output, its speed, the time online and the size](images/futuristic.webp)

| Part of the header | Meaning |
|---|---|
| **ONLINE**, **LINKING**, **SIGN IN**, **OFFLINE**, **FAILED** | State of the connection |
| Graph | Output of the last 40 seconds |
| **↓** | Output per second |
| **UP** | Time since you signed in |
| **PRODUCTION** | The session is a [production system](devops-tools.md#production-guard) |
| **⎈** | Kubernetes context and namespace of your last `kubectl`, `helm` or `flux` command |
| **⏱** | Time of the last command |
| 142×43 | Columns and lines of the terminal |

DVSynq counts these values in its own window. It runs nothing on your server for them.

Turn the look off or on in **View → Futuristic look** or in **Settings → General**. High contrast always uses the plain look. If Windows is set to show no animations, nothing moves.

## Tab colours

Every tab gets its own colour. **Settings → General → Tab colours** can use one colour per folder instead, or none. A colour set in a session always applies.

## Highlighting

DVSynq colours errors red, warnings yellow and success green. Change the rules in **Settings → Highlighting**.

![Highlighting rules in Settings](images/settings-highlighting.webp)

## Command bar, format bar, toolbar

They are off at first. Turn them on in **View**. DVSynq remembers your choice. To start every time with the slim window, keep **Always start in the slim view** on in **Settings → General**. The toolbar is then hidden at each start, and the bars you chose stay.
