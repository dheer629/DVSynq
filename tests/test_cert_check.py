"""cert_check: DVSynq computes certificate days-left itself (the live-model case C28 showed models misjudging dates)."""
import shutil
import subprocess

import pytest

from dvsynq.ai.logtools import cert_report, cert_script


def test_report_classifies_by_days_left():
    out = ("NOW=1798012800\n"                                                       # 2026-12-23 08:00 UTC
           "CERT|/c/prod-ingress.crt|Jan  1 00:00:00 2027 GMT|subject=CN = prod-ingress\n"
           "CERT|/c/grafana.crt|Jan 27 00:00:00 2028 GMT|subject=CN = grafana\n"
           "CERT|/c/old.pem|Dec  1 00:00:00 2026 GMT|subject=CN = old\n")
    r = cert_report(out, 30)
    assert [c["path"] for c in r["expiring"]] == ["/c/prod-ingress.crt"] and r["expiring"][0]["days_left"] == 8
    assert [c["path"] for c in r["expired"]] == ["/c/old.pem"] and r["expired"][0]["days_left"] < 0
    assert r["ok_count"] == 1 and r["ok"][0]["path"] == "/c/grafana.crt" and r["ok"][0]["days_left"] > 390
    assert "grafana" not in r["summary"]


@pytest.mark.skipif(not shutil.which("openssl") or not shutil.which("sh"), reason="needs openssl and a POSIX shell")
def test_script_reads_real_certificates(tmp_path):
    certs = tmp_path / "my certs"
    certs.mkdir()
    for name, days in (("short", 10), ("long", 400)):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", str(days), "-subj", f"/CN={name}",
                        "-keyout", str(tmp_path / f"{name}.key"), "-out", str(certs / f"{name}.crt")], check=True, capture_output=True)
    (certs / "notacert.pem").write_text("hello")
    out = subprocess.run(["sh", "-c", cert_script(str(certs) + ", /no/such/dir")], capture_output=True, text=True, timeout=60).stdout
    r = cert_report(out, 30)
    assert [c["subject"].split("=")[-1].strip() for c in r["expiring"]] == ["short"]
    assert r["expiring"][0]["days_left"] in (9, 10)
    assert r["ok_count"] == 1 and r["ok"][0]["days_left"] in (399, 400) and not r["expired"]
