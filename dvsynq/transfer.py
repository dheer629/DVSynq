"""File transfer - WinSCP-style local <-> remote file transfer.

The engine runs on the user's PC (DVSynq is local-first), so "local" is the real Windows filesystem: browse drives and
folders, and copy files or whole folders (recursively) to/from the SSH host over SFTP, or SCP when the server has no SFTP
subsystem. Progress is reported per file; nothing is overwritten unless the caller says so."""
from __future__ import annotations

import collections
import contextlib
import hashlib
import os
import posixpath
import shutil
import stat as st
import sys
import threading
import time
from pathlib import Path

from . import guard
from . import scp as scpmod

IS_WINDOWS = sys.platform.startswith("win")


# ====================================================================== local filesystem
# ---------------------------------------------------------------- the editor for files on a host: what is saved is what was opened, except for your changes
EDIT_MAX = 5_000_000


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def as_text(data: bytes) -> dict:
    """The text of a file, and what is needed to write it back byte for byte: encoding, line ends, and a fingerprint to notice changes of others."""
    cut, data = len(data) > EDIT_MAX, data[:EDIT_MAX]
    enc = "utf-8"
    try:
        text = data.decode(enc)
    except UnicodeDecodeError as e:
        enc = "utf-8" if cut and e.start > len(data) - 4 else "latin-1"           # latin-1 keeps every byte
        text = data.decode(enc, "replace" if enc == "utf-8" else "strict")
    crlf, lf = text.count("\r\n"), text.count("\n")
    return {"content": text.replace("\r\n", "\n").replace("\r", "\n"), "truncated": cut, "encoding": enc, "binary": b"\0" in data, "sha": sha(data),
            "crlf": bool(crlf) and crlf == lf, "mixed": crlf not in (0, lf) or text.count("\r") > crlf}


def from_text(text: str, encoding: str, crlf: bool) -> bytes:
    if encoding not in ("utf-8", "latin-1"):
        raise ValueError("unknown encoding")
    text = text.replace("\r\n", "\n")
    try:
        return (text.replace("\n", "\r\n") if crlf else text).encode(encoding)
    except UnicodeEncodeError as e:
        raise ValueError(f"This file is not UTF-8, and its encoding has no “{text[e.start] if not crlf else e.object[e.start]}”. Remove this character, or save the file under another name as UTF-8") from None


def places() -> dict:
    home = Path.home()
    out = {"Home": str(home)}
    for name in ("Desktop", "Downloads", "Documents"):
        cand = [home / name, home / "OneDrive" / name]
        for c in cand:
            if c.is_dir():
                out[name] = str(c)
                break
    return out


def drives() -> list[str]:
    if IS_WINDOWS:
        import string
        return [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]
    return ["/"]


def list_local(path: str = "") -> dict:
    p = Path(os.path.expandvars(os.path.expanduser(path))) if path else Path.home()
    if IS_WINDOWS and path in ("\\", "/", "drives"):
        return {"path": "", "parent": "", "drives": drives(), "entries": [{"name": d, "dir": True, "size": 0, "mtime": 0, "drive": True} for d in drives()],
                "places": places()}
    p = p.resolve()
    if not p.is_dir():
        raise ValueError(f"not a folder: {p}")
    ents = []
    with os.scandir(p) as it:
        for e in it:
            try:
                s = e.stat(follow_symlinks=True)
                ents.append({"name": e.name, "dir": e.is_dir(), "size": 0 if e.is_dir() else s.st_size, "mtime": s.st_mtime,
                             "hidden": e.name.startswith(".")})
            except OSError:
                continue
    ents.sort(key=lambda x: (not x["dir"], x["name"].lower()))
    parent = str(p.parent) if p.parent != p else ("drives" if IS_WINDOWS else "")
    return {"path": str(p), "parent": parent, "entries": ents, "places": places(), "drives": drives(), "sep": os.sep}


def full_path(path: str) -> Path:
    """Only a complete path: an empty or relative one would mean the folder DVSynq happens to run in."""
    if not isinstance(path, str) or not path.strip() or "\0" in path:
        raise ValueError("No file or folder given")
    p = Path(path)
    if not p.is_absolute() or ".." in p.parts:
        raise ValueError(f"'{path}' is not a complete path")
    return p


