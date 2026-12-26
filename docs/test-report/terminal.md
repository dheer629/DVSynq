# Terminal

[Test report](README.md) · 31 test cases

## TC-113 Two real SSH tabs with output

**✅ Passed** · 3.7 s

**Steps**

1. Open two sessions
2. Print sample output

**Checked results**

- ✅ ALPHA-gw: real SSH tab connected with sample output
- ✅ BRAVO-gw: real SSH tab connected with sample output
- ✅ format bar is visible above the terminal

![TC-113: Two real SSH tabs with output](images/tc-113.webp)

## TC-114 Keyword highlighting on a real log

**✅ Passed** · 0.3 s

**Steps**

1. Print a real log
2. Look at errors, warnings and addresses

**Checked results**

- ✅ ERROR highlighted red (SecureCRT keyword rules)
- ✅ WARN highlighted yellow

![TC-114: Keyword highlighting on a real log](images/tc-114.webp)

## TC-115 Terminal fits above the command bar (no hidden last line)

**✅ Passed** · 3.3 s

**Steps**

1. Open the bars at the bottom
2. Look at the last line

**Checked results**

- ✅ 1600x940: last terminal row is above the command bar and the view is on the newest line
- ✅ 1366x768: last terminal row is above the command bar and the view is on the newest line
- ✅ 1920x1050: last terminal row is above the command bar and the view is on the newest line
- ✅ scrollback defaults to 100,000 lines

![TC-115: Terminal fits above the command bar (no hidden last line)](images/tc-115.webp)

## TC-116 Active tab stands out; background output is flagged

**✅ Passed** · 1.6 s

**Steps**

1. Open several tabs
2. Let a background tab print text

**Checked results**

- ✅ current tab has a distinct surface, explicit label and 7:1 text contrast
- ✅ window title names the session you are in
- ✅ background tab with new output gets the activity marker
- ✅ the marker clears when you switch to it

![TC-116: Active tab stands out; background output is flagged](images/tc-116.webp)

## TC-117 Tab menu: every entry

**✅ Passed** · 10.3 s

**Steps**

1. Right-click a tab
2. Use every entry

**Checked results**

- ✅ Tab menu > Change Settings
- ✅ Tab menu > Tunnels / port forwarding
- ✅ Tab menu > Check tunnels
- ✅ Tab menu > Export output
- ✅ Tab menu > Rename
- ✅ Tab menu > Record macro
- ✅ Tab menu > Stop macro recording
- ✅ Tab menu > Start logging
- ✅ Tab menu > Screenshot
- ✅ Tab menu > Open SFTP
- ✅ Tab menu > Ask AI
- ✅ Tab menu > Duplicate
- ✅ Tab menu > Reconnect
- ✅ Tab menu > Close others
- ✅ Tab menu > Close

![TC-117: Tab menu: every entry](images/tc-117.webp)

## TC-118 Terminal menu: every entry, right-click paste

**✅ Passed** · 7.4 s

**Steps**

1. Right-click in the terminal
2. Use every entry
3. Test right-click paste and Shift+right-click

**Checked results**

- ✅ Terminal menu > Select all
- ✅ Terminal menu > Copy
- ✅ Terminal menu > Paste
- ✅ Terminal menu > Find
- ✅ Terminal menu > Replace in copy
- ✅ Terminal menu > Change Settings
- ✅ Terminal menu > Send Ctrl+C
- ✅ Terminal menu > Explain selection with AI
- ✅ Terminal menu > Clear scrollback
- ✅ this session's 'right button pastes' setting
- ✅ Shift + right-click opens the menu instead

![TC-118: Terminal menu: every entry, right-click paste](images/tc-118.webp)

## TC-119 Tab colours: every tab its own colour (tab, terminal frame, status bar) + Alt+number

**✅ Passed** · 1.6 s

**Steps**

1. Open several tabs
2. Compare tab, frame and status bar
3. Press Alt+number

**Checked results**

- ✅ 5 open tabs, every one with its own colour
- ✅ the tab bar shows each tab's colour
- ✅ the active terminal is framed in its tab colour
- ✅ status bar shows the active tab's colour chip
- ✅ Alt+2 switches to the second tab

