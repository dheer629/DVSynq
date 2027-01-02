"""Persistent state: settings, session tree, layouts, snippets, secrets.

Everything lives in one data directory:
  Windows : %APPDATA%\\DVSynq
  other   : ~/.config/dvsynq
Override with env DVSYNQ_HOME. A DheerTerm data folder (%APPDATA%\\DheerTerm, ~/.config/dheerterm,
DHEERTERM_HOME) is copied over on first start, so sessions, vault, KB and history carry across.
Settings live in dvsynq.yaml (human-editable); command history in dvsynq.db (SQLite).
"""
from __future__ import annotations

import base64
import contextlib
import copy
import json
import os
import re
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from . import guard, safefile

IS_WINDOWS = sys.platform.startswith("win")


def _legacy_dir() -> Path | None:
    env = os.environ.get("DHEERTERM_HOME")
    if env:
        return Path(env)
    if IS_WINDOWS:
        return Path(os.environ.get("APPDATA", str(Path.home()))) / "DheerTerm"
    return Path.home() / ".config" / "dheerterm"


def migrate_legacy(new: Path, old: Path | None) -> bool:
    """First start of DVSynq: copy the DheerTerm data folder (sessions, vault, KB, logs, conversations)."""
    if not old or old == new or not old.is_dir() or (new.exists() and any(new.iterdir())):
        return False
    import shutil
    shutil.copytree(old, new, dirs_exist_ok=True)
    (new / "MIGRATED_FROM.txt").write_text(f"Copied from {old} on {time.strftime('%Y-%m-%d %H:%M:%S')}\n", encoding="utf-8")
    return True


def data_dir() -> Path:
    env = os.environ.get("DVSYNQ_HOME")
    if env:
        p = Path(env)
    elif IS_WINDOWS:
        p = Path(os.environ.get("APPDATA", str(Path.home()))) / "DVSynq"
    else:
        p = Path.home() / ".config" / "dvsynq"
    if not env:
        try:
            migrate_legacy(p, _legacy_dir())
        except Exception:
            pass
    p.mkdir(parents=True, exist_ok=True)
    for sub in ("logs", "downloads", "agent"):
        (p / sub).mkdir(exist_ok=True)
    return p


