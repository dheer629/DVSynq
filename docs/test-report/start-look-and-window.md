# Start, look and window

[Test report](README.md) · 59 test cases

## TC-001 Start DVSynq (empty workspace)

**✅ Passed** · 0.3 s

**Steps**

1. Start DVSynq with an empty data folder
2. Look at the title and the status bar

**Checked results**

- ✅ app loaded with token auth
- ✅ status bar shows version

![TC-001: Start DVSynq (empty workspace)](images/tc-001.webp)

## TC-002 Brand: home screen (logo, tagline, Import / Export / New session)

**✅ Passed** · 0.3 s

**Steps**

1. Start with no sessions
2. Read the start page and its three buttons

**Checked results**

- ✅ window title is 'DVSynq AI'
- ✅ logo shown (toolbar, home, status bar)
- ✅ home screen: product name and tagline
- ✅ home screen is clean: no developer name, LinkedIn or module blurbs
- ✅ home screen: Import / Export / New session buttons

![TC-002: Brand: home screen (logo, tagline, Import / Export / New session)](images/tc-002.webp)

## TC-003 Brand: subtle toolbar + status bar (name and LinkedIn only in About)

**✅ Passed** · 0.1 s

**Steps**

1. Look at the toolbar and the status bar
2. Search the window for the developer's name

**Checked results**

- ✅ status bar: just 'DVSynq AI v1.18.0' (opens About)
- ✅ toolbar: no name or LinkedIn; Import and Export visible with their words
- ✅ toolbar module buttons: Brain, Transfer, Kube, Pulse, Memory
- ✅ every toolbar control fits and nothing overlaps
- ✅ status bar version opens About
- ✅ only DVSynq's own links can be opened (arbitrary URL refused)

![TC-003: Brand: subtle toolbar + status bar (name and LinkedIn only in About)](images/tc-003.webp)

## TC-004 Brand: About dialog

**✅ Passed** · 0.7 s

**Steps**

1. Choose Help > About
2. Read version and data folder
3. Open the link

**Checked results**

- ✅ About shows v1.18.0
- ✅ About shows Data folder
- ✅ About shows Dheeraj Vishwakarma
- ✅ and no table of invented product names
- ✅ About -> Connect on LinkedIn opens https://www.linkedin.com/in/dheeraj-vishwakarma-61350918

![TC-004: Brand: About dialog](images/tc-004.webp)

## TC-005 Brand: plain names on every panel

**✅ Passed** · 0.1 s

**Steps**

1. Read the name of every panel

**Checked results**

- ✅ panels have plain names
- ✅ no panel uses an invented name

![TC-005: Brand: plain names on every panel](images/tc-005.webp)

## TC-006 Brand: theme (Midnight Black, Electric Cyan, Neon Violet)

**✅ Passed** · 0.4 s

**Steps**

1. Look at the default colours of the window and the terminal

**Checked results**

