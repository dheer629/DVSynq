[DVSynq AI](../../../README.md) / [Validation](README.md) / Local document search

# Local document search

**12 scenarios passed · 46 checks passed · v1.1.26**

On ten reference questions the expected document ranked first eight times and in the top three ten times. A separate 300-document test indexed 5,587 passages. The 5 ms median search time applies to that test machine and corpus. Model replies used a local test server.

[Open a citation](rag/S04a.png)

Linked scenarios include the original capture. Other rows retain the recorded checks. Each row lists what the test verified. Some captures show the final workspace after a dialog closed. For console and background checks the suite also uses rendered result sheets.

| Run | Scenario and image | Verified output |
|:---|:---|:---|
| S01 | [Knowledge base panel](rag/S01.png) | ✓ KB panel open with built-in guide indexed<br>✓ upload takes multiple files of any type (PDF/Office/images/any Notepad++ text file); the server decides |
| S02 | [Upload real runbooks in 6 formats + a scanned PDF](rag/S02.png) | ✓ ALPHA_k8s1_operations_runbook.pdf: indexed (6 passages), original kept<br>✓ CHARLIE_GenericDB_failover_MOP.docx: indexed (1 passages), original kept<br>✓ PROD_port_matrix.xlsx: indexed (1 passages), original kept<br>✓ PROD_architecture_overview.pptx: indexed (2 passages), original kept<br>✓ scanned_handover_notes.pdf: image-only PDF read by local OCR and indexed<br>✓ delta_gr_site_notes.md: indexed (3 passages), original kept<br>✓ node_housekeeping.log.txt: indexed (80 passages), original kept<br>✓ document list shows types, passage counts and the OCR badge for the scanned PDF |
| S03 | [Golden question set: retrieval quality (hit@1 / hit@3)](rag/S03.png) | ✓ 'how do I recover fileserver6 crashloopbackoff on alpha' -&gt; ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt)<br>✓ 'patroni genericdb failover candidate command' -&gt; CHARLIE_GenericDB_failover_MOP.docx (rank 0, answer text in excerpt)<br>✓ 'which port does sec-access-mgmt keycloak admin use' -&gt; PROD_port_matrix.xlsx (rank 0, answer text in excerpt)<br>✓ 'UPSTREAM FEEDER to PROD data flow file mediation ingest' -&gt; PROD_architecture_overview.pptx (rank 1, answer text in excerpt)<br>✓ 'certificate expiry renew ingress tls secret' -&gt; ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt)<br>✓ 'delta GR site stopped flows expected' -&gt; delta_gr_site_notes.md (rank 0, answer text in excerpt)<br>✓ 'disk pressure evicted pods housekeeping var log' -&gt; node_housekeeping.log.txt (rank 1, answer text in excerpt)<br>✓ 'rollback helm release bss-em' -&gt; CHARLIE_GenericDB_failover_MOP.docx (rank 0, answer text in excerpt)<br>✓ 'oidc login token expired kubelogin' -&gt; ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt)<br>✓ 'who owns tunnel jump host bravo bastion port' -&gt; PROD_port_matrix.xlsx (rank 0, answer text in excerpt)<br>✓ hit@3 = 10/10 (required 100%)<br>✓ hit@1 = 8/10 (required &gt;= 80%)<br>✓ matched words highlighted in excerpts |
| S04 | [Citations: open the document at the cited line + original file](rag/S04.png) | ✓ citation opens the PDF text at the cited line (highlighted)<br>✓ page marker visible for PDF citations<br>✓ 'Open original .pdf' serves the uploaded PDF unchanged |
| S05 | [Live folder sync: drop, edit, delete](rag/S05.png) | ✓ file dropped into the KB folder is searchable without restart<br>✓ edited file re-indexed automatically<br>✓ Delete in the UI removes it from disk and the index |
| S06 | [Security: traversal, file-name sanitising, unsupported types](rag/S06.png) | ✓ path traversal / absolute paths / cache refused (404)<br>✓ upload file name sanitised into the KB folder<br>✓ unsupported type rejected with a clear message |
| S07 | Agent RAG answer with citation (OpenRouter / OpenAI protocol) | ✓ Ask the agent: run finished<br>✓ answer quotes the literal command from the DOCX MOP<br>✓ answer cites the source passage [doc:line]<br>✓ agent used kb_search then kb_read (line range) |
| S08 | Agent RAG from the compressed PDF (Anthropic protocol) | ✓ Anthropic protocol run finished<br>✓ answer quotes the PDF command and cites the page |
| S09 | Agent RAG: question not covered by the KB | ✓ no matching passage -&gt; agent says it is not in the KB (no invented runbook) |
| S10 | [Learned fixes join the RAG index](rag/S10.png) | ✓ agent-learned fix is searchable and ranked first (learned boost) |
| S11 | [Persistence across restart (extraction cache reused)](rag/S11.png) | ✓ all uploaded documents still indexed after restart<br>✓ restart re-index 28 ms using cached PDF/Office text<br>✓ same answer after restart |
| S12 | [Scale: 300 runbooks (3.4 MB, 5587 passages)](rag/S12.png) | ✓ full index built in 1.0 s<br>✓ median search 5 ms<br>✓ needle-in-haystack: 20/20 unique markers found at rank 1 |

[All suites](README.md) · [Current releases](https://github.com/dheer629/DSyncGPT/releases)
