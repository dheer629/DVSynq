# Screenshots and exports in every type

[Test report](README.md) · 6 test cases

## TC-063 Screenshots: 5 kinds x PNG, PDF, clipboard, chat

**✅ Passed** · 116.0 s

**Steps**

1. Take this terminal, earlier output, all tabs, checked tabs and the window
2. Save each as PNG and PDF, copy it, attach it
3. Open each file and read its text

**Checked results**

- ✅ tab: PNG, 1 file(s), read back
- ✅ tab: PDF with one page per picture, read back
- ✅ tab: the picture is really on the clipboard
- ✅ tab: attached to the chat, not sent
- ✅ earlier: PNG, 1 file(s), read back
- ✅ earlier: PDF with one page per picture, read back
- ✅ earlier: the picture is really on the clipboard
- ✅ earlier: attached to the chat, not sent
- ✅ all: PNG, 3 file(s), read back
- ✅ all: PDF with one page per picture, read back
- ✅ all: Copy asks for one picture
- ✅ all: attached to the chat, not sent
- ✅ checked: PNG, 2 file(s), read back
- ✅ checked: PDF with one page per picture, read back
- ✅ checked: Copy asks for one picture
- ✅ checked: attached to the chat, not sent
- ✅ window: PNG, 1 file(s), read back
- ✅ window: PDF with one page per picture, read back
- ✅ window: the picture is really on the clipboard
- ✅ window: attached to the chat, not sent

![TC-063: gallery](images/tc-063-gallery.webp)

## TC-064 Screenshot options: name, hidden addresses, light and dark

**✅ Passed** · 27.7 s

**Steps**

1. Switch name and hidden addresses on and off
2. Take pictures in a light and a dark theme

**Checked results**

- ✅ name and time on, addresses hidden
- ✅ name and time on, addresses visible
- ✅ name and time off, addresses hidden
- ✅ name and time off, addresses visible
- ✅ theme windows-light: the picture has its colours and is readable
- ✅ theme dvsynq: the picture has its colours and is readable

![TC-064: Screenshot options: name, hidden addresses, light and dark](images/tc-064.webp)

## TC-065 Terminal output: 48 combinations and every place

**✅ Passed** · 10.7 s

**Steps**

1. Export with each combination of amount, files, type, heading and hidden addresses
2. Save to a file, a folder, a log file and the clipboard
3. Try wrong paths

**Checked results**

- ✅ 48 combinations of amount, files, type, heading and hidden addresses
- ✅ to a file I choose
- ✅ to a folder I choose, one file each
- ✅ to the end of a UTF-16 log file, in the same encoding
- ✅ to the clipboard
- ✅ Ctrl+S: output of this tab
- ✅ a wrong place is explained: full path
- ✅ a wrong place is explained: not written
- ✅ a wrong place is explained: does not exist

![TC-065: dialog](images/tc-065-dialog.webp)

## TC-066 Chats: 4 choices x 5 types, 5 sections, ZIP, clipboard

**✅ Passed** · 11.1 s

**Steps**

1. Export one question, this chat, chosen chats and all chats as HTML, Markdown, log, text and JSON
2. Export each section alone
3. Export as ZIP
4. Copy

**Checked results**

- ✅ 4 choices of chats x 5 types: the right chats, and each file opens as its type
- ✅ 5 sections x 5 types: only the chosen section is in the file
- ✅ ZIP with one file per chat, 5 types
- ✅ copied to the clipboard

![TC-066: dialog](images/tc-066-dialog.webp)

## TC-067 Configuration: all parts, each part, passphrase, JSON, OpenSSH

**✅ Passed** · 3.5 s

**Steps**

1. Export everything and each part alone
2. Export with a passphrase and import on another PC
3. Export as JSON and OpenSSH config
4. Let ssh read it

**Checked results**

- ✅ everything: a JSON file without any password
- ✅ each of the 7 parts alone
- ✅ with a passphrase: encrypted in the file, complete on another PC
- ✅ sessions only, JSON
- ✅ OpenSSH config: ssh itself reads host, user, forward and proxy

![TC-067: Configuration: all parts, each part, passphrase, JSON, OpenSSH](images/tc-067.webp)

## TC-068 Documents and texts: MOP, cheat sheet, encodings

**✅ Passed** · 2.0 s

**Steps**

1. Create a procedure in 6 types and a cheat sheet in 4
2. Save a text in each encoding

**Checked results**

- ✅ procedure in 6 types (txt, pdf, html, md, sh, ps1): title and commands unchanged
- ✅ cheat sheet in 4 types, commands unchanged
- ✅ text workbench: 4 encodings and line ends, byte for byte

![TC-068: mop types](images/tc-068-mop-types.webp)