- ✅ DVSynq brand theme is the default
- ✅ Midnight Black / Electric Cyan / Neon Violet
- ✅ terminal colours follow the brand (background #07090D)
- ✅ brand theme listed first in Settings

![TC-006: Brand: theme (Midnight Black, Electric Cyan, Neon Violet)](images/tc-006.webp)

## TC-007 Migration: DheerTerm data -> DVSynq (sessions, settings, KB) on first start

**✅ Passed** · 0.1 s

**Steps**

1. Put a data folder of the old product in place
2. Start DVSynq for the first time

**Checked results**

- ✅ DheerTerm data folder copied to the DVSynq folder on first start
- ✅ sessions carried over
- ✅ settings carried over (font 15) and old default theme -> DVSynq brand theme
- ✅ KB documents carried over
- ✅ settings now live in dvsynq.yaml
- ✅ the DheerTerm folder is left untouched (rollback possible)

![TC-007: Migration: DheerTerm data -> DVSynq (sessions, settings, KB) on first start](images/tc-007.webp)

## TC-008 Configuration dvsynq.yaml + local database dvsynq.db

**✅ Passed** · 0.2 s

**Steps**

1. Change settings
2. Open dvsynq.yaml and the database file on disk

**Checked results**

- ✅ dvsynq.yaml written with a header and no secrets
- ✅ hand-edited dvsynq.yaml is applied (theme nord, font 17, readonly) and defaults fill the rest
- ✅ a broken dvsynq.yaml is set aside and DVSynq starts with its copy
- ✅ dvsynq.db created (SQLite command history)

![TC-008: Configuration dvsynq.yaml + local database dvsynq.db](images/tc-008.webp)

## TC-009 Slim view: menus, box and sessions; Ctrl+F1 for the toolbar

**✅ Passed** · 3.0 s

**Steps**

1. Start in the slim view
2. Press Ctrl+F1
3. Hide the toolbar again

**Checked results**

- ✅ menu bar shown
- ✅ only the essentials: logo, menus, quick connect
- ✅ hot-button toolbar hidden (View menu brings it back)
- ✅ File menu: New session, Import, Export, Vault, Settings
- ✅ View menu: quick-access toolbar on/off, show any panel or bar
- ✅ Windows-style menu bar: File Edit View Session Tools Help
- ✅ Alt+E opens Edit (Copy, Paste, Find)
- ✅ arrow keys move to the next menu (View)
- ✅ Ctrl+F1 shows the toolbar (menus stay)
- ✅ its ▴ button hides it again
- ✅ full toolbar restored

![TC-009: Slim view: menus, box and sessions; Ctrl+F1 for the toolbar](images/tc-009.webp)

## TC-010 Theme menu: Windows light (white background, system colours)

**✅ Passed** · 0.8 s

**Steps**

1. Open View > Theme
2. Click Windows light

**Checked results**

- ✅ Windows light theme applied (white, system colours)
- ✅ panels are white (Canvas system colour)

![TC-010: Theme menu: Windows light (white background, system colours)](images/tc-010.webp)

## TC-011 Settings: theme swatches (app + terminal colours)

**✅ Passed** · 0.8 s

**Steps**

1. Open Settings > General
2. Click several app and terminal colour swatches
3. Save

**Checked results**

- ✅ theme swatch applies live
- ✅ terminal follows with white scheme

![TC-011: Settings: theme swatches (app + terminal colours)](images/tc-011.webp)

## TC-012 Theme gallery: dvsynq

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels, dialogs and terminal

**Checked results**

- ✅ dvsynq applied
- ✅ terminal (CLI) really renders the scheme background #07090D
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-012: Theme gallery: dvsynq](images/tc-012.webp)

## TC-013 Theme gallery: windows-light

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ windows-light applied
- ✅ terminal (CLI) really renders the scheme background #ffffff
- ✅ white/light CLI background (#ffffff)
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ uses Windows system colours (Canvas, Highlight, CanvasText)
- ✅ coloured CLI output visible in the terminal

![TC-013: Theme gallery: windows-light](images/tc-013.webp)

## TC-014 Theme gallery: system

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ system applied
- ✅ terminal (CLI) really renders the scheme background #ffffff
- ✅ coloured CLI output visible in the terminal

![TC-014: Theme gallery: system](images/tc-014.webp)

## TC-015 Theme gallery: windows-dark

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ windows-dark applied
- ✅ terminal (CLI) really renders the scheme background #0c0c0c
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-015: Theme gallery: windows-dark](images/tc-015.webp)

## TC-016 Theme gallery: light

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ light applied
- ✅ terminal (CLI) really renders the scheme background #fafafa
- ✅ white/light CLI background (#fafafa)
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-016: Theme gallery: light](images/tc-016.webp)

## TC-017 Theme gallery: midnight

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ midnight applied
- ✅ terminal (CLI) really renders the scheme background #0b0e14
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-017: Theme gallery: midnight](images/tc-017.webp)

## TC-018 Theme gallery: solarized-light

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ solarized-light applied
- ✅ terminal (CLI) really renders the scheme background #fdf6e3
- ✅ white/light CLI background (#fdf6e3)
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-018: Theme gallery: solarized-light](images/tc-018.webp)

## TC-019 Theme gallery: solarized-dark

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ solarized-dark applied
- ✅ terminal (CLI) really renders the scheme background #002b36
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-019: Theme gallery: solarized-dark](images/tc-019.webp)

## TC-020 Theme gallery: dracula

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ dracula applied
- ✅ terminal (CLI) really renders the scheme background #282a36
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-020: Theme gallery: dracula](images/tc-020.webp)

## TC-021 Theme gallery: nord

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ nord applied
- ✅ terminal (CLI) really renders the scheme background #2e3440
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-021: Theme gallery: nord](images/tc-021.webp)

## TC-022 Theme gallery: high-contrast

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ high-contrast applied
- ✅ terminal (CLI) really renders the scheme background #000000
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-022: Theme gallery: high-contrast](images/tc-022.webp)