![TC-119: Tab colours: every tab its own colour (tab, terminal frame, status bar) + Alt+number](images/tc-119.webp)

## TC-120 Tab colours: colour picker, Auto, and 'one colour per site folder' mode

**✅ Passed** · 1.2 s

**Steps**

1. Choose a colour, Auto, and one colour per folder

**Checked results**

- ✅ picked colour applied to the tab
- ✅ 'Auto' picks a colour no other open tab uses
- ✅ 'one colour per site folder' mode: same folder -> same colour

![TC-120: Tab colours: colour picker, Auto, and 'one colour per site folder' mode](images/tc-120.webp)

## TC-121 Views: grid, split vertical, split horizontal

**✅ Passed** · 2.1 s

**Steps**

1. Open several tabs
2. Choose grid, split vertical and split horizontal

**Checked results**

- ✅ grid view
- ✅ split-v view
- ✅ split-v switches in place
- ✅ split-h view
- ✅ split-h switches in place
- ✅ one current terminal

![TC-121: Views: grid, split vertical, split horizontal](images/tc-121.webp)

## TC-122 Switch terminal with Ctrl+Shift+Space

**✅ Passed** · 0.8 s

**Steps**

1. Press Ctrl+Shift+Space
2. Type part of a name

**Checked results**

- ✅ Ctrl+Shift+Space opens the switcher and filters by name
- ✅ choosing it makes BRAVO the current terminal

![TC-122: Switch terminal with Ctrl+Shift+Space](images/tc-122.webp)

## TC-123 Terminal typography, page view and local spelling

**✅ Passed** · 1.6 s

**Steps**

1. Change font and spacing
2. Open the page view
3. Type a misspelt word

**Checked results**

- ✅ Spelling leaves flags intact
- ✅ Zoom and emphasis
- ✅ Formatting retains earlier output and updates the terminal
- ✅ Read-only page
- ✅ Page typography follows through to live output
- ✅ Session font restored

![TC-123: Terminal typography, page view and local spelling](images/tc-123.webp)

## TC-124 Format bar: − / + / size box / Ctrl± / Ctrl+wheel / Reset

**✅ Passed** · 2.6 s

**Steps**

1. Use −, +, the size box, Ctrl with + and −, Ctrl+wheel and Reset

**Checked results**

- ✅ + twice: 14 -> 16 px on the active tab
- ✅ zoom applies to every open tab (All tabs)
- ✅ size field shows the new size
- ✅ − shrinks by 1 px
- ✅ typing 20 in the size box sets 20 px
- ✅ Ctrl + zooms in from the keyboard
- ✅ Ctrl − zooms out from the keyboard
- ✅ Ctrl + mouse wheel zooms
- ✅ zoomed terminal still ends above the command bar
- ✅ Reset restores the session size

![TC-124: Format bar: − / + / size box / Ctrl± / Ctrl+wheel / Reset](images/tc-124.webp)

## TC-125 Format bar: bold, italic, underline, strike, fonts, spacing, colours, Save default

**✅ Passed** · 6.8 s

**Steps**

1. Use bold, italic, underline, strike, fonts, spacing and colours
2. Choose Save default

**Checked results**

- ✅ B makes the terminal text bold
- ✅ B button shows pressed
- ✅ I renders the text in italics
- ✅ U and S add underline and strikethrough
- ✅ font choice applies to the other tab too
- ✅ sans-serif fonts are offered for the terminal
- ✅ Format ▾ opens spacing and colour options
- ✅ line spacing 1.5×
- ✅ tracking +2 px
- ✅ colour scheme changes the terminal colours
- ✅ custom background colour applied
- ✅ Save default stores the formatting for future launches
- ✅ after reloading the window the saved formatting is back
- ✅ Reset clears emphasis on all tabs

![TC-125: Format bar: bold, italic, underline, strike, fonts, spacing, colours, Save default](images/tc-125.webp)

## TC-126 Page view: snapshot with reading fonts and formatting

**✅ Passed** · 2.1 s

**Steps**

1. Open the page view
2. Change its font
3. Look at the formatted copy

**Checked results**

