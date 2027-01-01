# Troubleshooting

## Files of DVSynq are missing, or it does not start after an update
A virus scanner took files away, or an update was cut off. Install DVSynq again over it. Your sessions stay. If a message says that a file cannot be read, a backup, sync or virus program holds it: start again in a moment.

## SSH: authentication failed
- Check username and authentication method in the session. "auto" tries agent/Pageant, keys in `~/.ssh`, then password.
- Second factor: questions such as "Verification code:" appear in the terminal, one after another. A saved password answers only the question for the password. This also works after a key, and for a password that has expired ("New password:").
- A password is sent once. Older versions sent a wrong one twice, which locked accounts sooner.
- Command line, standalone tunnels and scripts have nobody to ask: they name the question that is missing.
- PuTTY `.ppk`, OpenSSH and `.pem` keys work as they are, no conversion needed. If the key is refused, check the user name (cloud images use `ec2-user`, `ubuntu`, `admin` ...).
- Encrypted key: you are asked for the passphrase.
- Account locked: only the administrator of the server can open it again.

## SSH: HOST KEY MISMATCH, the key of the server has changed
The server shows another key than the one saved in `%APPDATA%\DVSynq\known_hosts`. Either the server was rebuilt, or somebody sits between you and it. DVSynq stops before the password is sent and shows the old and the new key. Verify the new key with the server owner. Only if the change is expected: connect again and type `replace`.
A new server shows its key in the terminal; a production system asks first (type `yes`). Settings -> General -> New servers: ask for every server, or never.

## SSH: connection timed out / refused
- Timeout: firewall, VPN not connected, wrong IP. Tools → Network tools → TCP check host:22.
- Refused: sshd not running or a different port.
- Through a bastion: set "jump host" in the session to the saved bastion session.

## Connection drops after idle time
Set keepalive (session or Settings → keepalive seconds, default 30, 0 = off). Enable auto-reconnect for flaky links.

## kubectl with OIDC asks to log in
Commands using kubelogin/oidc-login print a device-code URL. DVSynq shows a toast with the link and code. Open it, sign in, then re-run the command.

## Garbled characters / line drawing
Set the session encoding (utf-8 default; some old devices need latin-1) and terminal type (xterm-256color, vt100).

## Serial port busy
Another program (PuTTY, device manager tool) holds the COM port. Close it. Check the baud rate / parity / stop bits.

## X11 forwarding shows nothing
Start an X server on Windows (VcXsrv with "Disable access control", or Xming), set display `localhost:0`, enable X11 on the session, and make sure the server has `X11Forwarding yes` and `xauth` installed.

## Local shell has no colors / prompt on Windows
Update to 1.9.0. In earlier versions a file was missing from the program, and PowerShell, cmd and Git Bash closed right after they opened.
As "Shell" of a local session you can enter `powershell.exe`, `cmd.exe`, `wsl.exe -d Ubuntu`, or a full path with spaces such as `C:\Program Files\Git\bin\bash.exe`.

## AI agent: HTTP 401 / 403
Check the selected provider, endpoint, account and model. In Settings → AI agent, sign in or enter the provider key, test the connection and save. Save the proxy and CA file before browser sign-in. Some services require a deployment name or separate API permission.

## AI agent: empty answers
The model spent the output budget on reasoning. Set max tokens to 0 (auto) or pick another model. Reasoning is shown under "Thought process".

## AI agent behind a corporate proxy
Settings → AI → Advanced: proxy URL (`http://proxy:8080`) and CA bundle file (corporate root CA in PEM). HTTPS_PROXY environment variable also works.

## AI agent refuses to run a command
AI shell commands require approval in every mode. Read-only also refuses changes. Ask prompts for changes. Auto can approve eligible non-terminal actions. Inspect the target and command before approving.

## SFTP: permission denied
The SSH user cannot read/write that path. Use sudo in the terminal, or copy via /tmp.

## Session logs are empty
Logging starts when you enable it (tab menu or session setting). Check Settings → log folder.