## TC-023 Theme gallery: matrix

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ matrix applied
- ✅ terminal (CLI) really renders the scheme background #000800
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-023: Theme gallery: matrix](images/tc-023.webp)

## TC-024 Theme gallery: graphite

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ graphite applied
- ✅ terminal (CLI) really renders the scheme background #17181a
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-024: Theme gallery: graphite](images/tc-024.webp)

## TC-025 Theme gallery: paper

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ paper applied
- ✅ terminal (CLI) really renders the scheme background #fbf8f1
- ✅ white/light CLI background (#fbf8f1)
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-025: Theme gallery: paper](images/tc-025.webp)

## TC-026 Theme gallery: arctic

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ arctic applied
- ✅ terminal (CLI) really renders the scheme background #ffffff
- ✅ white/light CLI background (#ffffff)
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-026: Theme gallery: arctic](images/tc-026.webp)

## TC-027 Theme gallery: deep-sea

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ deep-sea applied
- ✅ terminal (CLI) really renders the scheme background #081e2b
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-027: Theme gallery: deep-sea](images/tc-027.webp)

## TC-028 Theme gallery: pine

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ pine applied
- ✅ terminal (CLI) really renders the scheme background #18201c
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-028: Theme gallery: pine](images/tc-028.webp)

## TC-029 Theme gallery: ember

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ ember applied
- ✅ terminal (CLI) really renders the scheme background #1a1412
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-029: Theme gallery: ember](images/tc-029.webp)

## TC-030 Theme gallery: aurora

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ aurora applied
- ✅ terminal (CLI) really renders the scheme background #0f0d1f
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-030: Theme gallery: aurora](images/tc-030.webp)

## TC-031 Theme gallery: ink

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ ink applied
- ✅ terminal (CLI) really renders the scheme background #ffffff
- ✅ white/light CLI background (#ffffff)
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-031: Theme gallery: ink](images/tc-031.webp)

## TC-032 Theme gallery: blueprint

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ blueprint applied
- ✅ terminal (CLI) really renders the scheme background #0d2649
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-032: Theme gallery: blueprint](images/tc-032.webp)

## TC-033 Theme gallery: clear-sight

**✅ Passed** · 0.8 s

**Steps**

1. Choose the theme
2. Look at window, panels and terminal

**Checked results**

- ✅ clear-sight applied
- ✅ terminal (CLI) really renders the scheme background #12161b
- ✅ distinct look (toolbar colour + accent differ from every other theme)
- ✅ coloured CLI output visible in the terminal

![TC-033: Theme gallery: clear-sight](images/tc-033.webp)

## TC-034 System theme follows Windows light/dark mode live (white CLI in light mode)

**✅ Passed** · 1.4 s

**Steps**

1. Choose System
2. Switch the operating system between light and dark

**Checked results**

- ✅ System theme + Windows dark mode -> Windows dark (dark CLI)
- ✅ System theme + Windows light mode -> Windows light (white CLI)

![TC-034: System theme follows Windows light/dark mode live (white CLI in light mode)](images/tc-034.webp)

## TC-035 Windows High Contrast mode: app follows the system colours

**✅ Passed** · 0.8 s

**Steps**

1. Switch on High Contrast in the operating system

**Checked results**

- ✅ Windows High Contrast (forced colours) overrides the app theme with system colours
- ✅ the CLI switches to a high-contrast scheme too

![TC-035: Windows High Contrast mode: app follows the system colours](images/tc-035.webp)

## TC-036 Workspace: resize docks with splitters

**✅ Passed** · 0.9 s

**Steps**

1. Drag the splitters of the left, right and bottom docks

**Checked results**

- ✅ left dock resized by dragging the splitter
- ✅ dock width applied on screen
- ✅ double-click splitter restores default size
- ✅ terminal re-fitted after resize

![TC-036: Workspace: resize docks with splitters](images/tc-036.webp)

## TC-037 Workspace: drag panels to dock bottom / onto another group

**✅ Passed** · 1.7 s

**Steps**

1. Drag a panel's tab to the bottom dock
2. Drag it onto another group

**Checked results**

- ✅ drop-zone overlay shows 'Dock bottom'
- ✅ Snippets dragged into the bottom dock
- ✅ bottom dock visible with Snippets tree
- ✅ Tools dropped onto right group as a tab

