The rest is mostly error handling, rare cases and shortcuts to functions that a test reached another way. The addresses not reached are browser sign-ins with real provider accounts, the Windows file window, and a few that only scripts use. Unit tests cover the sign-ins against a local server.

Tests without a window, such as most tunnel tests, have no picture.

## What was real

| Part | Used in the test |
|---|---|
| SSH, SFTP, SCP, tunnels | Real OpenSSH servers on the test machine: forwarding on, forwarding off, no SFTP, keys only. Real traffic and checksums |
| Telnet, raw TCP, serial, X11, SSH agent | A real Telnet server, a TCP service, a pair of serial ports, a real X server and program, a real SSH agent |
| Files and documents | Real PDF, Word, Excel, PowerPoint, pictures, scans and text files in many encodings |
| Imports | PuTTY, SuperPuTTY, MobaXterm, SecureCRT and OpenSSH files, and `.ppk` and `.pem` keys |

All names, hosts and people in the pictures are invented.

## What was not real, and what is not covered

- **AI answers.** A scripted model answered, so that every tool, card and rule could be tested the same way each time. The quality of a real model's answers was not tested.
- **AI provider accounts.** All 16 providers were tested against a local server that checks the request. No request went to the providers themselves.
- **Kubernetes.** On this machine, sample cluster data answered `kubectl`. GitHub Actions runs the same tests on a real cluster.
- **Remote Desktop, VNC, PuTTY and WinSCP.** The test checks that DVSynq starts the program with the right command. The programs were stand-ins.
- **Windows.** GitHub Actions builds the installer, runs the unit tests on Windows and starts the installed app. There it also taps Alt in the real window, puts a picture on the real clipboard and saves pictures and terminal output in Downloads. The Windows "choose a file" window must be tested by hand.

## Run it yourself

On a Linux machine you can discard (it creates accounts and starts SSH servers):

```bash
sudo apt-get install -y openssh-server netcat-openbsd putty-tools socat inetutils-telnetd xvfb x11-utils xauth poppler-utils
python -m pip install -r requirements-dev.txt playwright reportlab python-docx openpyxl python-pptx
python -m playwright install --with-deps chromium
bash tests/e2e/run_all.sh /tmp/results
python tools/make_test_report.py /tmp/results
```
