# Knowledge base and history

[Test report](README.md) · 29 test cases

## TC-254 Knowledge base panel

**✅ Passed** · 1.8 s

**Steps**

1. Open the Memory panel

**Checked results**

- ✅ KB panel open with built-in guide indexed
- ✅ upload takes multiple files of any type (PDF/Office/images/any Notepad++ text file); the server decides

![TC-254: Knowledge base panel](images/tc-254.webp)

## TC-255 Upload real runbooks in 6 formats + a scanned PDF

**✅ Passed** · 5.7 s

**Steps**

1. Upload runbooks in six formats and a scanned PDF

**Checked results**

- ✅ ALPHA_k8s1_operations_runbook.pdf: indexed (6 passages), original kept
- ✅ CHARLIE_ShopDB_failover_MOP.docx: indexed (4 passages), original kept
- ✅ PROD_port_matrix.xlsx: indexed (1 passages), original kept
- ✅ PROD_architecture_overview.pptx: indexed (2 passages), original kept
- ✅ scanned_handover_notes.pdf: image-only PDF read by local OCR and indexed
- ✅ delta_standby_site_notes.md: indexed (3 passages), original kept
- ✅ node_housekeeping.log.txt: indexed (80 passages), original kept
- ✅ document list shows types, passage counts and the OCR badge for the scanned PDF

![TC-255: Upload real runbooks in 6 formats + a scanned PDF](images/tc-255.webp)

## TC-256 Golden question set: retrieval quality (hit@1 / hit@3)

**✅ Passed** · 7.4 s

**Steps**

1. Ask ten questions with known answers
2. Count the right first and top-three results

**Checked results**

- ✅ 'how do I recover shop-files crashloopbackoff on alpha' -> ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt)
- ✅ 'patroni shopdb failover candidate command' -> CHARLIE_ShopDB_failover_MOP.docx (rank 0, answer text in excerpt)
- ✅ 'which port does shop-login keycloak admin use' -> PROD_port_matrix.xlsx (rank 0, answer text in excerpt)
- ✅ 'WEB STORE to PROD data flow order sync ingest' -> PROD_architecture_overview.pptx (rank 0, answer text in excerpt)
- ✅ 'certificate expiry renew ingress tls secret' -> ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt)
- ✅ 'delta standby site stopped flows expected' -> delta_standby_site_notes.md (rank 0, answer text in excerpt)
- ✅ 'disk pressure evicted pods housekeeping var log' -> node_housekeeping.log.txt (rank 1, answer text in excerpt)
- ✅ 'rollback helm release shop' -> CHARLIE_ShopDB_failover_MOP.docx (rank 0, answer text in excerpt)
- ✅ 'oidc login token expired kubelogin' -> ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt)
- ✅ 'who owns tunnel jump host bravo bastion port' -> PROD_port_matrix.xlsx (rank 0, answer text in excerpt)
- ✅ hit@3 = 10/10 (required 100%)
- ✅ hit@1 = 9/10 (required >= 80%)
- ✅ matched words highlighted in excerpts

![TC-256: Golden question set: retrieval quality (hit@1 / hit@3)](images/tc-256.webp)

## TC-257 Citations: open the document at the cited line + original file

**✅ Passed** · 1.3 s

**Steps**

1. Click a citation
2. Open the original file

**Checked results**

- ✅ citation opens the PDF text at the cited line (highlighted)
- ✅ page marker visible for PDF citations
- ✅ 'Open original .pdf' serves the uploaded PDF unchanged

![TC-257: Citations: open the document at the cited line + original file](images/tc-257.webp)

## TC-258 Documents: corner cases

**✅ Passed** · 8.5 s

**Steps**

1. Upload Word, Excel, Hindi, a private key, a damaged PDF and a web page
2. Search and open a hit
3. Look at what Brain would get
4. Save two articles with the same title

**Checked results**

- ✅ Word: the section and the whole row of the table are found
- ✅ Excel: a row far down, with the name of the sheet and its columns
- ✅ a question in Hindi finds the page in Hindi
- ✅ draining nodes finds drain ... node
- ✅ a Markdown page opens at the cited line, marked
- ✅ Brain gets neither the private key nor the password in the table
- ✅ a damaged file says so in the list
- ✅ a web page among the documents is never run
- ✅ the original of a page in Hindi can be downloaded
- ✅ two articles with one title are both kept