![TC-037: Workspace: drag panels to dock bottom / onto another group](images/tc-037.webp)

## TC-038 Workspace: split a dock into resizable panes

**✅ Passed** · 0.5 s

**Steps**

1. Drag a panel to the edge of a dock
2. Resize both parts

**Checked results**

- ✅ left dock split into 2 panes
- ✅ pane splitter resizes the stacked panes
- ✅ panel ⋮ menu offers dock/float/split/close/reset

![TC-038: Workspace: split a dock into resizable panes](images/tc-038.webp)

## TC-039 Workspace: float a panel as a movable, resizable window

**✅ Passed** · 2.2 s

**Steps**

1. Drag a panel out
2. Move and resize its window

**Checked results**

- ✅ SFTP floats as its own window
- ✅ window moved by dragging its title bar
- ✅ window resized from its corner
- ✅ floating SFTP still lists remote files

![TC-039: Workspace: float a panel as a movable, resizable window](images/tc-039.webp)

## TC-040 Workspace: layout persists across restart + View menu

**✅ Passed** · 3.7 s

**Steps**

1. Arrange panels
2. Restart
3. Open the View menu

**Checked results**

- ✅ layout saved to ui_layout.json
- ✅ custom layout restored after restart
- ✅ floating window restored
- ✅ View menu lists panels, docks, focus and Reset view

![TC-040: Workspace: layout persists across restart + View menu](images/tc-040.webp)

## TC-041 Workspace: focus mode + Reset view (Ctrl+Shift+0)

**✅ Passed** · 1.5 s

**Steps**

1. Press Ctrl+Shift+Z twice
2. Press Ctrl+Shift+0

**Checked results**

- ✅ focus mode hides all docks
- ✅ Ctrl+Shift+0 resets to the default layout
- ✅ saved layout file removed
- ✅ default panels usable again

![TC-041: Workspace: focus mode + Reset view (Ctrl+Shift+0)](images/tc-041.webp)

## TC-042 Hot-button toolbar above the terminals

**✅ Passed** · 1.0 s

**Steps**

1. Show the hot-button toolbar
2. Use its buttons

**Checked results**

- ✅ hot-button toolbar above the terminals (>= 25 buttons)
- ✅ toolbar sits directly above the terminal area
- ✅ every hot button has a tooltip

![TC-042: Hot-button toolbar above the terminals](images/tc-042.webp)

## TC-043 Menu File: every entry

**✅ Passed** · 6.9 s

**Steps**

1. Open the File menu
2. Choose each of its entries, one after the other

**Checked results**

- ✅ File > New session
- ✅ File > Import sessions
- ✅ File > Export configuration
- ✅ File > Credential vault
- ✅ File > Session layouts
- ✅ File > Session logs
- ✅ File > Export output of terminals
- ✅ File > Settings…
- ✅ File > Quick connect puts the cursor in the box
- ✅ File > Open text file shows it in the workbench
- ✅ File > Save tab output to file
- ✅ Help > Open data and log folder

![TC-043: Menu File: every entry](images/tc-043.webp)

## TC-044 Menu Edit: every entry

**✅ Passed** · 8.6 s

**Steps**

1. Open a terminal with output
2. Choose each entry of the Edit menu

**Checked results**

- ✅ Edit > Copy
- ✅ Edit > Paste
- ✅ Edit > Select all
- ✅ Edit > Find, Find next, Find previous move the match
- ✅ Edit > Replace in copy
- ✅ Edit > Go to line
- ✅ Edit > Pass Ctrl and Alt keys to shell: Ctrl+N goes to the shell
- ✅ switched off again: Ctrl+N opens New session
- ✅ Edit > Find in all tabs
- ✅ Edit > Toggle bookmark, List bookmarks
- ✅ Edit > Copy all output
- ✅ Edit > Send Ctrl+C stops the command
- ✅ Edit > Clear scrollback

![TC-044: Menu Edit: every entry](images/tc-044.webp)

## TC-045 Menu Session: every entry

**✅ Passed** · 8.3 s

**Steps**

1. Open a session with a tunnel
2. Choose each entry of the Session menu

**Checked results**

