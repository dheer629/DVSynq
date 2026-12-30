"""Certificates: of an address (from this PC or through a host) and of the secrets of a Kubernetes namespace.

Only public parts are read. On a host, openssl prints names and dates; no key and no secret value is shown or sent."""
from __future__ import annotations

import ipaddress
import re
import shlex
import socket
import ssl
from datetime import datetime, timedelta, timezone

WARN_DAYS, CRIT_DAYS = 30, 7
HOST_RX = re.compile(r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9.\-]*[A-Za-z0-9])?$")
CERT_KEYS = ("tls.crt", "ca.crt", "server.crt", "client.crt", "ca.pem", "chain.pem", "fullchain.pem", "ca-bundle.crt")      # never a name that can hold a key


def address(text: str, port: int = 0) -> tuple[str, int]:
    """example.net, example.net:8443, https://example.net/x, [2001:db8::1]:443"""
    t = re.sub(r"^\w+://", "", (text or "").strip()).split("/")[0].split("?")[0]
    if m := re.match(r"^\[([0-9a-fA-F:.]+)\](?::(\d+))?$", t):
        host, p = m[1], m[2]
    elif t.count(":") > 1:
        host, p = t, None
    else:
        host, _, p = t.partition(":")
    if not is_ip(host):
        try:
            host = host.rstrip(".").encode("idna").decode() if not host.isascii() else host.rstrip(".")
        except UnicodeError:
            host = ""
        if not HOST_RX.match(host):
            raise ValueError("Enter a host name or address, for example example.net:443")
    n = int(p) if (p or "").isdigit() else 443 if not p else 0
    n = n if p else (port or 443)
    if not 0 < n < 65536:
        raise ValueError("The port must be between 1 and 65535")
    return host, n


def is_ip(h: str) -> bool:
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


# ------------------------------------------------------------------ one address
def fetch(host: str, port: int, name: str = "", timeout: float = 10) -> tuple[bytes, str]:
    """The chain a server sends (PEM), and what this PC thinks of it ("" = trusted)."""
    sni = name or ("" if is_ip(host) else host)
    loose = ssl._create_unverified_context()               # noqa: S323 - the certificate itself is what we want to see, also a bad one
    loose.check_hostname = False
    loose.verify_mode = ssl.CERT_NONE
    try:
        loose.set_ciphers("ALL:@SECLEVEL=0")
        loose.minimum_version = ssl.TLSVersion.MINIMUM_SUPPORTED
    except (ssl.SSLError, ValueError):
        pass
    try:
        with socket.create_connection((host, port), timeout) as s, loose.wrap_socket(s, server_hostname=sni or None) as t:
            try:
                raw = t.get_unverified_chain() if hasattr(t, "get_unverified_chain") else t._sslobj.get_unverified_chain()
                ders = [c if isinstance(c, bytes) else ssl.PEM_cert_to_DER_cert(c.public_bytes()) for c in raw]
            except Exception:                              # noqa: BLE001
                ders = [t.getpeercert(True)]
    except socket.gaierror as e:
        raise ValueError(f"The name {host} is not known here") from e
    except (TimeoutError, socket.timeout) as e:
        raise ValueError(f"{host}:{port} does not answer") from e
    except ConnectionRefusedError as e:
        raise ValueError(f"Nothing listens on {host}:{port}") from e
    except ssl.SSLError as e:
        raise ValueError(f"{host}:{port} answers, but not with TLS ({e.reason or e})") from e
    except OSError as e:
        raise ValueError(f"{host}:{port} cannot be reached: {e.strerror or e}") from e
    pem = "".join(ssl.DER_cert_to_PEM_cert(d) for d in ders if d).encode()
    trust = ""
    try:
        strict = ssl.create_default_context()
        strict.check_hostname = False                      # the name is checked below, with a better message
        with socket.create_connection((host, port), timeout) as s, strict.wrap_socket(s, server_hostname=sni or None):
            pass
    except ssl.SSLCertVerificationError as e:
        trust = e.verify_message or str(e)
    except OSError:
        trust = ""
    return pem, trust


