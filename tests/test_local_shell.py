"""Local shells: programs in folders with spaces, options, and the language each shell speaks."""
import asyncio
import os

import pytest

from dvsynq import transports
from dvsynq.transports import shell_argv, shell_family


@pytest.mark.parametrize("name, family", [("cmd.exe", "cmd"), ("C:\\\\Windows\\\\System32\\\\CMD.EXE", "cmd"), ("powershell.exe", "ps"), ("pwsh", "ps"), ("wsl.exe", "sh"), ("bash", "sh"),
                                          ("C:/Program Files/Git/bin/bash.exe", "sh"), ("/usr/bin/zsh", "sh"), ("nu.exe", "sh")])
def test_family(name, family):
    assert shell_family([name]) == family


def test_program_with_spaces(tmp_path, monkeypatch):
    prog = tmp_path / "Program Files" / "Git" / "bash.exe"
    prog.parent.mkdir(parents=True)
    prog.write_text("x")
    for windows in (False, True):
        monkeypatch.setattr(transports, "IS_WINDOWS", windows)
        assert shell_argv(str(prog)) == [str(prog)]
        assert shell_argv(f"{prog} -l -i") == [str(prog), "-l", "-i"]
        assert shell_argv(f'"{prog}" -c "a b"') == [str(prog), "-c", "a b"]
        assert shell_argv("wsl.exe -d Ubuntu") == ["wsl.exe", "-d", "Ubuntu"]
        assert shell_argv(" cmd.exe ") == ["cmd.exe"]
    assert shell_argv(str(prog)[:-4]) == [str(prog)[:-4]]          # without .exe, as Windows allows


@pytest.mark.skipif(os.name == "nt", reason="a shell of Linux")
def test_options_reach_the_shell():
    import tempfile
    from pathlib import Path

    from dvsynq.config import Store
    from tests.test_all import make_core

    async def go():
        core, _ = await make_core(Store(Path(tempfile.mkdtemp())))
        tab = await core.open_session({"protocol": "local", "name": "x", "shell": "/bin/bash --norc --noprofile"})
        r = await core.tabs.exec(tab, "shopt -q login_shell; echo login=$?", 15)
        assert "login=1" in r["stdout"] and r["exit_code"] == 0
        core.tabs.close(tab)
        await core.shutdown()
    asyncio.run(go())