- ✅ Session > New session
- ✅ Session > Change Settings
- ✅ Session > Tunnels
- ✅ Session > Check tunnels: the forward really works
- ✅ Session > Duplicate session
- ✅ Session > Reconnect makes a new connection
- ✅ Session > Rename tab
- ✅ Session > Tab colour offers colours
- ✅ Session > Save as session makes a new session and keeps the original
- ✅ Cancel in that question saves nothing
- ✅ Session > Open file transfer
- ✅ Session > Record macro, Stop macro recording
- ✅ Session > Start logging, Stop logging: only what ran between them
- ✅ Session > Close tab

![TC-045: Menu Session: every entry](images/tc-045.webp)

## TC-046 Menu View: every entry

**✅ Passed** · 17.6 s

**Steps**

1. Choose each entry of the View menu, twice for the ones that switch on and off

**Checked results**

- ✅ View > Toolbar: all buttons
- ✅ View > Toolbar: the slim view
- ✅ Always show host/IP is saved
- ✅ Always start in the minimal view is saved
- ✅ View > Sessions shows and hides the panel
- ✅ View > Tunnels shows and hides the panel
- ✅ View > Snippets shows and hides the panel
- ✅ View > File transfer shows and hides the panel
- ✅ View > Kubernetes shows and hides the panel
- ✅ View > Health shows and hides the panel
- ✅ View > Memory shows and hides the panel
- ✅ View > Documents shows and hides the panel
- ✅ View > Search and text buttons
- ✅ View > Button bar
- ✅ View > Command bar
- ✅ View > Format bar
- ✅ View > Grid
- ✅ View > Split vertical
- ✅ View > Split horizontal
- ✅ View > Tabs
- ✅ View > Focus terminals
- ✅ View > Reset view to default
- ✅ View > Theme lists the themes
- ✅ View > Info line: off
- ✅ View > Info line: on

![TC-046: docs](images/tc-046-docs.webp)

![TC-046: kb](images/tc-046-kb.webp)

![TC-046: kube](images/tc-046-kube.webp)

![TC-046: pulse](images/tc-046-pulse.webp)

![TC-046: sftp](images/tc-046-sftp.webp)

![TC-046: tunnels](images/tc-046-tunnels.webp)

## TC-047 Menu Tools: every entry

**✅ Passed** · 23.3 s

**Steps**

1. Choose each entry of the Tools menu

**Checked results**

- ✅ Tools > Filter lines
- ✅ Tools > Compare tabs
- ✅ Tools > Text tools
- ✅ Tools > Regex tester
- ✅ Tools > New tunnel
- ✅ Tools > Network tools
- ✅ Tools > JWT decoder
- ✅ Tools > Scripts
- ✅ Tools > My commands
- ✅ Tools > New MOP
- ✅ Tools > Check a MOP
- ✅ Tools > New cheat sheet
- ✅ Command builder
- ✅ Tools > Commands
- ✅ Tools > Last output as table or tree
- ✅ Tools > Find in all tabs
- ✅ Tools > Screenshot of this terminal
- ✅ Tools > Screenshots of all tabs
- ✅ Tools > Screenshot of the DVSynq window
- ✅ Tools > Multi-tab
- ✅ Mirror my typing explains that it needs two checked terminals

![TC-047: check a mop](images/tc-047-check-a-mop.webp)

![TC-047: compare tabs](images/tc-047-compare-tabs.webp)

![TC-047: filter lines](images/tc-047-filter-lines.webp)

![TC-047: jwt decoder](images/tc-047-jwt-decoder.webp)

![TC-047: my commands](images/tc-047-my-commands.webp)

![TC-047: network tools](images/tc-047-network-tools.webp)

![TC-047: new cheat sheet](images/tc-047-new-cheat-sheet.webp)

![TC-047: new mop](images/tc-047-new-mop.webp)

![TC-047: new tunnel](images/tc-047-new-tunnel.webp)

![TC-047: regex tester](images/tc-047-regex-tester.webp)

![TC-047: scripts](images/tc-047-scripts.webp)

![TC-047: text tools](images/tc-047-text-tools.webp)

## TC-048 Menu AI: every entry

**✅ Passed** · 4.3 s

**Steps**

1. Put an error in the terminal
2. Choose each entry of the AI menu

**Checked results**

- ✅ Tools > Brain shows or hides the panel
- ✅ AI > Explain selected output sends the terminal text
- ✅ AI > Diagnose sends the terminal text
- ✅ AI > Safe diagnosis
- ✅ AI > AI settings opens that page
- ✅ Tools > AI features turns them off
- ✅ Tools > AI features turns them on again

![TC-048: Menu AI: every entry](images/tc-048.webp)