def _keep() -> list[Path]:
    """Folders that are never deleted or renamed as a whole, and neither is a folder that contains one of them."""
    from .config import data_dir
    env = [os.environ.get(k) for k in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData", "LOCALAPPDATA", "APPDATA", "PUBLIC")]
    unix = [] if IS_WINDOWS else ["/bin", "/boot", "/dev", "/etc", "/home", "/lib", "/opt", "/proc", "/root", "/run", "/sbin", "/srv", "/sys", "/usr", "/var", "/tmp"]
    return [Path(os.path.realpath(x)) for x in [*places().values(), str(data_dir()), str(Path(__file__).parent), os.getcwd(), *filter(None, env), *unix]]


def _may_remove(p: Path) -> None:
    real = Path(os.path.realpath(p)) if not p.is_symlink() else Path(os.path.realpath(p.parent)) / p.name       # a link is removed, not what it points to
    if real == Path(real.anchor) or any(k == real or real in k.parents for k in _keep()):
        raise ValueError(f"'{p}' is a drive, a system folder or a folder that Windows or DVSynq needs. DVSynq does not delete or rename it.")


def local_op(action: str, path: str, new_name: str = "") -> dict:
    p = full_path(path)
    if action in ("rename", "delete"):
        _may_remove(p)
    if action == "mkdir":
        p.mkdir(parents=False, exist_ok=False)
    elif action == "rename":
        if not new_name or "/" in new_name or "\\" in new_name:
            raise ValueError("new name must be a plain file name")
        q = p.with_name(new_name)
        if q.exists():
            raise FileExistsError(f"'{q.name}' already exists")
        p.rename(q)
    elif action == "delete":
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p)
        else:
            p.unlink()
    elif action == "open":
        if IS_WINDOWS:
            os.startfile(str(p))  # type: ignore[attr-defined]
        else:
            import subprocess
            subprocess.Popen(["xdg-open", str(p)])
    else:
        raise ValueError(f"unknown action {action}")
    return {"ok": True}


# ====================================================================== remote filesystem (SFTP or SCP)
PART = ".dvspart"                       # a file that is still on its way
BIG = 262144


@contextlib.contextmanager
def landing(sf, remote: str, size: int = BIG):
    """with landing(sf, path) as p: write to p. A large file, or one that replaces another, arrives beside it and is renamed when it is
    complete: a cut line or a full disk never leaves half a file under the real name. Where that is not possible (a link, a file of
    another user, a folder one may not write in), p is the file itself, as before."""
    part = remote + PART
    try:
        was = sf.lstat(remote)
    except OSError:
        was = None
    direct = size < BIG if was is None else not st.S_ISREG(was.st_mode or 0)
    mine = None
    if not direct:
        known = sf.__dict__.setdefault("_dvs_folders", {})      # asked once for each folder: who owns a new file there, and its rights
        folder = posixpath.dirname(remote)
        try:
            if folder not in known:
                sf.open(part, "w").close()
                new = sf.stat(part)
                known[folder] = (new.st_uid, new.st_gid, st.S_IMODE(new.st_mode or 0))
                mine = part
            if was is not None and known[folder][:2] != (was.st_uid, was.st_gid):
                mine and sf.remove(part)
                direct = True
        except OSError:
            direct = True
    if direct:
        yield remote
        return
    try:
        yield part
        if was is not None and st.S_IMODE(was.st_mode) != known[folder][2]:
            sf.chmod(part, st.S_IMODE(was.st_mode))
        try:
            sf.posix_rename(part, remote)
        except OSError:                                   # a server without this extension
            if was is not None:
                sf.remove(remote)
            sf.rename(part, remote)
    except BaseException:
        with contextlib.suppress(Exception):
            sf.remove(part)
        raise


