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


def info(version: str) -> dict:
    return {"product": PRODUCT, "short": SHORT, "tagline": TAGLINE, "developer": DEVELOPER, "linkedin": LINKEDIN,
            "architecture": ARCHITECTURE, "colours": COLOURS, "exe": EXE, "cli": CLI, "config": CONFIG,
            "database": DATABASE, "version": version}
