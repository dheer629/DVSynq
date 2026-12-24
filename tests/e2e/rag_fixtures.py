"""Realistic local-RAG fixtures: PROD-style runbooks in every supported format, written the way real tools write them
(reportlab compressed multi-page PDF, python-docx, openpyxl, python-pptx), plus a scanned image-only PDF and a golden
question set (question -> document + literal answer text that must be retrieved)."""
from __future__ import annotations

from pathlib import Path

GOLDEN = [
    # (question, expected doc file, literal answer fragment that must appear in a top-3 excerpt)
    ("how do I recover shop-files crashloopbackoff on alpha", "ALPHA_k8s1_operations_runbook.pdf", "scale statefulset shop-files"),
    ("patroni shopdb failover candidate command", "CHARLIE_GenericDB_failover_MOP.docx", "patronictl -c /etc/patroni.yml failover --candidate shopdb-1"),
    ("which port does shop-login keycloak admin use", "PROD_port_matrix.xlsx", "8443"),
    ("WEB STORE to PROD data flow order sync ingest", "PROD_architecture_overview.pptx", "Order Sync ingests WEB STORE"),
    ("certificate expiry renew ingress tls secret", "ALPHA_k8s1_operations_runbook.pdf", "kubectl --context london-cluster1 -n london-shop-31 delete secret shop-ingress"),
    ("delta standby site stopped flows expected", "delta_standby_site_notes.md", "DELTA is the standby site"),
    ("disk pressure evicted pods housekeeping var log", "node_housekeeping.log.txt", "journalctl --vacuum-size=500M"),
    ("rollback helm release shop", "CHARLIE_GenericDB_failover_MOP.docx", "helm rollback shop 41"),
    ("oidc login token expired kubelogin", "ALPHA_k8s1_operations_runbook.pdf", "kubectl oidc-login get-token"),
    ("who owns tunnel jump host bravo bastion port", "PROD_port_matrix.xlsx", "2222"),
]


def _pdf(path: Path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(path), pagesize=A4, pageCompression=1)
    pages = [
        ["ALPHA k8s1 operations runbook", "", "1. Daily checks", "Check node health, pod restarts and PVC usage on london-11-k8s1.",
         "kubectl --context london-cluster1 get nodes -o wide", "kubectl --context london-cluster1 -n london-shop-31 get pods"]
        + [f"Routine check item {i}: review dashboard panel {i} and note anomalies." for i in range(30)],
        ["2. Fileserver6 CrashLoopBackOff", "Symptom: shop-files-0 restarts with exit code 137.",
         "Root cause: stale lock file after an unclean shutdown.", "Fix:",
         "kubectl --context london-cluster1 -n london-shop-31 scale statefulset shop-files --replicas=0",
         "then scale statefulset shop-files back to 2 replicas and remove /var/lib/fs6/lock",
         "Verify: all shop-files pods 1/1 Running for 10 minutes."]
        + [f"Note {i}: keep an eye on the restart counter." for i in range(20)],
        ["3. Ingress certificate renewal", "When the ingress TLS certificate is close to expiry renew it:",
         "kubectl --context london-cluster1 -n london-shop-31 delete secret shop-ingress",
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
    d.add_paragraph("patronictl -c /etc/patroni.yml failover --candidate shopdb-1 --force")
    d.add_heading("Rollback of the application release", 1)
    d.add_paragraph("If shop misbehaves after failover: helm rollback shop 41 --kube-context berlin-cluster1 -n berlin-shop-31")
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
    rows = [("shop-login keycloak admin", "london-shop-31", 8443, "HTTPS", "Security"),
            ("shop-metrics", "london-shop-31", 9090, "HTTP", "Platform"),
            ("bravo bastion jump host", "-", 2222, "SSH", "Network team"),
            ("shopdb", "berlin-shop-31", 5432, "TCP", "DB")]
    for r in rows:
        ws.append(list(r))
    wb.save(str(path))


def _pptx(path: Path):
    from pptx import Presentation
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "PROD architecture overview"
    s.placeholders[1].text = "Order Sync ingests WEB STORE records and hands them to the PROD processing pipeline"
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
    (out / "delta_standby_site_notes.md").write_text(
        "# DELTA standby site notes\n\n## Expected state\n\nDELTA is the standby site: stopped Order Sync flows there are expected and are not an incident.\n\n"
        "## Switch-over\n\nOnly the duty manager can start DELTA flows during a declared disaster.\n", encoding="utf-8")
    filler = "\n".join(f"2026-12-1{i % 10}T0{i % 10}:00:00Z node-{i % 7} INFO housekeeping cycle {i} completed in {i % 13} s" for i in range(400))
    (out / "node_housekeeping.log.txt").write_text(
        filler + "\nDISK PRESSURE: pods evicted on node-3 because /var/log filled up. Fix: journalctl --vacuum-size=500M and rotate /var/log/containers.\n"
        + filler, encoding="utf-8")
    res["delta_standby_site_notes.md"] = out / "delta_standby_site_notes.md"
    res["node_housekeeping.log.txt"] = out / "node_housekeeping.log.txt"
    return res