![TC-258: Documents: corner cases](images/tc-258.webp)

## TC-259 Live folder sync: drop, edit, delete

**✅ Passed** · 6.3 s

**Steps**

1. Put a file in the knowledge folder
2. Change it
3. Delete it

**Checked results**

- ✅ file dropped into the KB folder is searchable without restart
- ✅ edited file re-indexed automatically
- ✅ Delete in the UI removes it from disk and the index

![TC-259: Live folder sync: drop, edit, delete](images/tc-259.webp)

## TC-260 Security: traversal, file-name sanitising, unsupported types

**✅ Passed** · 0.0 s

**Steps**

1. Upload files with bad names and types
2. Ask for a path outside the folder

**Checked results**

- ✅ path traversal / absolute paths / cache refused (404)
- ✅ upload file name sanitised into the KB folder
- ✅ unsupported type rejected with a clear message

![TC-260: Security: traversal, file-name sanitising, unsupported types](images/tc-260.webp)

## TC-261 Agent RAG answer with citation (OpenRouter / OpenAI protocol)

**✅ Passed** · 2.0 s

**Steps**

1. Ask Brain a question that a runbook answers
2. Click the source in the answer

**Checked results**

- ✅ Ask the agent: run finished
- ✅ answer quotes the literal command from the DOCX MOP
- ✅ answer cites the source passage [doc:line]
- ✅ the source in the answer can be clicked
- ✅ ... and opens the document at that line
- ✅ agent used kb_search then kb_read (line range)

![TC-261: Agent RAG answer with citation (OpenRouter / OpenAI protocol)](images/tc-261.webp)

## TC-262 Agent RAG from the compressed PDF (Anthropic protocol)

**✅ Passed** · 1.5 s

**Steps**

1. Ask about a compressed PDF with another AI protocol

**Checked results**

- ✅ Anthropic protocol run finished
- ✅ answer quotes the PDF command and cites the page

![TC-262: Agent RAG from the compressed PDF (Anthropic protocol)](images/tc-262.webp)

## TC-263 Agent RAG: question not covered by the KB

**✅ Passed** · 1.5 s

**Steps**

1. Ask something that no document covers

**Checked results**

- ✅ no matching passage -> agent says it is not in the KB (no invented runbook)

![TC-263: Agent RAG: question not covered by the KB](images/tc-263.webp)

## TC-264 Learned fixes join the RAG index

**✅ Passed** · 1.1 s

**Steps**

1. Save a fix
2. Search for it

**Checked results**

- ✅ agent-learned fix is searchable and ranked first (learned boost)

![TC-264: Learned fixes join the RAG index](images/tc-264.webp)

## TC-265 User cheat sheets are filed in the RAG folder automatically

**✅ Passed** · 4.5 s

**Steps**

1. Create a cheat sheet
2. Search for it

**Checked results**

- ✅ New cheat sheet dialog: 'also save to the local RAG folder' is ticked by default
- ✅ cheat sheet saved in Documents (md, html, pdf)
- ✅ Markdown copy filed in the RAG folder kb\Cheatsheets
- ✅ HTML cheat sheet shows sections and commands
- ✅ Memory search finds the cheat sheet first
- ✅ Brain's create_cheatsheet files it in the RAG folder and returns its Memory id
- ✅ the Brain-made cheat sheet is searchable right away

![TC-265: User cheat sheets are filed in the RAG folder automatically](images/tc-265.webp)

## TC-266 Persistence across restart (extraction cache reused)

**✅ Passed** · 0.08 s

**Steps**

1. Restart
2. Search again

**Checked results**

- ✅ all uploaded documents still indexed after restart
- ✅ restart re-index 75 ms using cached PDF/Office text
- ✅ same answer after restart

![TC-266: Persistence across restart (extraction cache reused)](images/tc-266.webp)

## TC-267 Scale: 300 runbooks (3.4 MB, 5651 passages)

**✅ Passed** · 1.73 s

**Steps**

1. Add 300 runbooks
2. Measure the search time

**Checked results**

- ✅ full index built in 1.7 s
- ✅ median search 6 ms
- ✅ needle-in-haystack: 20/20 unique markers found at rank 1

![TC-267: Scale: 300 runbooks (3.4 MB, 5651 passages)](images/tc-267.webp)

