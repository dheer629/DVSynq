"""DVSynq AI brand identity - one source for the app, CLI, installer texts, reports and MOPs."""
PRODUCT = "DVSynq AI"
SHORT = "DVSynq"
TAGLINE = "Think. Connect. Command."
DEVELOPER = "Dheeraj Vishwakarma"
LINKEDIN = "https://www.linkedin.com/in/dheeraj-vishwakarma-61350918"
ARCHITECTURE = "Windows-native, local-first, AI-enabled"
COLOURS = {"midnight_black": "#07090D", "electric_cyan": "#00E5FF", "neon_violet": "#A855F7"}
EXE = "DVSynq.exe"
CLI = "dvsynq"
CONFIG = "dvsynq.yaml"
DATABASE = "dvsynq.db"

# Product ecosystem: (key, module, brand name, capability, where it lives in the app)
MODULES = [
    ("main", "Main application", "DVSynq", "Intelligent terminal", "Tabs, split/grid views, MultiExec, themes"),
    ("brain", "AI assistant", "DVSynq Brain", "Natural language to CLI", "Brain panel; # in the command bar; dvsynq ask"),
    ("connect", "SSH manager", "DVSynq Connect", "Multi-session management", "Connect panel: sessions, folders, import, quick connect, tunnels"),
    ("transfer", "File manager", "DVSynq Transfer", "SFTP and SCP", "Transfer panel (SFTP or SCP), remote editor; dvsynq sftp"),
    ("kube", "Kubernetes", "DVSynq Kube", "Cluster management", "Kube panel: health sweep, pods, logs, events; dvsynq kube"),
    ("flow", "Automation", "DVSynq Flow", "Workflow automation", "Flow panel: snippets, macros, Python scripts, button bar"),
    ("pulse", "Monitoring", "DVSynq Pulse", "Infrastructure monitoring", "Pulse panel: load, memory, disk, latency, tunnels; dvsynq monitor"),
    ("insight", "Troubleshooting", "DVSynq Insight", "AI root cause analysis", "Tunnel doctor, Analyze screen, log digest, trace ID"),
    ("vault", "Credential manager", "DVSynq Vault", "Secure credential storage", "Credential vault (Windows DPAPI encrypted)"),
    ("memory", "Knowledge base", "DVSynq Memory", "Local RAG and command history", "Memory panel: runbooks with citations + dvsynq.db history"),
    ("agents", "AI agents", "DVSynq Agents", "Assisted operations", "Approval-gated agent runs with impact warnings, MOPs"),
]


def info(version: str) -> dict:
    return {"product": PRODUCT, "short": SHORT, "tagline": TAGLINE, "developer": DEVELOPER, "linkedin": LINKEDIN,
            "architecture": ARCHITECTURE, "colours": COLOURS, "exe": EXE, "cli": CLI, "config": CONFIG,
            "database": DATABASE, "version": version,
            "modules": [dict(zip(("key", "module", "name", "capability", "where"), m)) for m in MODULES]}
