"""Realistic local-RAG fixtures: PROD-style runbooks in every supported format, written the way real tools write them
(reportlab compressed multi-page PDF, python-docx, openpyxl, python-pptx), plus a scanned image-only PDF and a golden
question set (question -> document + literal answer text that must be retrieved)."""
from __future__ import annotations

from pathlib import Path

GOLDEN = [
    # (question, expected doc file, literal answer fragment that must appear in a top-3 excerpt)
    ("how do I recover fileserver6 crashloopbackoff on alpha", "ALPHA_k8s1_operations_runbook.pdf", "scale statefulset app-data-fileserver6"),
    ("patroni genericdb failover candidate command", "CHARLIE_GenericDB_failover_MOP.docx", "patronictl -c /etc/patroni.yml failover --candidate genericdb-1"),
    ("which port does sec-access-mgmt keycloak admin use", "PROD_port_matrix.xlsx", "8443"),
    ("UPSTREAM FEEDER to PROD data flow file mediation ingest", "PROD_architecture_overview.pptx", "File Mediation ingests UPSTREAM FEEDER"),
    ("certificate expiry renew ingress tls secret", "ALPHA_k8s1_operations_runbook.pdf", "kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 delete secret app-tls-ingress"),
    ("delta GR site stopped flows expected", "delta_gr_site_notes.md", "DELTA is the GR site"),
    ("disk pressure evicted pods housekeeping var log", "node_housekeeping.log.txt", "journalctl --vacuum-size=500M"),
    ("rollback helm release bss-em", "CHARLIE_GenericDB_failover_MOP.docx", "helm rollback app-bss-em 41"),
    ("oidc login token expired kubelogin", "ALPHA_k8s1_operations_runbook.pdf", "kubectl oidc-login get-token"),
    ("who owns tunnel jump host bravo bastion port", "PROD_port_matrix.xlsx", "2222"),
]


def _pdf(path: Path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(path), pagesize=A4, pageCompression=1)
    pages = [
        ["ALPHA k8s1 operations runbook", "", "1. Daily checks", "Check node health, pod restarts and PVC usage on alpha9-11-k8s1.",
         "kubectl --context alpha9-11-k8s1-oidc get nodes -o wide", "kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 get pods"]
        + [f"Routine check item {i}: review dashboard panel {i} and note anomalies." for i in range(30)],
        ["2. Fileserver6 CrashLoopBackOff", "Symptom: app-data-fileserver6-0 restarts with exit code 137.",
         "Root cause: stale lock file after an unclean shutdown.", "Fix:",
         "kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 scale statefulset app-data-fileserver6 --replicas=0",
         "then scale statefulset app-data-fileserver6 back to 2 replicas and remove /var/lib/fs6/lock",
         "Verify: all fileserver6 pods 1/1 Running for 10 minutes."]
        + [f"Note {i}: keep an eye on the restart counter." for i in range(20)],
        ["3. Ingress certificate renewal", "When the ingress TLS certificate is close to expiry renew it:",
         "kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 delete secret app-tls-ingress",
         "cert-manager re-issues the secret within 2 minutes.", "", "4. OIDC login problems",
         "If kubectl says the token expired run: kubectl oidc-login get-token --oidc-issuer-url=https://idp.example/realms/prod",
         "then retry the command."],
    ]
    for lines in pages:
        y = 800
        for ln in lines:
            c.setFont("Helvetica-Bold" if ln[:2] in ("1.", "2.", "3.", "4.") or ln.startswith("ALPHA") else "Helvetica", 9)
            c.drawString(40, y, ln)
            y -= 13
        c.showPage()
    c.save()


def _scanned_pdf(path: Path):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (800, 600), "white")
    ImageDraw.Draw(im).text((40, 40), "SCANNED PAGE - text is only pixels", fill="black")
    im.save(path, "PDF")


def _docx(path: Path):
    import docx
    d = docx.Document()
    d.add_heading("CHARLIE GenericDB failover MOP", 0)
    d.add_heading("Pre-checks", 1)
    d.add_paragraph("Confirm replication lag is below 1 MB on both replicas.")
    d.add_heading("Failover", 1)
    d.add_paragraph("Promote the healthy replica:")
    d.add_paragraph("patronictl -c /etc/patroni.yml failover --candidate genericdb-1 --force")
    d.add_heading("Rollback of the application release", 1)
    d.add_paragraph("If app-bss-em misbehaves after failover: helm rollback app-bss-em 41 --kube-context charlie9-11-k8s1-oidc -n charlie9-prod-app-1131")
    t = d.add_table(rows=3, cols=2)
    for i, (a, b) in enumerate([("Step", "Owner"), ("Failover", "DB on-call"), ("Rollback", "Platform")]):
        t.cell(i, 0).text, t.cell(i, 1).text = a, b
    d.save(str(path))


def _xlsx(path: Path):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "ports"
    ws.append(["Service", "Namespace", "Port", "Protocol", "Owner"])
    rows = [("sec-access-mgmt keycloak admin", "alpha9-prod-app-1131", 8443, "HTTPS", "Security"),
            ("app-pm-server", "alpha9-prod-app-1131", 9090, "HTTP", "Platform"),
            ("bravo bastion jump host", "-", 2222, "SSH", "Network team"),
            ("genericdb", "charlie9-prod-app-1131", 5432, "TCP", "DB")]
    for r in rows:
        ws.append(list(r))
    wb.save(str(path))


def _pptx(path: Path):
    from pptx import Presentation
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "PROD architecture overview"
    s.placeholders[1].text = "File Mediation ingests UPSTREAM FEEDER records and hands them to the PROD processing pipeline"
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Sites"
    s.placeholders[1].text = "ALPHA and CHARLIE are non-production; BRAVO and DELTA are production"
    p.save(str(path))


def make(out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "ALPHA_k8s1_operations_runbook.pdf": _pdf, "CHARLIE_GenericDB_failover_MOP.docx": _docx, "PROD_port_matrix.xlsx": _xlsx,
        "PROD_architecture_overview.pptx": _pptx, "scanned_handover_notes.pdf": _scanned_pdf,
    }
    res = {}
    for name, fn in files.items():
        fn(out / name)
        res[name] = out / name
    (out / "delta_gr_site_notes.md").write_text(
        "# DELTA GR site notes\n\n## Expected state\n\nDELTA is the GR site: stopped File Mediation flows there are expected and are not an incident.\n\n"
        "## Switch-over\n\nOnly the duty manager can start DELTA flows during a declared disaster.\n", encoding="utf-8")
    filler = "\n".join(f"2026-12-1{i % 10}T0{i % 10}:00:00Z node-{i % 7} INFO housekeeping cycle {i} completed in {i % 13} s" for i in range(400))
    (out / "node_housekeeping.log.txt").write_text(
        filler + "\nDISK PRESSURE: pods evicted on node-3 because /var/log filled up. Fix: journalctl --vacuum-size=500M and rotate /var/log/containers.\n"
        + filler, encoding="utf-8")
    res["delta_gr_site_notes.md"] = out / "delta_gr_site_notes.md"
    res["node_housekeeping.log.txt"] = out / "node_housekeeping.log.txt"
    return res