DEFAULT_SETTINGS: dict[str, Any] = {
    "theme": "dvsynq",        # dvsynq (brand: midnight black, electric cyan, neon violet) | system | windows-light | windows-dark | light | midnight | solarized-* | dracula | nord | high-contrast | matrix
    "term_theme": "auto",     # auto (match app) | white | one-half-light | campbell | putty | ...
    "font_family": "Cascadia Mono, Consolas, 'DejaVu Sans Mono', monospace",
    "font_size": 14,
    "scrollback": 100000,     # lines kept per tab (Max button: 1,000,000)
    "cursor_blink": True,
    "copy_on_select": True,
    "right_click_paste": True,
    "default_protocol": "ssh",
    "default_username": "",
    "log_all_sessions": False,
    "keepalive_seconds": 30,
    "restore_last_layout": True,
    "confirm_close_tab": True,
    "putty_path": "",
    "winscp_path": "",
    "sftp_auto_open": False,          # plain terminal on connect - no file-transfer session in the background
    "show_latency": False,
    "start_minimal": True,            # every start: menus + quick connect + sessions + terminals only
    "settings_rev": 4,
    "folder_icons": {},       # folder path -> icon
    "tree_hosts": False,      # session tree shows host/IP on hover only (View -> Always show host/IP)
    "motion": "auto",         # movement in the window: auto = as Windows says, on, off
    "hover_help": True,       # boxes that explain a control when the mouse rests on it
    "prod_guard": True,       # Safe on / off in the status bar: questions before red commands, pastes of several lines, new production servers
    "host_keys": "prod",      # a server never seen before: prod = ask for production systems, ask = always ask, show = trust and show its key
    "clean_look": False,      # the switch at the top: False = DevOps mode (facts on the tabs, info line, times), True = Normal mode (a plain terminal)
    "info_line": True,        # DevOps mode: line of facts above each terminal (View -> Info line)
    "tab_hide": [],           # facts not shown on the tabs (right-click on a tab -> Shown on the tabs)
    "info_hide": [],          # facts not shown there (right-click on the line)
    "futuristic": False,      # DevOps mode: glow, frame and grid in the themes that have them (type futuristic in the box)
    "show_cmdbar": True,      # bottom command bar (View -> Command bar); Ctrl+Shift+B shows it for multi-tab
    "highlight_enabled": True,
    "log_timestamps": True,
    "log_exact": False,       # times in logs with milliseconds and time zone
    "times_utc": False,       # times beside terminal lines and in logs: UTC instead of the time of this PC
    "line_times": "off",      # beside terminal lines: off | time | ms | date | gap (since the line before)
    "mop_to_memory": True,
    "cheatsheet_to_memory": True,     # user cheat sheets likewise go to kb/Cheatsheets            # every MOP is also filed in kb/MOP, the local RAG folder, so Brain can find and cite it
    "multiexec": False,
    "tab_colors": "distinct",  # distinct (every tab its own colour) | folder (one colour per site folder) | off
    "highlight_rules": [
        {"pattern": r"\b(error|errors|fail(ed|ure)?|fatal|exception|panic|denied|refused|crashloopbackoff|oomkilled|evicted|imagepullbackoff|errimagepull|unhealthy|traceback)\b", "color": "1;31", "ignore_case": True, "enabled": True},
        {"pattern": r"\b(warn(ing)?|deprecated|timeout|timed out|retry(ing)?|backoff|pending|terminating|notready)\b", "color": "1;33", "ignore_case": True, "enabled": True},
        {"pattern": r"\b(success(ful)?|succeeded|ok|running|ready|completed|healthy|active)\b", "color": "32", "ignore_case": True, "enabled": True},
        {"pattern": r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b", "color": "36", "ignore_case": False, "enabled": True},
    ],
    "ai": {
        "enabled": True,          # False = no AI anywhere: nothing AI in the window, and the engine refuses every AI request
        "provider": "openrouter",
        "base_url": "",
        "model": "auto",          # auto = best live tool-capable model from the provider's catalogue (resolved on first use)
        "temperature": 0.2,
        "max_steps": 25,
        "mode": "ask",  # readonly | ask | auto
        "max_output_chars": 16000,
        "extra_dangerous_patterns": [],
        "extra_safe_prefixes": [],
        # Named custom endpoints (any OpenAI- or Anthropic-compatible API, a company gateway, or a model server on this
        # PC / the LAN). Selected as provider "custom:<id>"; keys live in the vault as ai_key:custom:<id>.
        "custom_apis": [],
    },
}

PROVIDER_DEFAULT_URLS = {
    "openrouter": "https://openrouter.ai/api/v1",
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "mistral": "https://api.mistral.ai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "xai": "https://api.x.ai/v1",
    "together": "https://api.together.xyz/v1",
    "perplexity": "https://api.perplexity.ai",
    "fireworks": "https://api.fireworks.ai/inference/v1",
    "cerebras": "https://api.cerebras.ai/v1",
    "azure": "",  # https://<resource>.openai.azure.com/openai/v1  (api-key header)
    "ollama": "http://127.0.0.1:11434/v1",
    "lmstudio": "http://127.0.0.1:1234/v1",
    "anthropic": "https://api.anthropic.com/v1",
    "custom": "",
}

PROVIDERS = PROVIDER_DEFAULT_URLS

CUSTOM_PREFIX = "custom:"
CUSTOM_PROTOCOLS = ("openai", "anthropic")
CUSTOM_AUTH = ("bearer", "api-key", "x-api-key", "header", "none")
CUSTOM_KEY_SOURCES = ("key", "sso", "command")      # fixed API key | browser sign-in (OAuth/OIDC) | a command prints it
# Model servers that people run on their own PC, probed by "Find local AI" (port -> product).
LOCAL_AI_PORTS = {11434: "Ollama", 1234: "LM Studio", 8080: "llama.cpp / LocalAI", 8000: "vLLM", 1337: "Jan",
                  5000: "text-generation-webui", 5001: "KoboldCpp", 4891: "GPT4All", 3000: "Open WebUI", 4000: "LiteLLM",
                  8001: "OpenAI-compatible server", 9997: "Xinference"}


def custom_api(ai: dict, prov: str) -> dict | None:
    """The saved custom endpoint for provider id "custom:<id>", or None."""
    if not isinstance(prov, str) or not prov.startswith(CUSTOM_PREFIX):
        return None
    cid = prov[len(CUSTOM_PREFIX):]
    return next((c for c in ai.get("custom_apis") or [] if c.get("id") == cid), None)


def all_providers(ai: dict) -> dict:
    """Built-in providers plus the user's custom APIs (id -> base URL)."""
    out = dict(PROVIDERS)
    for c in ai.get("custom_apis") or []:
        if c.get("id"):
            out[CUSTOM_PREFIX + c["id"]] = c.get("base_url", "")
    return out


def clean_custom_api(c: dict) -> dict:
    """Validate one custom API definition from the window or an import."""
    import re as _re
    name = str(c.get("name") or "").strip()[:60]
    url = str(c.get("base_url") or "").strip().rstrip("/")
    if not name:
        raise ValueError("Give the custom API a name")
    if not _re.match(r"^https?://[^\s/]+", url):
        raise ValueError("Base URL must start with http:// or https://, e.g. http://127.0.0.1:11434/v1")
    cid = str(c.get("id") or "").strip() or _re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "api"
    if not _re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", cid):
        raise ValueError("bad id")
    proto = c.get("protocol") if c.get("protocol") in CUSTOM_PROTOCOLS else "openai"
    auth = c.get("auth") if c.get("auth") in CUSTOM_AUTH else "bearer"
    headers = {}
    for k, v in (c.get("headers") or {}).items():
        k, v = str(k).strip(), str(v).strip()
        if k and _re.fullmatch(r"[A-Za-z0-9-]{1,64}", k) and "\n" not in v and "\r" not in v:
            headers[k] = v[:500]
    host = _re.sub(r"^https?://", "", url).split("/")[0].split(":")[0].lower()
    src = c.get("key_source") if c.get("key_source") in CUSTOM_KEY_SOURCES else "key"
    if src != "key" and auth == "none":
        auth = "bearer"                     # a signed-in or command token has to be sent somehow
    s = lambda k, n=500: str(c.get(k) or "").strip()[:n]  # noqa: E731
    for k in ("sso_issuer", "sso_authorize_url", "sso_token_url"):
        if s(k) and not _re.match(r"^https?://[^\s/]+", s(k)):
            raise ValueError(f"{k.replace('sso_', '').replace('_', ' ')} must start with https://")
    if src == "sso" and not s("sso_client_id"):
        raise ValueError("Browser sign-in needs the client ID of your organisation's app registration")
    if src == "sso" and not (s("sso_issuer") or (s("sso_authorize_url") and s("sso_token_url"))):
        raise ValueError("Browser sign-in needs the issuer (discovery) URL, or the authorize and token URLs")
    if src == "command" and not s("token_command", 1000):
        raise ValueError("Enter the command that prints the token")
    try:
        ttl = max(60, min(int(c.get("token_ttl") or 300), 86400))
    except (TypeError, ValueError):
        ttl = 300
    extra = {"key_source": src, "sso_issuer": s("sso_issuer"), "sso_authorize_url": s("sso_authorize_url"),
             "sso_token_url": s("sso_token_url"), "sso_client_id": s("sso_client_id", 200),
             "sso_scopes": s("sso_scopes") or "openid profile offline_access",
             "sso_redirect_uri": s("sso_redirect_uri", 200) or "http://localhost:8400/callback",
             "sso_params": s("sso_params", 1000), "sso_token_use": "id" if c.get("sso_token_use") == "id" else "access",
             "token_command": s("token_command", 1000), "token_json_field": s("token_json_field", 100), "token_ttl": ttl}
    return extra | {"id": cid, "name": name, "base_url": url, "protocol": proto, "auth": auth,
            "header_name": str(c.get("header_name") or "").strip()[:64], "headers": headers,
            "model": str(c.get("model") or "auto").strip() or "auto", "verify_tls": c.get("verify_tls") is not False,
            "ca_file": str(c.get("ca_file") or "").strip(),
            "local": host in ("127.0.0.1", "localhost", "::1", "[::1]") if c.get("local") is None else bool(c.get("local")),
            "kind": str(c.get("kind") or "").strip()[:40]}

PROVIDER_ENV_KEYS = {
    "openrouter": "OPENROUTER_API_KEY",
    "openai": "OPENAI_API_KEY",
    "groq": "GROQ_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "mistral": "MISTRAL_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "xai": "XAI_API_KEY",
    "together": "TOGETHER_API_KEY",
    "perplexity": "PERPLEXITY_API_KEY",
    "fireworks": "FIREWORKS_API_KEY",
    "cerebras": "CEREBRAS_API_KEY",
    "azure": "AZURE_OPENAI_API_KEY",
}

# fast, capable, cheap tool-calling defaults per provider (same picks as video-ai); any model can be chosen
# Checked against the providers' own pages on 2026-12-28. "auto" asks the provider for its list; a model that is gone is replaced (ai/llm.py)
FAST_MODEL = {"openrouter": "auto", "openai": "gpt-6-luna", "anthropic": "claude-haiku-5-5",
              "gemini": "gemini-3.8-flash", "groq": "openai/gpt-oss-120b", "cerebras": "gpt-oss-120b",
              "mistral": "mistral-small-latest", "deepseek": "deepseek-flash", "xai": "grok-4.3",
              "together": "auto", "fireworks": "auto", "perplexity": "sonar", "ollama": "auto", "lmstudio": "auto"}

SESSION_FIELDS: dict[str, Any] = {
    "id": "",
    "name": "",
    "program_ok": True,    # False: came from a file and starts a program here; the first connection asks (guard.py)
    "folder": "",          # "Prod/ALPHA" style path, "" = root
    "protocol": "ssh",     # ssh | telnet | raw | serial | local | rdp | vnc
    "host": "",
    "port": 22,
    "username": "",
    "auth": "auto",        # auto | password | key | agent
    "key_file": "",
    "save_password": False,
    "jump_session": "",    # id or name of another ssh session used as bastion
    "jump": {},            # PuTTY "SSH proxy" naming a host: {"host", "port", "username"}
    "proxy": {},           # {"type": socks5|socks4|http|telnet|cmd, "host", "port", "username", "password", "command", "exclude", "localhost", "remote_dns"}
    "putty_rev": 0,        # 2 = gaps of older PuTTY imports (e.g. D1080) filled from the registry once, 3 = also its terminal options
    "connect_first": "",   # id of the session that must be connected first (provides this one's proxy / tunnel)
    "putty_session": "",   # SuperPuTTY: name of the PuTTY saved session it loads (tunnels/key inherited on import)
    "identity": "",        # credential-vault identity id (overrides username/auth/key/password)
    "production": "",      # on | off | "" = by name, folder and host (PROD mark, question before red commands)
    "x11": False,
    "x11_display": "localhost:0",
    "agent_forward": False,
    "auto_reconnect": False,
    "highlight": True,
    "logon_actions": [],   # [{"expect": regex, "send": text, "timeout": 15}]  (SecureCRT style)
    "tunnels": [],         # [{"type": "L|R|D", "listen_host", "listen_port", "dest_host", "dest_port"}]
    "startup_commands": "",  # newline separated, sent after login
    "term_type": "xterm-256color",
    "encoding": "utf-8",
    "keepalive": 30,
    "log_session": False,
    "color": "",
    "icon": "",            # a name of static/icons.js; "" = chosen from the protocol and the name
    "pinned": False,       # also at the top of the tree
    "notes": "",
    "env": {},
    # PuTTY-style per-session window / terminal settings ("" / 0 = use the global setting)
    "font_family": "",
    "font_size": 0,
    "cols": 0,             # fixed terminal size (PuTTY Window -> Columns/Rows); 0 = fit the pane
    "rows": 0,
    "scrollback": 0,
    "cursor_style": "",    # block | underline | bar
    "cursor_blink": "",    # "" global | "on" | "off"
    "term_theme": "",      # terminal colour scheme for this session
    "bell": "",            # "" global | none | visual | sound
    "backspace": "",       # "" = Control-? (DEL, PuTTY default) | "ctrl-h"
    "close_on_exit": "",   # "" = only on clean exit (PuTTY default) | always | never
    "window_title": "",    # tab title shown instead of the session name
    "compression": False,
    "no_shell": False,     # PuTTY SSH: don't start a shell or command at all (a session only for its tunnels)
    "tcp_nodelay": True,   # PuTTY Connection: disable Nagle's algorithm
    "convert_eol": False,  # PuTTY Terminal: implicit CR in every LF
    "no_bracketed_paste": False,   # PuTTY Features: disable bracketed paste mode
    "remote_title": False,         # PuTTY Features: let the server set the tab title (escape sequence)
    "confirm_close": "",   # PuTTY Behaviour: warn before closing ("" global | on | off)
    "right_click": "",     # PuTTY Selection: "" global | paste | menu
    "copy_on_select": "",  # "" global | on | off
    "local_echo": "",      # PuTTY Terminal: "" auto | on | off (telnet / raw)
    "local_accept_all": False,   # PuTTY Tunnels: local ports accept connections from other hosts
    "remote_accept_all": False,
    # serial
    "serial_port": "COM1",
    "baud": 115200,
    "data_bits": 8,
    "parity": "N",
    "stop_bits": 1,
    "flow_control": "",    # "" none | xonxoff | rtscts | dsrdtr
    # local
    "shell": "",
}


def hide_proxy_password(session: dict, flag: bool = True, to_write: bool = False) -> dict:
    """A copy without the proxy password: for the file on disk, the window and Brain. flag: say that there is one.
    to_write: the copy is only written out, so its lists can stay shared (much quicker with many sessions)."""
    s = dict(session) if to_write else copy.deepcopy(session)
    if to_write and s.get("proxy"):
        s["proxy"] = dict(s["proxy"])
    px = s.get("proxy") or {}
    if px.pop("password", None) and flag:
        px["has_password"] = True
    return s


def keep_proxy_password(new: dict, old: dict) -> dict:
    """An edited session comes back with "has_password" instead of the password: keep the saved one for the same proxy user."""
    px, was = new.get("proxy") or {}, old.get("proxy") or {}
    if px.pop("has_password", None) and not px.get("password") and px.get("username") == was.get("username"):
        px["password"] = was.get("password") or ""
    return new


CONFIG_NAME = "dvsynq.yaml"
DB_NAME = "dvsynq.db"


def _atomic_write(path: Path, data: Any) -> None:
    safefile.write(path, json.dumps(data, indent=2, ensure_ascii=False), copy=path.parent / "backups" / "auto" / path.name)


def _atomic_text(path: Path, text: str) -> None:
    safefile.write(path, text)


def _deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def default_snippets() -> list[dict]:
    out = [
        {"name": "Disk usage", "command": "df -h", "folder": "Linux", "pinned": True},
        {"name": "Top CPU procs", "command": "ps aux --sort=-%cpu | head -15", "folder": "Linux"},
        {"name": "Memory", "command": "free -h", "folder": "Linux"},
        {"name": "Listening ports", "command": "ss -ltnp", "folder": "Linux"},
        {"name": "Last errors in messages", "command": "grep -Ei 'error|fail' /var/log/messages | tail -50", "folder": "Linux"},
        {"name": "Journal for unit", "command": "journalctl -u {{unit:kubelet|rke2-server|rke2-agent|sshd|containerd}} --since '30 min ago' --no-pager | tail -100", "folder": "Linux"},
        {"name": "Unhealthy pods (all ns)", "command": "kubectl get pods -A | grep -vE 'Running|Completed'", "folder": "Kubernetes", "pinned": True},
        {"name": "Warning events (all ns)", "command": "kubectl get events -A --field-selector type=Warning --sort-by=.lastTimestamp | tail -40", "folder": "Kubernetes"},
        {"name": "Pod logs (builder)", "command": "kubectl --context {{context}} -n {{namespace}} logs {{pod}} --all-containers --since={{since:15m|1h|6h|24h}} --timestamps | tail -300", "folder": "Kubernetes"},
        {"name": "Describe pod (builder)", "command": "kubectl --context {{context}} -n {{namespace}} describe pod {{pod}}", "folder": "Kubernetes"},
        {"name": "Flux not ready", "command": "flux get all -A --status-selector ready=false", "folder": "Kubernetes"},
        {"name": "Helm failed releases", "command": "helm list -A --failed --pending", "folder": "Kubernetes"},
    ]
    k = "kubectl --context {{context}} -n {{namespace}}"
    out += [
        {"name": "Pods not running (builder)", "command": f"{k} get pods -o wide | grep -vE 'Running|Completed'", "folder": "Kubernetes"},
        {"name": "Top pods (builder)", "command": f"{k} top pods --containers | sort -k3 -h -r | head -30", "folder": "Kubernetes"},
        {"name": "Warning events (builder)", "command": f"{k} get events --field-selector type=Warning --sort-by=.lastTimestamp | tail -40", "folder": "Kubernetes"},
        {"name": "Restarts > 3 (builder)", "command": f"{k} get pods --no-headers | awk '$4+0>3'", "folder": "Kubernetes"},
    ]
    for i, sn in enumerate(out):
        sn["id"] = f"s{i:03d}"
    return out


# ---------------------------------------------------------------- secrets
class SecretStore:
    """Passwords / API keys. DPAPI (current Windows user) on Windows, base64 elsewhere."""

    def __init__(self, path: Path, tell=lambda s: None):
        self.path = path
        self._lock = threading.Lock()

        def parse(text: str) -> dict:
            d = json.loads(text)
            if not isinstance(d, dict) or not all(isinstance(v, str) for v in d.values()):
                raise ValueError("not what DVSynq writes there")
            return d
        # No copies of earlier days: a password that you delete is gone. A file that cannot be read is an error, never "no passwords":
        # the next saved password would write over all others.
        self._data: dict[str, str] = safefile.load(path.parent, path.name, parse, tell, days=0) or {}

    @staticmethod
    def _protect(raw: bytes) -> str:
        if IS_WINDOWS:
            try:
                return "dpapi:" + base64.b64encode(_dpapi(raw, True)).decode()
            except Exception:
                pass
        return "b64:" + base64.b64encode(raw).decode()

    @staticmethod
    def _unprotect(s: str) -> bytes:
        kind, _, val = s.partition(":")
        blob = base64.b64decode(val)
        if kind == "dpapi":
            return _dpapi(blob, False)
        return blob

    def get(self, key: str) -> str | None:
        with self._lock:
            v = self._data.get(key)
        if not v:
            return None
        try:
            return self._unprotect(v).decode("utf-8")
        except Exception:
            return None

    def set(self, key: str, value: str | None) -> None:
        with self._lock:
            if value:
                self._data[key] = self._protect(value.encode("utf-8"))
            elif self._data.pop(key, None) is None:
                return                                   # it was not there: nothing to write
            safefile.write(self.path, json.dumps(self._data, indent=2), copy=self.path.parent / "backups" / "auto" / self.path.name, private=True)

    def has(self, key: str) -> bool:
        with self._lock:
            return key in self._data


def _dpapi(data: bytes, encrypt: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    blob_in = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    blob_out = BLOB()
    crypt32 = ctypes.windll.crypt32  # type: ignore[attr-defined]
    fn = crypt32.CryptProtectData if encrypt else crypt32.CryptUnprotectData
    ok = fn(ctypes.byref(blob_in), None, None, None, None, 0x01, ctypes.byref(blob_out))
    if not ok:
        raise OSError("DPAPI call failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)  # type: ignore[attr-defined]


_PROD = re.compile(r"(?<![a-z])(prod|production|prd|live)(?![a-z])", re.I)


def production(session: dict, title: str = "") -> bool:
    """Is this a production system? What the user marked counts; otherwise its name, folder and host tell."""
    mark = session.get("production")
    if mark in ("on", "off"):
        return mark == "on"
    return bool(_PROD.search(" ".join(str(x or "") for x in (title, session.get("name"), session.get("folder"), session.get("host")))))


AI_OFF = "AI features are turned off. Turn them on with the AI button at the top left of the window."


def normalize_ai_settings(ai: dict) -> None:
    """Retire unavailable profiles without switching to another hosted service."""
    profiles = ai.get("profiles")
    if isinstance(profiles, dict):
        ai["profiles"] = {p: v for p, v in profiles.items() if p in PROVIDERS or str(p).startswith(CUSTOM_PREFIX)}
    for key in list(ai):
        if key.endswith("_tools") and key not in DEFAULT_SETTINGS["ai"]:
            ai.pop(key)
    if "provider" in ai and ai["provider"] not in PROVIDERS and not str(ai["provider"]).startswith(CUSTOM_PREFIX):
        # An empty custom endpoint requires explicit configuration before chat.
        ai.update(provider="custom", model="auto", base_url="")


# smallest and largest useful value; 0 = not set. A terminal 99999999999 columns wide takes all memory and the window with it, each time the session opens
SESSION_LIMITS = {"cols": (10, 1000), "rows": (3, 200), "font_size": (6, 72), "scrollback": (100, 1_000_000), "keepalive": (1, 86_400)}
SETTING_LIMITS = {"font_size": (6, 72), "scrollback": (1000, 1_000_000), "keepalive_seconds": (0, 86_400)}


def within(values: dict, limits: dict, defaults: dict, zero: bool = True) -> dict:
    """Numbers outside of the limits go to the nearest one, no number to the default. zero: 0 stays 0."""
    for k, (low, high) in limits.items():
        if k in values:
            try:
                n = float(values[k] or 0)
                values[k] = 0 if zero and n == 0 else int(max(low, min(high, n)))
            except (TypeError, ValueError):
                values[k] = defaults[k]
    return values


def fitting(default: Any, given: Any, wrong: list, path: str = "") -> Any:
    """What was given, where it is of the right kind. A value of the wrong kind (a word instead of a number) is left out and named in `wrong`:
    one mistake in a file that people edit must not stop the program from starting."""
    if isinstance(default, dict):
        if isinstance(given, dict):
            return {k: fitting(default[k], v, wrong, f"{path}{k}.") if k in default and default[k] is not None else v for k, v in given.items()
                    if k not in default or default[k] is None or _kind_ok(default[k], v, wrong, f"{path}{k}")}
        wrong.append(path.rstrip("."))
        return {}
    if isinstance(default, bool):
        return bool(given)
    if isinstance(default, (int, float)):
        return type(default)(float(given)) if isinstance(given, str) else given
    return str(given) if isinstance(default, str) else given


def _kind_ok(default: Any, v: Any, wrong: list, path: str) -> bool:
    if isinstance(default, bool):
        ok = isinstance(v, bool) or v in (0, 1) and isinstance(v, int)
    elif isinstance(default, (int, float)):
        ok = isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e8 or isinstance(v, str) and bool(re.fullmatch(r"-?\d{1,8}(\.\d+)?", v))
    elif isinstance(default, str):
        ok = isinstance(v, (str, int, float)) and not isinstance(v, bool)
    elif isinstance(default, list):                                   # lists hold names, or groups such as a highlighting rule
        ok = isinstance(v, list) and all(isinstance(x, type(default[0]) if default else (str, dict)) for x in v)
    else:
        ok = isinstance(v, type(default))
    if not ok:
        wrong.append(path)
    return ok


# ---------------------------------------------------------------- main store
class Store:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root else data_dir()
        for sub in ("", "logs", "downloads", "agent", "documents", "scripts", "kb"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.config_error = ""
        self.secrets = SecretStore(self.root / "secrets.json", self.tell)
        wrong: list[str] = []
        self.settings = within(_deep_merge(DEFAULT_SETTINGS, fitting(DEFAULT_SETTINGS, self._load_settings(), wrong)), SETTING_LIMITS, DEFAULT_SETTINGS, zero=False)
        if wrong:
            keep = self.root / f"{CONFIG_NAME}.before-reset"
            if (self.root / CONFIG_NAME).exists():
                keep.write_bytes((self.root / CONFIG_NAME).read_bytes())
            self.tell(f"{len(wrong)} setting(s) had a value of the wrong kind and use the default now: {', '.join(wrong[:8])}{' …' if len(wrong) > 8 else ''}. The file as it was: {keep.name}")
        # Older dialogs carried OpenRouter slugs into a direct OpenAI connection.
        ai = self.settings["ai"]
        previous_ai = ai.copy()
        normalize_ai_settings(ai)
        if ai["provider"] == "openai" and (ai.get("base_url") or "").rstrip("/") == PROVIDER_DEFAULT_URLS["openrouter"]:
            ai["base_url"] = ""
        if (ai["provider"] == "openai" and not ai.get("base_url") and "/" in (ai.get("model") or "")
                and not ai["model"].startswith("ft:")):
            ai["model"] = FAST_MODEL["openai"]
        if not self.settings.get("brand") and self.settings.get("theme") == "midnight":
            self.settings["theme"] = "dvsynq"          # DheerTerm's default theme -> the DVSynq brand theme (once)
        if self.settings.get("brand") != "dvsynq" or previous_ai != ai:
            self.settings["brand"] = "dvsynq"
            self.save_settings()
        db = self._load("sessions.json", {"folders": [], "sessions": []})
        self.folders: list[str] = db.get("folders", [])
        self.sessions: list[dict] = [self._norm(s) for s in db.get("sessions", [])]
        self._unlock_proxies()
        self.layouts: dict[str, dict] = self._load("layouts.json", {})
        self.identities: list[dict] = self._load("identities.json", [])
        self.tunnels: list[dict] = self._load("tunnels.json", [])
        self.macros: dict[str, dict] = self._load("macros.json", {})
        self.snippets: list[dict] = self._load("snippets.json", default_snippets())

    # ------------- io
    def tell(self, sentence: str) -> None:
        """Shown once in the window after the start."""
        self.config_error = f"{self.config_error}\n{sentence}".strip()

    def _load(self, name: str, default: Any) -> Any:
        def parse(text: str) -> Any:
            d = json.loads(text)
            if type(d) is not type(default) or isinstance(d, list) and not all(isinstance(x, dict) for x in d) \
                    or name == "sessions.json" and not (isinstance(d.get("folders", []), list) and all(isinstance(x, dict) for x in d.get("sessions", []))):
                raise ValueError("not what DVSynq writes there")
            return d
        d = safefile.load(self.root, name, parse, self.tell)
        return copy.deepcopy(default) if d is None else d

    def _load_settings(self) -> dict:
        """dvsynq.yaml (canonical, editable); a DheerTerm settings.json is read once and converted."""
        def parse(text: str) -> dict:
            import yaml
            d = yaml.safe_load(text)
            if d is None and not text.strip():
                raise ValueError("the file is empty")
            d = {} if d is None else d
            if not isinstance(d, dict):
                raise ValueError("top level must be a mapping")
            return d
        d = safefile.load(self.root, CONFIG_NAME, parse, self.tell)
        if d is None:
            return self._load("settings.json", {})
        if not isinstance(d.get("settings_rev"), int):
            d.pop("settings_rev", None)
        if not isinstance(d.get("scrollback"), int):
            d.pop("scrollback", None)
        if int(d.get("settings_rev") or 0) < 2:   # 1.1.6: plain connect - no auto SFTP, no latency pings
            d["sftp_auto_open"] = False
            d["show_latency"] = False
            d["settings_rev"] = 2
        if int(d.get("settings_rev") or 0) < 3:   # 1.1.17: scrollback at the maximum by default
            if int(d.get("scrollback") or 0) <= 20000:
                d["scrollback"] = 100000
            d["settings_rev"] = 3
        if int(d.get("settings_rev") or 0) < 4:   # 1.18.0: a calm terminal; the glow is there for those who turn it on
            if d.get("info_line") is None:        # before 1.3 the info line was part of the futuristic look
                d["info_line"] = d.get("futuristic") is not False
            d["futuristic"] = False
            d["settings_rev"] = 4
        return d

    def save_settings(self) -> None:
        with self._lock:
            import yaml
            body = yaml.safe_dump(self.settings, sort_keys=False, allow_unicode=True, width=200)
            head = ("# DVSynq AI configuration - edit while DVSynq is closed, or use Settings in the app.\n"
                    "# API keys and passwords are NOT stored here (they live encrypted in secrets.json).\n")
            safefile.write(self.root / CONFIG_NAME, head + body, copy=self.root / "backups" / "auto" / CONFIG_NAME)

    @contextlib.contextmanager
    def together(self):
        """Many changes to sessions, written to the disk once at the end (import, restore)."""
        with self._lock:
            self._hold = getattr(self, "_hold", 0) + 1
            try:
                yield
            finally:
                self._hold -= 1
                if not self._hold and getattr(self, "_unsaved", False):
                    self._unsaved = False
                    self.save_sessions()

    def save_sessions(self) -> None:
        with self._lock:
            if getattr(self, "_hold", 0):
                self._unsaved = True
                return
            out = [hide_proxy_password(s, flag=False, to_write=True) for s in self.sessions]
            for s in self.sessions:                       # proxy passwords are encrypted like every other password
                pw, key = (s.get("proxy") or {}).get("password") or None, "proxypw:" + s["id"]
                if pw != self.secrets.get(key):
                    self.secrets.set(key, pw)
            # one line for each session: still readable, and much faster to write than an indented file
            rows = ",\n".join(json.dumps(s, ensure_ascii=False) for s in out)
            path = self.root / "sessions.json"
            safefile.write(path, f'{{"folders": {json.dumps(self.folders, ensure_ascii=False)},\n"sessions": [\n{rows}\n]}}\n', copy=self.root / "backups" / "auto" / path.name)

    def _unlock_proxies(self) -> None:
        plain = False
        for s in self.sessions:
            px = s.get("proxy") or {}
            if px.get("password"):
                plain = True                              # written by 1.1.40 or older: encrypt it now
            elif px.get("type") and self.secrets.has("proxypw:" + s["id"]):
                px["password"] = self.secrets.get("proxypw:" + s["id"])
        if plain:
            self.save_sessions()

    def save_layouts(self) -> None:
        with self._lock:
            _atomic_write(self.root / "layouts.json", self.layouts)

    def save_identities(self) -> None:
        with self._lock:
            _atomic_write(self.root / "identities.json", self.identities)

    def save_tunnels(self) -> None:
        with self._lock:
            _atomic_write(self.root / "tunnels.json", self.tunnels)

    def save_macros(self) -> None:
        with self._lock:
            _atomic_write(self.root / "macros.json", self.macros)

    # ------------- credential vault
    def find_identity(self, key: str) -> dict | None:
        for i in self.identities:
            if i["id"] == key or i["name"].lower() == (key or "").lower():
                return i
        return None

    def upsert_identity(self, data: dict, password: str | None = None) -> dict:
        with self._lock:
            ident = {"id": data.get("id") or uuid.uuid4().hex[:10], "name": data.get("name") or data.get("username", "identity"),
                     "username": data.get("username", ""), "auth": data.get("auth", "auto"),
                     "key_file": data.get("key_file", ""), "notes": data.get("notes", "")}
            self.identities = [i for i in self.identities if i["id"] != ident["id"]] + [ident]
            self.save_identities()
            if password is not None:
                self.secrets.set("idpw:" + ident["id"], password or None)
            return ident

    def delete_identity(self, iid: str) -> None:
        with self._lock:
            self.identities = [i for i in self.identities if i["id"] != iid]
            self.secrets.set("idpw:" + iid, None)
            self.save_identities()

    def public_identities(self) -> list[dict]:
        return [dict(i, has_password=self.secrets.has("idpw:" + i["id"])) for i in self.identities]

    def resolve_credentials(self, session: dict) -> dict:
        """Return a copy of the session with identity fields applied."""
        s = dict(session)
        ident = self.find_identity(s.get("identity") or "") if s.get("identity") else None
        if ident:
            s["username"] = ident["username"] or s.get("username", "")
            s["auth"] = ident["auth"] or s.get("auth", "auto")
            s["key_file"] = ident["key_file"] or s.get("key_file", "")
            s["_identity_pw"] = self.secrets.get("idpw:" + ident["id"])
        return s

    def save_snippets(self) -> None:
        with self._lock:
            _atomic_write(self.root / "snippets.json", self.snippets)

    # ------------- settings
    def update_settings(self, patch: dict) -> dict:
        with self._lock:
            patch = dict(patch or {})
            ai_key = None
            if isinstance(patch.get("ai"), dict):
                patch["ai"] = dict(patch["ai"])
                ai_key = patch["ai"].pop("api_key", None)
            old = self.settings["ai"]
            change = patch.get("ai") or {}
            prov = change.get("provider", old["provider"])
            customs = change.get("custom_apis", old.get("custom_apis") or [])
            if prov not in PROVIDERS and not custom_api({"custom_apis": customs}, prov):
                raise ValueError("Unknown AI provider")
            normalize_ai_settings(change)
            if "enabled" in change and not isinstance(change["enabled"], bool):
                raise ValueError("AI features can only be on or off")
            if prov != old["provider"]:
                profile = self.ai_profile(prov)
                change.setdefault("model", profile["model"])
                change.setdefault("base_url", profile["base_url"])
            self.settings = within(_deep_merge(self.settings, fitting(DEFAULT_SETTINGS, patch, [])), SETTING_LIMITS, DEFAULT_SETTINGS, zero=False)
            ai = self.settings["ai"]
            ai["model"] = (ai.get("model") or "").strip() or "auto"
            ai["base_url"] = (ai.get("base_url") or "").strip().rstrip("/")
            profiles = ai.setdefault("profiles", {})
            for item in (old, ai):
                profiles[item["provider"]] = {field: item.get(field, "") for field in ("model", "base_url")}
            self.save_settings()
            if ai_key is not None:
                self.secrets.set("ai_key:" + self.settings["ai"]["provider"], ai_key.strip() or None)
            return self.public_settings()

    def ai_on(self) -> bool:
        return self.settings["ai"].get("enabled", True) is not False

    def ai_profile(self, prov: str) -> dict:
        ai = self.settings["ai"]
        saved = ai if prov == ai["provider"] else ai.get("profiles", {}).get(prov, {})
        c = custom_api(ai, prov)
        if c is not None:
            return {"model": saved.get("model") or c.get("model") or "auto", "base_url": c["base_url"],
                    "key_source": "saved" if self.secrets.has("ai_key:" + prov) else "none", "env": "",
                    "custom": {k: v for k, v in c.items() if k != "headers"} | {"header_keys": sorted(c.get("headers") or {})}}
        default = "auto" if prov in ("ollama", "lmstudio") else FAST_MODEL.get(prov, "auto")
        env = PROVIDER_ENV_KEYS.get(prov, "")
        from .ai.browser_auth import status
        return {**status(self, prov), "model": saved.get("model") or default, "base_url": saved.get("base_url", ""),
                "key_source": "saved" if self.secrets.has("ai_key:" + prov) else
                ("env" if env and os.getenv(env) else "none"), "env": env}

    def public_settings(self) -> dict:
        s = copy.deepcopy(self.settings)
        prov = s["ai"]["provider"]
        s["ai"]["has_key"] = bool(self.ai_api_key())
        s["ai"]["profiles"] = {p: self.ai_profile(p) for p in all_providers(s["ai"])}
        s["ai"]["providers"] = all_providers(s["ai"])
        for c in s["ai"].get("custom_apis") or []:            # header values may hold tokens: names only to the window
            c["headers"] = {k: "••••" for k in (c.get("headers") or {})}
        profile = s["ai"]["profiles"][prov]
        s["ai"]["key_source"] = "browser" if profile.get("signed_in") else profile["key_source"]
        s["ai"]["has_key"] |= bool(profile.get("signed_in"))
        s["ai"]["effective_base_url"] = self.ai_base_url()
        return s

    def ai_api_key(self, prov: str = "") -> str | None:
        prov = prov or self.settings["ai"]["provider"]
        return self.secrets.get("ai_key:" + prov) or os.environ.get(PROVIDER_ENV_KEYS.get(prov, "-")) or None

    def ai_base_url(self) -> str:
        ai = self.settings["ai"]
        c = custom_api(ai, ai["provider"])
        return (c["base_url"] if c else ai.get("base_url") or PROVIDER_DEFAULT_URLS.get(ai["provider"], "")).rstrip("/")

    def save_custom_api(self, api: dict, api_key: str | None = None, client_secret: str | None = None) -> dict:
        """Add or replace a custom API; a key, if given, goes to the vault. Header values sent back masked keep theirs."""
        with self._lock:
            ai = self.settings["ai"]
            apis = list(ai.get("custom_apis") or [])
            new = clean_custom_api(api)
            if not api.get("id"):                              # a new API: a clashing name never overwrites another
                base, n = new["id"], 2
                while any(c["id"] == new["id"] for c in apis):
                    new["id"] = f"{base}-{n}"
                    n += 1
            old = next((c for c in apis if c["id"] == new["id"]), None)
            if old:
                new["headers"] = {k: (old.get("headers", {}).get(k, "") if v == "••••" else v) for k, v in new["headers"].items()}
            apis = [c for c in apis if c["id"] != new["id"]] + [new]
            ai["custom_apis"] = apis
            self.save_settings()
            if api_key is not None and api_key != "":
                self.secrets.set("ai_key:" + CUSTOM_PREFIX + new["id"], api_key.strip() or None)
            if client_secret:
                self.secrets.set("ai_sso_secret:" + CUSTOM_PREFIX + new["id"], client_secret.strip() or None)
            return new

    def delete_custom_api(self, cid: str) -> None:
        with self._lock:
            ai = self.settings["ai"]
            ai["custom_apis"] = [c for c in ai.get("custom_apis") or [] if c.get("id") != cid]
            ai.get("profiles", {}).pop(CUSTOM_PREFIX + cid, None)
            if ai["provider"] == CUSTOM_PREFIX + cid:
                ai.update(provider="openrouter", model="auto", base_url="")
            self.save_settings()
            self.secrets.set("ai_key:" + CUSTOM_PREFIX + cid, None)
            self.secrets.set("ai_sso_secret:" + CUSTOM_PREFIX + cid, None)
            (self.root / f"sso-{cid}.bin").unlink(missing_ok=True)

    # ------------- sessions
    @staticmethod
    def _norm(s: dict) -> dict:
        out = copy.deepcopy(SESSION_FIELDS)
        out.update({k: v for k, v in (s or {}).items() if k in SESSION_FIELDS})
        if not out["id"]:
            out["id"] = uuid.uuid4().hex[:12]
        h = str(out.get("host") or "").strip()
        if "@" in h and out["protocol"] in ("ssh", "telnet", "raw") and not h.startswith("["):
            u, h = h.rsplit("@", 1)                       # SuperPuTTY / PuTTY "user@host" in the host field
            if not out["username"]:
                out["username"] = u
        out["host"] = h
        if not out["name"]:
            out["name"] = (out["username"] + "@" if out["username"] else "") + (out["host"] or out["protocol"])
        try:
            out["port"] = int(out["port"] or 0)
        except (TypeError, ValueError):
            out["port"] = 22
        if not out["port"]:
            out["port"] = {"ssh": 22, "telnet": 23, "raw": 23}.get(out["protocol"], 0)
        out["folder"] = "/".join(p for p in str(out["folder"]).replace("\\", "/").split("/") if p)
        return within(out, SESSION_LIMITS, SESSION_FIELDS)

    def find_session(self, key: str) -> dict | None:
        if not key:
            return None
        with self._lock:
            for s in self.sessions:
                if s["id"] == key:
                    return s
            low = key.lower()
            for s in self.sessions:
                if s["name"].lower() == low:
                    return s
            for s in self.sessions:
                full = (s["folder"] + "/" + s["name"]).lower() if s["folder"] else s["name"].lower()
                if full == low:
                    return s
        return None

    def upsert_session(self, data: dict, password: str | None = None) -> dict:
        with self._lock:
            s = self._norm(data)
            for i, cur in enumerate(self.sessions):
                if cur["id"] == s["id"]:
                    keep_proxy_password(s, cur)
                    if cur.get("program_ok") is False and guard.program_of(cur) == guard.program_of(s):
                        s["program_ok"] = False              # still the program of the imported file: only a yes in the terminal allows it
                    self.sessions[i] = s
                    break
            else:
                self.sessions.append(s)
            if s["folder"]:
                self.ensure_folder(s["folder"], save=False)
            self.save_sessions()
            if password is not None:
                self.secrets.set("pw:" + s["id"], password if s["save_password"] else None)
            if not s["save_password"]:
                self.secrets.set("pw:" + s["id"], None)
            return s

    def delete_session(self, sid: str) -> bool:
        with self._lock:
            n = len(self.sessions)
            self.sessions = [s for s in self.sessions if s["id"] != sid]
            self.secrets.set("pw:" + sid, None)
            self.secrets.set("proxypw:" + sid, None)
            self.save_sessions()
            return len(self.sessions) != n

    def ensure_folder(self, path: str, save: bool = True) -> None:
        parts = [p for p in path.replace("\\", "/").split("/") if p]
        with self._lock:
            for i in range(1, len(parts) + 1):
                f = "/".join(parts[:i])
                if f not in self.folders:
                    self.folders.append(f)
            self.folders.sort(key=str.lower)
            if save:
                self.save_sessions()

    def rename_folder(self, old: str, new: str) -> None:
        new = "/".join(p for p in new.replace("\\", "/").split("/") if p)
        with self._lock:
            def mv(f: str) -> str:
                if f == old or f.startswith(old + "/"):
                    return new + f[len(old):]
                return f
            self.folders = sorted({mv(f) for f in self.folders}, key=str.lower)
            for s in self.sessions:
                s["folder"] = mv(s["folder"])
            self.ensure_folder(new, save=False)
            self.save_sessions()
            icons = self.settings.get("folder_icons") or {}
            if any(k == old or k.startswith(old + "/") for k in icons):
                self.settings["folder_icons"] = {mv(k): v for k, v in icons.items()}
                self.save_settings()

    def delete_folder(self, path: str, delete_sessions: bool = False) -> None:
        with self._lock:
            inside = lambda f: f == path or f.startswith(path + "/")  # noqa: E731
            self.folders = [f for f in self.folders if not inside(f)]
            parent = path.rsplit("/", 1)[0] if "/" in path else ""
            keep = []
            for s in self.sessions:
                if inside(s["folder"]):
                    if delete_sessions:
                        self.secrets.set("pw:" + s["id"], None)
                        self.secrets.set("proxypw:" + s["id"], None)
                        continue
                    s["folder"] = parent
                keep.append(s)
            self.sessions = keep
            self.save_sessions()

    def session_password(self, sid: str) -> str | None:
        return self.secrets.get("pw:" + sid)

    def public_sessions(self) -> dict:
        with self._lock:
            out = []
            for s in self.sessions:
                d = hide_proxy_password(s, to_write=True)
                d["has_password"] = self.secrets.has("pw:" + s["id"])
                out.append(d)
            return {"folders": list(self.folders), "sessions": out}