class Remote:
    def __init__(self, transport, sftp=None):
        self.tr, self.sf = transport, sftp
        self.via = "sftp" if sftp is not None else "scp"

    def is_dir(self, path: str) -> bool | None:
        if self.sf is not None:
            try:
                return st.S_ISDIR(self.sf.stat(path).st_mode or 0)
            except IOError:
                return None
        code, out, _, _ = self.tr.exec(f"if [ -d {scpmod._q(path)} ]; then echo D; elif [ -e {scpmod._q(path)} ]; then echo F; fi", 20)
        o = out.decode().strip()
        return True if o == "D" else (False if o == "F" else None)

    def listdir(self, path: str) -> list[dict]:
        if self.sf is not None:
            return [{"name": a.filename, "dir": st.S_ISDIR(a.st_mode or 0), "size": a.st_size or 0} for a in self.sf.listdir_attr(path)]
        return scpmod.listdir(self.tr, path)["entries"]

    def mkdir_p(self, path: str) -> None:
        if self.sf is not None:
            parts, cur = path.strip("/").split("/"), "/" if path.startswith("/") else ""
            for part in parts:
                cur = posixpath.join(cur, part) if cur else part
                try:
                    self.sf.stat(cur)
                except IOError:
                    self.sf.mkdir(cur)
            return
        code, _, err, _ = self.tr.exec(f"mkdir -p -- {scpmod._q(path)}", 30)
        if code != 0:
            raise IOError(err.decode(errors="replace").strip() or f"cannot create {path}")

    def mkdir(self, path: str) -> None:
        """A folder whose parent is there."""
        if self.sf is None:
            return self.mkdir_p(path)
        try:
            self.sf.mkdir(path)
        except IOError:
            if self.is_dir(path) is not True:
                raise

    def get(self, remote: str, local: str, cb=None) -> int:
        """Into a file beside it first: when the line breaks, the file that was there is still whole."""
        part = f"{local}{PART}"
        try:
            n = self._get(remote, part, cb)
            os.replace(part, local)
            return n
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(part)
            raise

    def _get(self, remote: str, local: str, cb=None) -> int:
        if self.sf is not None:
            self.sf.get(remote, local, callback=cb)
            return os.path.getsize(local)
        done = [0]
        with open(local, "wb") as fh:
            def w(b):
                fh.write(b)
                done[0] += len(b)
                if cb:
                    cb(done[0], 0)
            scpmod.get(self.tr, remote, w)
        return done[0]

    def put(self, local: str, remote: str, cb=None, replace: bool = True) -> int:
        size = os.path.getsize(local)
        if self.sf is not None:
            if not replace and size < BIG:
                self.sf.put(local, remote, callback=cb)
                return size
            with landing(self.sf, remote, size) as path:
                self.sf.put(local, path, callback=cb)
            return size
        sent = [0]
        with open(local, "rb") as fh:
            def chunks():
                while True:
                    b = fh.read(262144)
                    if not b:
                        return
                    sent[0] += len(b)
                    if cb:
                        cb(sent[0], size)
                    yield b
            scpmod.put(self.tr, chunks(), size, remote)
        return size


# ====================================================================== plan + run
def plan(direction: str, remote: Remote, items: list[str], dest: str) -> list[tuple[str, str, bool]]:
    """-> [(src, dst, is_dir)] with folders expanded recursively (directories first so they can be created)."""
    out: list[tuple[str, str, bool]] = []
    if direction == "upload":
        for it in items:
            p = Path(it)
            base = posixpath.join(dest, p.name)
            if p.is_dir():
                out.append((str(p), base, True))
                for root, dirs, files in os.walk(p):
                    rel = Path(root).relative_to(p).as_posix()
                    rdir = base if rel == "." else posixpath.join(base, rel)
                    for d in sorted(dirs):
                        out.append((os.path.join(root, d), posixpath.join(rdir, d), True))
                    for f in sorted(files):
                        out.append((os.path.join(root, f), posixpath.join(rdir, f), False))
            elif p.is_file():
                out.append((str(p), base, False))
            else:
                raise FileNotFoundError(it)
    else:
        def walk(rpath: str, lpath: str):
            out.append((rpath, lpath, True))
            taken: list[str] = []
            for e in sorted(remote.listdir(rpath), key=lambda x: x["name"]):
                if e["name"] in (".", ".."):
                    continue
                here = guard.local_name(e["name"], taken)
                taken.append(here)
                rp, lp = posixpath.join(rpath, e["name"]), os.path.join(lpath, here)
                if e["dir"]:
                    walk(rp, lp)
                else:
                    out.append((rp, lp, False))
        tops: list[str] = []
        for it in items:
            name = guard.local_name(posixpath.basename(it.rstrip("/")) or "root", tops)
            tops.append(name)
            lp = os.path.join(dest, name)
            isd = remote.is_dir(it)
            if isd is None:
                raise FileNotFoundError(it)
            if isd:
                walk(it, lp)
            else:
                out.append((it, lp, False))
    return out


