[DVSynq AI](../../../README.md) / [Validation](README.md) / AI protocols and command approval

# AI protocols and command approval

**16 scenarios passed · 74 checks passed · v1.1.26**

A local server checked requests for 16 HTTP providers. OpenSSH handled actual shell commands. Reject left the host unchanged. Approval allowed the proposed command. These results cover the client and its controls. They do not verify provider accounts, model quality or corporate SSO.

Inspect the approval card

Linked scenarios include the original capture. Other rows retain the recorded checks. Each row lists what the test verified. Some captures show the final workspace after a dialog closed. For console and background checks the suite also uses rendered result sheets.

| Run | Scenario and image | Verified output |
|:---|:---|:---|
| S01 | Two real SSH tabs (ALPHA / BRAVO) with pod output | ✓ ALPHA-k8s1: real SSH tab connected with sample output<br>✓ BRAVO-k8s1: real SSH tab connected with sample output |
| S02 | Provider matrix: 16 providers, Test connection + auth headers | ✓ openrouter: Test connection OK, correct protocol + auth header<br>✓ openai: Test connection OK, correct protocol + auth header<br>✓ groq: Test connection OK, correct protocol + auth header<br>✓ deepseek: Test connection OK, correct protocol + auth header<br>✓ mistral: Test connection OK, correct protocol + auth header<br>✓ gemini: Test connection OK, correct protocol + auth header<br>✓ xai: Test connection OK, correct protocol + auth header<br>✓ together: Test connection OK, correct protocol + auth header<br>✓ perplexity: Test connection OK, correct protocol + auth header<br>✓ fireworks: Test connection OK, correct protocol + auth header<br>✓ cerebras: Test connection OK, correct protocol + auth header<br>✓ azure: Test connection OK, correct protocol + auth header<br>✓ ollama: Test connection OK, correct protocol + auth header<br>✓ lmstudio: Test connection OK, correct protocol + auth header<br>✓ anthropic: Test connection OK, correct protocol + auth header<br>✓ custom: Test connection OK, correct protocol + auth header<br>✓ all 16 providers listed in Settings |
| S03 | AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode) | ✓ agent run finished<br>✓ tools ran on the real tab (read_terminal + search_tabs)<br>✓ streaming (SSE) requests used<br>✓ tool calls round-tripped to the model<br>✓ search_tabs opened the Search results panel<br>✓ answer rendered as table + code block with Run/Copy |
| S04 | AI helper ✦? Explain selection (OpenAI, JSON mode) | ✓ run finished<br>✓ selection sent and explained<br>✓ non-streaming JSON request (OpenAI) |
| S05 | AI helper ✦🔎 Analyse search results (Anthropic) | ✓ run finished<br>✓ Anthropic Messages protocol used<br>✓ search hits sent and analysed |
| S06 | AI helpers in Filter lines + Compare tabs (Azure OpenAI) | ✓ Filter -&gt; Ask AI finished<br>✓ filtered lines analysed<br>✓ Azure api-key header<br>✓ Compare -&gt; Ask AI finished<br>✓ diff explained |
| S07 | AI helper # natural language -&gt; command (Ollama, no key) | ✓ run finished<br>✓ command bar filled with the generated literal command (not executed)<br>✓ local provider (Ollama) needs no API key |
| S08 | Approval modes: readonly / ask (reject + approve) / auto / dangerous | ✓ readonly: write command denied, nothing changed<br>✓ ask: approval card shows command + reason<br>✓ ask + Reject: command not run<br>✓ ask + Approve: command ran on the real host<br>✓ auto: command waits for approval<br>✓ auto: approved command ran<br>✓ auto: dangerous command (rm -rf) STILL needs approval + impact warning |
| S09 | Attachments (image + log) and text-only model fallback | ✓ image + log sent as multimodal parts<br>✓ request carried image_url part<br>✓ text-only model: auto-retried without the image, still answered |
| S10 | Privacy masking on / off | ✓ privacy ON: IMSI never leaves the PC (pseudonymised)<br>✓ privacy OFF: sent as typed |
| S11 | Agent drives the UI: find in all tabs, dock panel, reset layout | ✓ search_tabs + text_transform tools answer from real tab data<br>✓ agent opened Find-all results for the user<br>✓ agent docked Search results on the right<br>✓ agent reset the window layout |
| S12 | Quick chips + new conversation | ✓ K8s health chip runs a sweep and renders a table<br>✓ New conversation clears the chat |
| S13 | Conversation history, export, Stop | ✓ conversation history lists past chats<br>✓ chat exported<br>✓ Stop interrupts streaming |
| S14 | AI helper: Tunnel doctor chip (real sshd probe, port conflict) | ✓ Tunnel doctor chip: run finished<br>✓ agent listed tunnels and ran the Tunnel Doctor on the failing ones<br>✓ root cause AllowTcpForwarding found on the hardened sshd (real probe)<br>✓ port conflict found for the clashing tunnel<br>✓ tool chain list_tunnels -&gt; diagnose_tunnel |
| S15 | AI helper: apply the Tunnel Doctor fix after approval | ✓ fix needs approval and shows what it changes<br>✓ run finished<br>✓ tunnel moved to a free port and running<br>✓ real traffic through the fixed tunnel (sshd banner) |
| S16 | AI helper: create a tunnel from a sentence | ✓ creating a tunnel asks first (ask mode)<br>✓ run finished<br>✓ agent created + started the tunnel<br>✓ real sshd banner through the AI-made tunnel<br>✓ Tunnels panel shows it running |

[All suites](README.md) · [Current releases](https://github.com/dheer629/DSyncGPT/releases)
