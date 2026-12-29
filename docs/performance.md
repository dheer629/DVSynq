# Performance

DVSynq 1.4.0 compared with 1.3.0, 29 December 2026, on a Linux test machine with two processor cores. Your PC gives other numbers. The ratio between the two versions is what counts.

## Terminal

The window got a quarter of the processor, to act like a slow laptop.

| What | 1.3.0 | 1.4.0 |
|---|---|---|
| 5 MB of log lines with errors | 24.7 s | 4.6 s |
| 20 MB of plain text | 8.7 s | 7.3 s |
| Ctrl+C in an endless log, until the prompt is back | not back after 60 s | 0.8 s |
| From a key to its character, typical | 31 ms | 30 ms |

DVSynq reads from the server only as fast as the window draws. A test prints 300,000 numbered lines and checks that every one arrives, once and in order. A minimized window does not slow the server down.

## With a full scrollback of 20,000 lines

Also with a quarter of the processor. The lines were already read once in the last 10 seconds. The first use after new output takes about 0.4 s longer.

| What | 1.3.0 | 1.4.0 |
|---|---|---|
| Copy the last output | 1.04 s | 0.02 s |
| Jump to the last error | 0.93 s | 0.08 s |
| Filter output, each key | 1.41 s | 0.32 s |
| Find all, 5,000 matches | 1.44 s | 0.89 s |

## Files, sessions and documents

| What | 1.3.0 | 1.4.0 |
|---|---|---|
| Download 200 small files, server 50 ms away | 61.4 s | 11.4 s |
| Upload 200 small files, server 50 ms away | 31.2 s | 6.6 s |
| Check 200 names before an upload, server 50 ms away | 10.2 s | 0.05 s |
| Import 1,000 sessions | 12.9 s | 0.13 s |
| Add one document to 150 others (17 MB) | 3.4 s | 0.2 s |
| Compare two outputs of 1,500 lines with nothing in common | 1.9 s | 0.04 s |

## What did not change

- One large file: 40 MB from a server 50 ms away takes 1.3 s in both versions.
- Port forwards: 150 MB in 0.5 s.
- Signing in to a server on the same machine: 0.15 s.
- Menus and dialogs open in 5 to 100 ms with a quarter of the processor. Turning AI on or off takes about 200 ms.
- Start of the program. On Windows, most of it is the start of WebView2.

Not measured: Windows itself, connections with packet loss, and running for a whole day.

## Measure it yourself

```bash
sudo bash tests/e2e/setup_sshd.sh
python tools/benchmark.py after.json
python tools/benchmark.py --compare before.json after.json
```

The script uses a temporary data folder and invented sessions. `BENCH_ROOT` measures another copy of the source.
