import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dvsynq import config  # noqa: E402

# Many tests connect to servers called "prod". The question about a new server key has tests of its own (test_security.py, security_sweep.py).
config.DEFAULT_SETTINGS["host_keys"] = "show"