## TC-268 Knowledge base search + article

**✅ Passed** · 0.5 s

**Steps**

1. Type a word in the Memory panel
2. Open an article

**Checked results**

- ✅ offline knowledge base finds the tunnel guide

![TC-268: Knowledge base search + article](images/tc-268.webp)

## TC-269 A new MOP is searchable in Memory (automatic RAG folder)

**✅ Passed** · 0.1 s

**Steps**

1. Create a MOP
2. Search for it in Memory

**Checked results**

- ✅ Memory finds the new MOP at once, no upload needed

![TC-269: A new MOP is searchable in Memory (automatic RAG folder)](images/tc-269.webp)

## TC-270 Upload 26 Notepad++ files at once (KB panel)

**✅ Passed** · 3.7 s

**Steps**

1. Upload 26 text files at once

**Checked results**

- ✅ upload picker accepts any file (hosts, *.bak, *.log.1 have no/odd extensions)
- ✅ all 22 Notepad++ files indexed (22/22)
- ✅ summary toast instead of 26 toasts

![TC-270: Upload 26 Notepad++ files at once (KB panel)](images/tc-270.webp)

## TC-271 Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM

**✅ Passed** · 1.8 s

**Steps**

1. Upload files in every encoding of Notepad++
2. Search their text

**Checked results**

- ✅ npp_utf8.txt: found by search and decoded correctly ('€1200')
- ✅ npp_utf8_bom.txt: found by search and decoded correctly ('“approval”')
- ✅ npp_ansi_cp1252.txt: found by search and decoded correctly ('€1200 — owner’s “approval”')
- ✅ npp_ucs2_le_bom.txt: found by search and decoded correctly ('€1200')
- ✅ npp_ucs2_be_bom.txt: found by search and decoded correctly ('€1200')
- ✅ npp_utf16le_nobom.txt: found by search and decoded correctly ('€1200')
- ✅ ANSI file shows € — ’ “ ” correctly in the viewer

![TC-271: Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM](images/tc-271.webp)

## TC-272 Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed

**✅ Passed** · 1.4 s

**Steps**

1. Upload files with Windows, Unix, old Mac and mixed line ends

**Checked results**

- ✅ eol_windows_crlf.txt: searchable, split into 4 lines
- ✅ eol_unix_lf.txt: searchable, split into 4 lines
- ✅ eol_old_mac_cr.txt: searchable, split into 4 lines
- ✅ eol_mixed.txt: searchable, split into 4 lines
- ✅ old-Mac CR-only file shows as separate numbered lines

![TC-272: Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed](images/tc-272.webp)

## TC-273 Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts

**✅ Passed** · 1.9 s

**Steps**

1. Upload files with odd or no extensions

**Checked results**

- ✅ sshd_config.bak: indexed and found
- ✅ hosts: indexed and found
- ✅ server.cfg: indexed and found
- ✅ nginx.conf: indexed and found
- ✅ app.log.1: indexed and found
- ✅ job.out: indexed and found
- ✅ readme.nfo: indexed and found
- ✅ notes.text: indexed and found
- ✅ kube.config: indexed and found

![TC-273: Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts](images/tc-273.webp)

## TC-274 Content corner cases: Hindi/emoji, tabs, 5 MB single line

**✅ Passed** · 0.7 s

**Steps**

1. Upload Hindi, emoji, tabs and a line of 5 MB

**Checked results**

- ✅ Hindi + emoji text searchable
- ✅ tab-separated file indexed
- ✅ 5 MB single-line minified JSON: needle found in 6 ms, cited as line 1

![TC-274: Content corner cases: Hindi/emoji, tabs, 5 MB single line](images/tc-274.webp)

## TC-275 Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload

**✅ Passed** · 2.5 s

**Steps**

1. Upload empty, renamed binary and duplicate files

**Checked results**

- ✅ empty file flagged 'empty file' (not a silent 0-passage doc)
- ✅ whitespace-only file flagged
- ✅ renamed binary (.exe as .txt) rejected, not indexed as garbage
- ✅ upload API explains the rejection
- ✅ log with NUL bytes indexed (NULs stripped)
- ✅ uploading the same file again replaces it (no duplicate)

![TC-275: Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload](images/tc-275.webp)