- ✅ Page view shows the terminal's real output
- ✅ Page view uses a reading font (Georgia, Word-style)
- ✅ Page view bold
- ✅ Page view zoom follows the terminal
- ✅ closing Page view returns to the live terminal
- ✅ Page view never wrote anything to the shell

![TC-126: Page view: snapshot with reading fonts and formatting](images/tc-126.webp)

## TC-127 Windows search shortcuts in a terminal and scratch copy

**✅ Passed** · 1.8 s

**Steps**

1. Press Ctrl+F, F3, Ctrl+H and Ctrl+G in a terminal

**Checked results**

- ✅ Find all reveals a hidden toolbar
- ✅ F3 selects text in the terminal
- ✅ Replace all edits only the copy
- ✅ Undo restores the copy

![TC-127: Windows search shortcuts in a terminal and scratch copy](images/tc-127.webp)

## TC-128 Find in scrollback (Ctrl+Shift+F)

**✅ Passed** · 0.4 s

**Steps**

1. Press Ctrl+Shift+F
2. Search a word from earlier output

**Checked results**

- ✅ find box opened

![TC-128: Find in scrollback (Ctrl+Shift+F)](images/tc-128.webp)

## TC-129 Find and Replace in editable text

**✅ Passed** · 1.1 s

**Steps**

1. Open an editor
2. Find and replace words

**Checked results**

- ✅ Ctrl+H Replace all changes every match in the editor
- ✅ the terminal's own output was not changed

![TC-129: Find and Replace in editable text](images/tc-129.webp)

## TC-130 Find in all tabs -> Search results panel (Notepad++ style)

**✅ Passed** · 1.9 s

**Steps**

1. Press Ctrl+Shift+H
2. Type a word
3. Click a hit

**Checked results**

- ✅ Ctrl+Shift+H focuses Find in all tabs
- ✅ Find all searches every tab (results grouped by tab)
- ✅ Search results panel opens docked at the bottom
- ✅ clicking a result jumps to the tab and selects the match
- ✅ F4 moves to the next result
- ✅ previous searches kept (collapsible history)

![TC-130: Find in all tabs -> Search results panel (Notepad++ style)](images/tc-130.webp)

## TC-131 Mark all + bookmarks (Ctrl+F2 / F2)

**✅ Passed** · 1.1 s

**Steps**

1. Mark all matches
2. Set bookmarks with Ctrl+F2
3. Jump with F2

**Checked results**

- ✅ Mark all highlights matches
- ✅ bookmark added on a line
- ✅ next-bookmark scrolls to it
- ✅ bookmarks listed in the results panel
- ✅ Clear marks

![TC-131: Mark all + bookmarks (Ctrl+F2 / F2)](images/tc-131.webp)

## TC-132 Filter lines (grep the output, invert, context)

**✅ Passed** · 1.3 s

**Steps**

1. Press Ctrl+Shift+L
2. Filter, invert, add context lines

**Checked results**

- ✅ Filter lines keeps only matching lines
- ✅ invert (grep -v) works
- ✅ context lines (±N)

![TC-132: Filter lines (grep the output, invert, context)](images/tc-132.webp)

## TC-133 Compare two tabs side by side

**✅ Passed** · 0.8 s

**Steps**

1. Press Ctrl+Shift+K
2. Choose two tabs

**Checked results**

- ✅ compare two tabs shows added/removed lines
- ✅ side-by-side diff rows coloured
- ✅ unified diff available

![TC-133: Compare two tabs side by side](images/tc-133.webp)

## TC-134 Regex tester + save / copy output

**✅ Passed** · 1.2 s

**Steps**

1. Open the regex tester
2. Type a pattern
3. Save and copy the output

**Checked results**

- ✅ regex tester highlights matches + groups
- ✅ grep command generated
- ✅ Save output downloads the tab text
- ✅ Copy output to clipboard
- ✅ ⋯ menu lists more tools

![TC-134: Regex tester + save / copy output](images/tc-134.webp)

## TC-135 Session logging + log viewer

**✅ Passed** · 0.2 s

**Steps**

1. Connect a session with logging
2. Open the log

**Checked results**

- ✅ session log file is being written
- ✅ log has timestamped lines with real output
- ✅ log viewer lists it

![TC-135: Session logging + log viewer](images/tc-135.webp)

## TC-136 Session logs: open, analyze, folder