## TC-049 Menu Window: every entry

**✅ Passed** · 10.3 s

**Steps**

1. Open two tabs
2. Choose each entry of the Window menu
3. Print
4. Switch full screen on and off

**Checked results**

- ✅ Window > Previous tab
- ✅ Window > Next tab
- ✅ Window > Grid
- ✅ Window > Split vertical
- ✅ Window > Split horizontal
- ✅ Window > Tabs
- ✅ Window > Find a tab
- ✅ Window > a tab's name goes to it
- ✅ Window > Next part of the window
- ✅ Window > Reopen closed tab
- ✅ View > Full screen
- ✅ ... and back
- ✅ Futuristic look: on
- ✅ Futuristic look: off
- ✅ Tools > Check YAML or a certificate
- ✅ Tools > Check a certificate…
- ✅ View > DevOps mode: off
- ✅ View > DevOps mode: on
- ✅ Safety questions: off
- ✅ Safety questions: on
- ✅ File > Print… prints the terminal
- ✅ Window > Close all tabs asks, then closes

![TC-049: Menu Window: every entry](images/tc-049.webp)

## TC-050 Menu Help: every entry

**✅ Passed** · 15.9 s

**Steps**

1. Choose each entry of the Help menu

**Checked results**

- ✅ Help > Help
- ✅ Help > Keyboard shortcuts
- ✅ Help > About DVSynq AI
- ✅ Help > Show the key of every button
- ✅ Help > Releases and updates opens the project page
- ✅ Help > Is there a newer version?: there is one
- ✅ its button opens the download page, nothing is downloaded
- ✅ no newer version
- ✅ GitHub cannot be reached: it says so
- ✅ About > Check the files
- ✅ About > Licences
- ✅ Help > Open data and log folder

![TC-050: about dvsynq ai](images/tc-050-about-dvsynq-ai.webp)

![TC-050: help](images/tc-050-help.webp)

![TC-050: keyboard shortcuts](images/tc-050-keyboard-shortcuts.webp)

![TC-050: licences](images/tc-050-licences.webp)

![TC-050: newer](images/tc-050-newer.webp)

## TC-051 Menus with the keyboard (Alt+letter, arrows, Enter, Escape)

**✅ Passed** · 0.4 s

**Steps**

1. Press Alt+F, the arrow keys and Enter
2. Press Alt with E, V, S, T, A, W, H
3. Press Escape

**Checked results**

- ✅ Alt+F opens File
- ✅ arrow right goes to Edit
- ✅ Enter runs the first entry
- ✅ Alt+E opens edit
- ✅ Alt+V opens view
- ✅ Alt+S opens session
- ✅ Alt+T opens tools
- ✅ Alt+H opens help
- ✅ Escape closes the menu

![TC-051: Menus with the keyboard (Alt+letter, arrows, Enter, Escape)](images/tc-051.webp)

## TC-052 Check: no action was left out

**✅ Passed** · 0.0 s

**Steps**

1. Read the list of all actions from the running app
2. Compare it with the actions used above, from a menu or from the box

**Checked results**

- ✅ all 117 actions of the running app were used, from a menu or from the box

## TC-053 Command palette (Ctrl+Shift+P)

**✅ Passed** · 1.1 s

**Steps**

1. Press Ctrl+Shift+P
2. Type part of a name
3. Press Enter

**Checked results**

- ✅ typed text went to the palette, not the shell
- ✅ palette switched the theme

![TC-053: Command palette (Ctrl+Shift+P)](images/tc-053.webp)

## TC-054 Command palette: every entry runs

**✅ Passed** · 26.0 s

**Steps**

1. Run every entry of the command palette
2. Type a theme name
3. Open a session
4. Type ? and a question

**Checked results**

- ✅ the box knows sessions, open tabs, actions, commands, documents, layouts, themes and panels
- ✅ the entry turns AI off
- ✅ 267 entries run without an error
- ✅ typing 'nord window' and Enter
- ✅ typing 'dvsynq brand window' and Enter
- ✅ a session opens from the palette
- ✅ '?' asks the AI

![TC-054: Command palette: every entry runs](images/tc-054.webp)

## TC-055 Searchable keyboard guide

**✅ Passed** · 0.5 s

**Steps**

1. Press Ctrl+/
2. Type in the filter

**Checked results**

- ✅ keyboard guide lists Windows shortcuts