def conflicts(direction: str, remote: Remote, jobs: list[tuple[str, str, bool]]) -> list[str]:
    files = [dst for _, dst, isd in jobs if not isd]
    if direction == "download":
        return [dst for dst in files if os.path.exists(dst)]
    per_folder = collections.Counter(posixpath.dirname(d) for d in files)
    there: dict[str, set] = {}
    if remote.sf is not None:                          # many files for one folder: one look at the folder, not one question for each file
        for folder, n in per_folder.items():
            if n > 3:
                try:
                    there[folder] = {a.filename for a in remote.sf.listdir_attr(folder)
                                     if not st.S_ISDIR(a.st_mode or 0) and not (st.S_ISLNK(a.st_mode or 0) and remote.is_dir(posixpath.join(folder, a.filename)))}
                except IOError:
                    there[folder] = set()              # not there yet
    return [d for d in files if (posixpath.basename(d) in there[posixpath.dirname(d)] if posixpath.dirname(d) in there else remote.is_dir(d) is False)]


WORKERS = 6                    # SFTP channels for many files. A server allows 10 sessions in one connection


def _more(remote: Remote, n: int) -> list[Remote]:
    """Further channels in the same connection, as many as the server gives."""
    out = [remote]
    client = getattr(remote.tr, "client", None)
    while remote.sf is not None and client is not None and len(out) < n:
        try:
            out.append(Remote(remote.tr, client.open_sftp()))
        except Exception:
            break
    return out


def run(direction: str, remote: Remote, jobs: list[tuple[str, str, bool]], progress=None, replace: bool = False) -> dict:
    files = [j for j in jobs if not j[2]]
    total = len(files)
    t0, nbytes, done = time.time(), 0, 0
    made: set[str] = set()
    for _, dst, isd in jobs:                            # folders first, parents before children
        if isd and direction == "upload":
            if posixpath.dirname(dst) in made:
                remote.mkdir(dst)
            else:
                remote.mkdir_p(dst)
            made.add(dst)
        elif isd:
            os.makedirs(dst, exist_ok=True)
    lock = threading.Lock()
    queue = collections.deque(files)
    failed: list[BaseException] = []

    def work(r: Remote) -> None:
        nonlocal nbytes, done
        while not failed:
            with lock:
                if not queue:
                    return
                src, dst, _ = queue.popleft()
                if progress:
                    progress({"file": src, "dest": dst, "done": done, "total": total, "bytes": nbytes, "status": "running"})
            try:
                if direction == "upload":
                    n = r.put(src, dst, replace=replace)
                else:
                    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
                    n = r.get(src, dst)
            except BaseException as e:                  # noqa: BLE001 - told to the user below
                failed.append(e)
                return
            with lock:
                nbytes += n
                done += 1
    remotes = _more(remote, min(WORKERS, total // 4 + 1))
    try:
        threads = [threading.Thread(target=work, args=(r,), daemon=True) for r in remotes[1:]]
        for t in threads:
            t.start()
        work(remote)
        for t in threads:
            t.join()
    finally:
        for r in remotes[1:]:
            r.sf.close()
    if failed:
        raise failed[0]
    secs = round(time.time() - t0, 2)
    if progress:
        progress({"file": "", "done": done, "total": total, "bytes": nbytes, "status": "done", "seconds": secs})
    return {"files": done, "folders": len(jobs) - total, "bytes": nbytes, "seconds": secs, "via": remote.via}