def host_command(host: str, port: int, name: str = "") -> str:
    sni = name or ("" if is_ip(host) else host)
    at = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
    return (f"echo | timeout 15 openssl s_client -connect {shlex.quote(at)}" + (f" -servername {shlex.quote(sni)}" if sni else "") + " -showcerts 2>&1"
            " | grep -E '^-----|^[A-Za-z0-9+/=]{1,64}$|erify return code|errno|refused|gethostbyname|getaddrinfo|no peer|not found' | grep -v -E '^(closed|DONE|Server|Compression)'")


def from_host(text: str) -> tuple[bytes, str]:
    pem = "\n".join(re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", text or "", re.S))
    if not pem:
        for rx, why in ((r"command not found|not recognized", "openssl is not installed on this host"), (r"refused", "nothing listens there"), (r"timed out|errno=110", "the address does not answer"),
                        (r"getaddrinfo|gethostbyname|not known|resolve", "the name is not known on this host"), (r"errno", "the address cannot be reached")):
            if re.search(rx, text or "", re.I):
                raise ValueError(f"No certificate: {why}")
        raise ValueError("No certificate: the address does not answer in time or does not speak TLS")
    m = re.findall(r"erify return code: (\d+) \(([^)]*)\)", text)
    return pem.encode(), "" if not m or m[-1][0] == "0" else m[-1][1]


def _names(c) -> list[str]:
    from cryptography import x509
    try:
        san = c.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        return san.get_values_for_type(x509.DNSName) + [str(i) for i in san.get_values_for_type(x509.IPAddress)]
    except x509.ExtensionNotFound:
        return []
    except ValueError:
        return []


def _short(name) -> str:
    from cryptography.x509.oid import NameOID
    for oid in (NameOID.COMMON_NAME, NameOID.ORGANIZATIONAL_UNIT_NAME, NameOID.ORGANIZATION_NAME):
        if v := name.get_attributes_for_oid(oid):
            return str(v[0].value)
    return name.rfc4514_string() or "(no name)"


def covers(names: list[str], host: str) -> bool:
    h = host.lower().rstrip(".")
    if is_ip(h):
        return any(is_ip(n) and ipaddress.ip_address(n) == ipaddress.ip_address(h) for n in names)
    for n in (x.lower().rstrip(".") for x in names):
        if n == h or n.startswith("*.") and h.partition(".")[2] == n[2:] and h.partition(".")[0]:
            return True
    return False


def life(until: datetime, now: datetime) -> tuple[str, str]:
    """(level, words) for an expiry date."""
    d = (until - now) / timedelta(days=1)
    if d < 0:
        return "error", f"expired {_days(-d)} ago"
    return ("error" if d < CRIT_DAYS else "warn" if d < WARN_DAYS else "ok"), f"valid for {_days(d)}"


def _days(d: float) -> str:
    if d < 1:
        h = int(d * 24)
        return f"{h} hour{'s' if h != 1 else ''}" if h else "less than an hour"
    return f"{int(d)} day{'s' if int(d) != 1 else ''}"


def inspect(pem: bytes, host: str = "", trust: str = "", now: datetime | None = None, where: str = "this PC") -> dict:
    """Chain and findings, the most important first."""
    from cryptography import x509
    now = now or datetime.now(timezone.utc)
    certs = x509.load_pem_x509_certificates(pem)
    leaf, chain, found = certs[0], [], []

    def add(level, text, fix=""):
        found.append({"level": level, "text": text, "fix": fix})
    for i, c in enumerate(certs):
        lv, words = life(c.not_valid_after_utc, now)
        own = c.subject == c.issuer
        chain.append({"subject": _short(c.subject), "issuer": _short(c.issuer), "from": c.not_valid_before_utc.isoformat(), "until": c.not_valid_after_utc.isoformat(), "level": lv, "life": words,
                      "names": _names(c), "serial": f"{c.serial_number:X}", "sha256": c.fingerprint(_sha256()).hex(":").upper(), "self": own, "key": _key(c)})
        who = "The certificate" if i == 0 else f"The certificate of the authority {_short(c.subject)}"
        if lv != "ok":
            add(lv, f"{who} {'has ' + words if words.startswith('expired') else 'is ' + words}", "Renew it" if i == 0 else "Replace the chain that the server sends")
        if c.not_valid_before_utc > now:
            add("error", f"{who} is not valid before {c.not_valid_before_utc:%Y-%m-%d %H:%M} UTC", "Check the clock, or wait")
    names = chain[0]["names"]
    if host and not covers(names, host):
        cn = chain[0]["subject"]
        add("error", f"It is not made for {host}. " + (f"It is for {', '.join(names[:6])}{' …' if len(names) > 6 else ''}" if names else f"It has no list of names (only {cn}), and programs no longer accept that"),
            "Install the certificate of this name, or ask for one that includes it")
    if len(certs) == 1 and leaf.subject == leaf.issuer:
        add("warn", "It is self-signed: made by the server itself. Every client must be told to trust it")
    else:
        gap = False
        for a, b in zip(certs, certs[1:]):
            if a.issuer != b.subject or not _signed(a, b):
                gap = True
                add("error", f"The chain is broken: {_short(a.subject)} was signed by {_short(a.issuer)}, but the next certificate is {_short(b.subject)}", "Send the server certificate first, then each authority in order")
                break
        last = certs[-1]
        if not gap and last.issuer != last.subject and (len(certs) == 1 or trust) and re.search(r"local issuer|unable to verify|first certificate", trust):
            add("error", f"The authority {_short(last.issuer)} is not known on {where}, or the server does not send it", "Add the missing authority certificate to the server's chain, or the root to the trust store of the client")
    if trust and not any(f["level"] == "error" for f in found) and not (len(certs) == 1 and leaf.subject == leaf.issuer):
        add("warn", f"{where[:1].upper() + where[1:]} does not trust it: {trust}", "Add the root certificate to the trust store of the client")
    if (alg := getattr(leaf.signature_hash_algorithm, "name", "")) in ("md5", "sha1"):
        add("warn", f"It is signed with {alg.upper()}, which programs no longer accept")
    if chain[0]["key"].startswith("RSA") and int(chain[0]["key"].split()[1]) < 2048:
        add("warn", f"Its key is short ({chain[0]['key']})")
    found.sort(key=lambda f: ("error", "warn").index(f["level"]))
    return {"chain": chain, "findings": found, "level": found[0]["level"] if found else "ok", "trusted": not trust, "host": host}


def _sha256():
    from cryptography.hazmat.primitives.hashes import SHA256
    return SHA256()


def _signed(a, b) -> bool:
    try:
        a.verify_directly_issued_by(b)
        return True
    except (ValueError, TypeError):
        return False
    except Exception:                                      # noqa: BLE001 - InvalidSignature, unusual algorithms
        from cryptography.exceptions import UnsupportedAlgorithm
        import sys
        return isinstance(sys.exc_info()[1], UnsupportedAlgorithm)


def _key(c) -> str:
    try:
        k = c.public_key()
    except Exception:                                      # noqa: BLE001
        return "unknown key"
    n = type(k).__name__
    return f"RSA {k.key_size}" if "RSA" in n else f"EC {k.key_size}" if "Elliptic" in n or n.startswith("EC") else n.strip("_").replace("PublicKey", "")


# ------------------------------------------------------------------ the secrets of a namespace
def kube_commands(kubectl: str, namespace: str) -> dict[str, str]:
    keys = " ".join(f'"{k}"' for k in CERT_KEYS)
    tpl = '{{range .items}}{{$n := .metadata.name}}{{range $k, $v := .data}}{{if eq $k ' + keys + '}}{{$n}} {{$k}} {{$v}}{{"\\n"}}{{end}}{{end}}{{end}}'
    ing = '{{range .items}}{{$n := .metadata.name}}{{range .spec.tls}}{{$s := .secretName}}{{range .hosts}}USE Ingress {{$n}} {{$s}} {{.}}{{"\\n"}}{{end}}{{end}}{{end}}'
    prx = '{{range .items}}{{$n := .metadata.name}}{{with .spec.virtualhost}}{{$h := .fqdn}}{{with .tls}}{{with .secretName}}USE HTTPProxy {{$n}} {{.}} {{$h}}{{"\\n"}}{{end}}{{end}}{{end}}{{end}}'
    ns = f"-n {namespace}"
    return {"secrets": f"echo NOW $(date -u +%s); {kubectl} get secrets {ns} --field-selector type!=helm.sh/release.v1 -o go-template={shlex.quote(tpl)}"
            " | while read -r name key value; do echo \"CERT $name $key $(echo \"$value\" | base64 -d | openssl x509 -noout -subject -issuer -startdate -enddate -serial -ext subjectAltName 2>&1 | tr '\\n' '~')\"; done",
            "ingresses": f"{kubectl} get ingresses.networking.k8s.io {ns} -o go-template={shlex.quote(ing)}",
            "proxies": f"{kubectl} get httpproxies.projectcontour.io {ns} -o go-template={shlex.quote(prx)}"}


def _date(s: str) -> datetime | None:
    try:
        return datetime.strptime(re.sub(r"\s+", " ", s.strip()), "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def parse_secrets(text: str, uses: str = "") -> dict:
    """The lines of kube_commands -> {certs: [...], missing: [...]}, the most urgent first."""
    now = datetime.fromtimestamp(int(m[1]), timezone.utc) if (m := re.search(r"^NOW (\d+)", text or "", re.M)) else datetime.now(timezone.utc)
    use: dict[str, list] = {}
    for m in re.finditer(r"^USE (\w+) (\S+) (\S+) (\S+)\s*$", uses or "", re.M):
        use.setdefault(m[3].split("/")[-1], []).append({"kind": m[1], "name": m[2], "host": m[4]})
    out = []
    for m in re.finditer(r"^CERT (\S+) (\S+) (.*)$", text or "", re.M):
        name, key, f = m[1], m[2], m[3]
        ca = key.startswith(("ca", "chain"))
        end = _date(e[1]) if (e := re.search(r"notAfter=([^~]+)", f)) else None
        start = _date(e[1]) if (e := re.search(r"notBefore=([^~]+)", f)) else None
        cn = _cn(re.search(r"subject=\s*([^~]*)", f))
        row = {"secret": name, "key": key, "ca": ca, "subject": cn, "issuer": _cn(re.search(r"issuer=\s*([^~]*)", f)), "until": end.isoformat() if end else "", "names": re.findall(r"(?:DNS|IP Address):([^,~\s]+)", f),
               "uses": use.get(name, []) if not ca else [], "findings": [], "level": "ok", "life": "", "age": "warn", "serial": s[1] if (s := re.search(r"serial=(\w+)", f)) else ""}
        if not end:
            old = re.search(r"[Uu]nknown option|unknown option -ext|usage:", f)
            row["findings"].append({"level": "warn", "text": "openssl on this host is too old for this check (1.1.1 is needed)" if old else "This is no certificate, or it cannot be read"})
        else:
            lv, row["life"] = life(end, now)
            row["age"] = lv
            if lv != "ok":
                row["findings"].append({"level": lv, "text": row["life"][:1].upper() + row["life"][1:]})
            if start and start > now:
                row["findings"].append({"level": "error", "text": f"Not valid before {start:%Y-%m-%d %H:%M} UTC"})
            for u in row["uses"]:
                if not covers(row["names"], u["host"]):
                    row["findings"].append({"level": "error", "text": f"{u['kind']} {u['name']} uses it for {u['host']}, but it is " + (f"for {', '.join(row['names'][:4])}" if row["names"] else "without a list of names")})
        order = ("error", "warn", "ok")
        row["level"] = min((x["level"] for x in row["findings"]), key=order.index, default="ok")
        out.append(row)
    have = {r["secret"] for r in out if not r["ca"]}
    missing = [{"secret": s, **u} for s, us in use.items() if s not in have for u in us]
    out.sort(key=lambda r: (("error", "warn", "ok").index(r["level"]), r["until"] or "0", r["secret"]))
    return {"certs": out, "missing": missing, "now": now.isoformat()}


def _cn(m) -> str:
    s = m[1].strip() if m else ""
    return (c[1].strip() if (c := re.search(r"CN\s*=\s*([^,/~]+)", s)) else s) or ""