## TC-276 Drop a Notepad++ file (UTF-16, no extension) into the KB folder

**✅ Passed** · 1.7 s

**Steps**

1. Copy a UTF-16 file without extension into the folder

**Checked results**

- ✅ UTF-16 file without extension dropped into the KB folder is picked up live

![TC-276: Drop a Notepad++ file (UTF-16, no extension) into the KB folder](images/tc-276.webp)

## TC-277 Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF

**✅ Passed** · 29.4 s

**Steps**

1. Upload photos, screenshots and scans in many formats

**Checked results**

- ✅ 14 images / scanned docs uploaded and OCR'd in 28.5 s
- ✅ terminal_screenshot.png: OCR text found by search (rank 1)
- ✅ whiteboard_photo.jpg: OCR text found by search (rank 1)
- ✅ whiteboard_thin_font.jpg: OCR text found by search (rank 1)
- ✅ network_diagram.gif: OCR text found by search (rank 1)
- ✅ legacy_capture.bmp: OCR text found by search (rank 1)
- ✅ teams_paste.webp: OCR text found by search (rank 1)
- ✅ scanned_mop_2pages.tiff: OCR text found by search (rank 1)
- ✅ tiny_crop.png: OCR text found by search (rank 1)
- ✅ huge_phone_photo.jpg: OCR text found by search (rank 1)
- ✅ transparent_overlay.png: OCR text found by search (rank 1)
- ✅ rotated_exif.jpg: OCR text found by search (rank 1)
- ✅ blank_image.png: flagged with a clear reason
- ✅ corrupt.png: flagged with a clear reason
- ✅ scanned_handover.pdf: OCR text found by search (rank 1)

![TC-277: Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF](images/tc-277.webp)

## TC-278 Image search results, image viewer with OCR text, scanned PDF and TIFF pages

**✅ Passed** · 1.3 s

**Steps**

1. Search text that is only in pictures
2. Open the viewer

**Checked results**

- ✅ whiteboard photo found, marked OCR
- ✅ viewer shows the image and its OCR text
- ✅ scanned PDF (image only) OCR'd and cited with its page
- ✅ multi-page TIFF: page 2 cited

![TC-278: Image search results, image viewer with OCR text, scanned PDF and TIFF pages](images/tc-278.webp)

## TC-279 Restart: OCR results cached (no re-OCR), everything still searchable

**✅ Passed** · 2.56 s

**Steps**

1. Restart
2. Search for text in pictures
3. Check that no picture is read again

**Checked results**

- ✅ re-index after restart 2.56 s (13 images would take ~15 s to OCR again)
- ✅ image + Notepad++ needles still found

![TC-279: Restart: OCR results cached (no re-OCR), everything still searchable](images/tc-279.webp)

## TC-280 AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo

**✅ Passed** · 5.8 s

**Steps**

1. Attach a screenshot for a model without vision
2. Ask about a whiteboard photo

**Checked results**

- ✅ text-only model: screenshot answered from local OCR text
- ✅ agent RAG answer quotes the whiteboard photo and cites it [OCR]

![TC-280: AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo](images/tc-280.webp)

## TC-281 Memory: command history in dvsynq.db (command bar, Flow, Kube, Transfer)

**✅ Passed** · 1.9 s

**Steps**

1. Send commands from several places
2. Open Memory > History

**Checked results**

- ✅ clicking the Flow tab opens Flow (never closes it)
- ✅ command bar command recorded (source cmdbar, session LONDON, host)
- ✅ Flow snippet recorded (source flow)
- ✅ Kube commands recorded with exit codes (source kube)
- ✅ Transfer operations recorded (source transfer)
- ✅ search filters the history
- ✅ click puts the command back in the command bar

![TC-281: Memory: command history in dvsynq.db (command bar, Flow, Kube, Transfer)](images/tc-281.webp)

## TC-282 Memory panel: write an article, re-index, open, delete

**✅ Passed** · 2.2 s

**Steps**

1. Write an article
2. Upload an unreadable file
3. Re-index
4. Open the article
5. Delete it

**Checked results**

- ✅ a written article is saved
- ✅ an unreadable file is explained
- ✅ Re-index reports the passages
- ✅ the article is found
- ✅ Delete removes the article from the search

![TC-282: Memory panel: write an article, re-index, open, delete](images/tc-282.webp)