**✅ Passed** · 1.2 s

**Steps**

1. Choose File > Session logs
2. Open one
3. Choose Analyze
4. Open the folder

**Checked results**

- ✅ a session log opens
- ✅ Analyze sends its name to the AI
- ✅ Open folder

![TC-136: Session logs: open, analyze, folder](images/tc-136.webp)

## TC-137 Screenshot of the current terminal

**✅ Passed** · 4.4 s

**Steps**

1. Press Ctrl+Shift+J
2. Save the picture
3. Read the saved file with OCR

**Checked results**

- ✅ Ctrl+Shift+J takes the current terminal and opens the gallery
- ✅ the picture has the terminal's text, name and address
- ✅ only the visible part: line 5 scrolled away

![TC-137: Screenshot of the current terminal](images/tc-137.webp)

## TC-138 Hide addresses, black out a part

**✅ Passed** · 4.2 s

**Steps**

1. Tick Hide addresses
2. Black out a part
3. Save
4. Read the file with OCR

**Checked results**

- ✅ IP address and user@host are gone, the rest stays
- ✅ blacked-out part is really black in the file

![TC-138: Hide addresses, black out a part](images/tc-138.webp)

## TC-139 Screenshots of all tabs: PNG, PDF, attach

**✅ Passed** · 7.5 s

**Steps**

1. Take all tabs
2. Save as PNG and PDF
3. Attach to the chat

**Checked results**

- ✅ camera menu: this terminal, earlier output, all tabs, window
- ✅ one picture per tab, without switching tabs
- ✅ both are saved
- ✅ the background tab's own text is in its picture
- ✅ terminal colours are kept (red background)
- ✅ one PDF with a page per tab
- ✅ Attach to Brain puts them in the message box, not sent

![TC-139: Screenshots of all tabs: PNG, PDF, attach](images/tc-139.webp)

## TC-140 Terminal with earlier output, copy

**✅ Passed** · 0.2 s

**Steps**

1. Take the terminal with its earlier output
2. Copy it

**Checked results**

- ✅ earlier output is in the picture (80 lines and more)
- ✅ Copy puts a picture on the clipboard

![TC-140: Terminal with earlier output, copy](images/tc-140.webp)

## TC-141 Terminal output: one file, separate files

**✅ Passed** · 0.4 s

**Steps**

1. Choose File > Export output
2. Save one file, then one file per terminal

**Checked results**

- ✅ every open terminal is listed and chosen
- ✅ all terminals in one .log, each with a heading
- ✅ earlier output is included (line 1 of 80)
- ✅ separate files ask for a folder
- ✅ one file per terminal, each with its own output
- ✅ addresses hidden

![TC-141: Terminal output: one file, separate files](images/tc-141.webp)

## TC-142 Add to a log file, choose a file, copy

**✅ Passed** · 0.9 s

**Steps**

1. Add output to a log file
2. Choose another file
3. Copy to the clipboard

**Checked results**

- ✅ added to the end of a log file, only the current terminal, only the last lines
- ✅ the last log file is offered again
- ✅ the chat follows as plain text
- ✅ a file of my choice, replaced after a question, format from its name
- ✅ whole chat on the clipboard
- ✅ output of all terminals on the clipboard

![TC-142: Add to a log file, choose a file, copy](images/tc-142.webp)

## TC-143 Filter, compare, text and colour windows: every button

**✅ Passed** · 5.6 s

**Steps**

1. Press every button of the filter, compare, text and colour windows

**Checked results**

- ✅ Filter lines: remove duplicates
- ✅ Filter lines: Copy
- ✅ Filter lines: Save
- ✅ Filter lines: Show as search results
- ✅ Filter lines: Open in Text workbench
- ✅ Text workbench: Copy output
- ✅ Text workbench: from the clipboard
- ✅ Text workbench: from the selection
- ✅ Text workbench: Send to terminal asks first, then types
- ✅ Text workbench: Ask AI
- ✅ Compare: Copy diff
- ✅ Compare: Save
- ✅ Tab colour: own colour
- ✅ Tab colour: none
- ✅ Tab colour: automatic

![TC-143: Filter, compare, text and colour windows: every button](images/tc-143.webp)