![TC-055: Searchable keyboard guide](images/tc-055.webp)

## TC-056 Keyboard shortcuts: every one in the shortcut list

**✅ Passed** · 31.0 s

**Steps**

1. Open two tabs
2. Press every shortcut of the shortcut list and check its effect

**Checked results**

- ✅ Control+n: new session
- ✅ Control+,: settings
- ✅ Control+/: shortcut list
- ✅ F1: help
- ✅ Control+Shift+L: filter lines
- ✅ Control+Shift+K: compare tabs
- ✅ Control+Shift+Y: text workbench
- ✅ Control+Shift+O: change settings
- ✅ Control+Shift+U: check tunnels
- ✅ Control+Shift+I: import
- ✅ Control+Shift+X: export
- ✅ Control+h: replace in copy
- ✅ Control+g: go to line
- ✅ Ctrl+T: the box at the top
- ✅ Ctrl+F: find
- ✅ Ctrl+Shift+H: find in all tabs
- ✅ Control+Tab: changes the tab
- ✅ Control+Shift+Tab: changes the tab
- ✅ Control+PageUp: changes the tab
- ✅ Control+PageDown: changes the tab
- ✅ Alt+1: changes the tab
- ✅ Control+9: changes the tab
- ✅ Control+1: changes the tab
- ✅ Alt+2: changes the tab
- ✅ Ctrl+Shift+Space: find a terminal
- ✅ Ctrl++, Ctrl+-, Ctrl+0: zoom
- ✅ Ctrl+Shift+G: grid on and off
- ✅ Ctrl+Shift+Z: focus terminals on and off
- ✅ Ctrl+Shift+B: multi-tab mode on and off
- ✅ Control+Shift+A: shows or hides agent
- ✅ Control+Shift+8: shows or hides sftp
- ✅ Ctrl+F1: full or minimal look
- ✅ Ctrl+F2: bookmark
- ✅ Ctrl+S: save the output
- ✅ Ctrl+A: select all
- ✅ Ctrl+C with a selection copies
- ✅ Ctrl+V: paste
- ✅ Shift+Insert: paste
- ✅ Ctrl+C without a selection stops the command
- ✅ Ctrl+Shift+J: screenshot
- ✅ Ctrl+Shift+D: duplicate
- ✅ Ctrl+W: close
- ✅ Ctrl+F4: close

![TC-056: Keyboard shortcuts: every one in the shortcut list](images/tc-056.webp)

## TC-057 Panel menu: dock, split, float, close, reset

**✅ Passed** · 1.9 s

**Steps**

1. Right-click a panel
2. Choose each entry: dock, add as tab, split, float, close, reset

**Checked results**

- ✅ Dock left (new pane)
- ✅ Dock right (new pane)
- ✅ Dock bottom (new pane)
- ✅ Add as tab on the left
- ✅ Add as tab on the right
- ✅ Split into its own pane
- ✅ Float as window
- ✅ Close panel
- ✅ Reset view

![TC-057: Panel menu: dock, split, float, close, reset](images/tc-057.webp)

## TC-058 Quick-access toolbar: every button and the search results buttons

**✅ Passed** · 7.1 s

**Steps**

1. Show the toolbar
2. Press every button
3. Press every button of the search results

**Checked results**

- ✅ ↑ and ↓ move through the matches
- ✅ Find all in the active tab lists the matches
- ✅ Collapse all
- ✅ Expand all
- ✅ Copy the results
- ✅ Save the results
- ✅ Clear the results
- ✅ two bookmarks
- ✅ Clear all bookmarks
- ✅ A+ and A−
- ✅ button net opens its window
- ✅ button jwt opens its window
- ✅ button new opens its window
- ✅ button regex opens its window
- ✅ button text opens its window
- ✅ Duplicate
- ✅ Close
- ✅ Reconnect
- ✅ Clear the scrollback
- ✅ Hide this toolbar

![TC-058: Quick-access toolbar: every button and the search results buttons](images/tc-058.webp)

## TC-059 The window loses its connection to DVSynq

**✅ Passed** · 1.9 s

**Steps**

1. Cut the link between the window and DVSynq while typing in all tabs
2. Wait
3. Type again
4. Paste

**Checked results**

- ✅ when the window loses its link, typing in all tabs stops at once
- ✅ the link comes back by itself with the terminals
- ✅ a paste event reaches the shell

![TC-059: The window loses its connection to DVSynq](images/tc-059.webp)
