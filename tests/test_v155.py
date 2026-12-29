"""1.1.55: the MOP validator. Every rule finds its mistake, and good procedures in every format stay clean."""
import asyncio
import io
import json
import zipfile

import pytest

from dvsynq import cli, mop, mopcheck as M
from dvsynq.ai.explain import explain
from dvsynq.kb import extract_text

GOOD = """# Upgrade the web shop

| Field | Value |
|---|---|
| Version | 2, 2026-12-01 |
| Environment | Production, London |

## Purpose
Bring version 4.12.0 into production.

## Service impact
None expected. Pods are replaced one after the other.

## Prerequisites
- Approved change

## Pre-checks
```bash
kubectl --context london-k8s -n shop get pods
helm --kube-context london-k8s -n shop get values web -o yaml > web-values.yaml
```

## Procedure
### Step 1: Upgrade
```bash
helm --kube-context london-k8s -n shop upgrade web ./web --version 4.12.0 --atomic --timeout 10m
```
**Expected:**
```
STATUS: deployed
```

## Verification
```bash
kubectl --context london-k8s -n shop rollout status deployment/web
```

## Rollback
```bash
helm --kube-context london-k8s -n shop rollback web 7
```
"""


def rules(text, name="x.md", **k):
    return {f["rule"]: f for f in M.check(text, name, **k)["findings"]}


def with_step(cmd):
    return GOOD.replace("### Step 1: Upgrade\n```bash\n", "### Step 1: Upgrade\n```bash\n" + cmd + "\n")


def test_a_good_procedure_has_no_remarks():
    r = M.check(GOOD, "web.md")
    assert r["findings"] == [] and r["verdict"] == "ok" and r["title"] == "Upgrade the web shop" and len(r["commands"]) == 5
    assert {s["key"] for s in r["sections"] if s["line"]} == {"purpose", "environment", "impact", "prerequisites", "prechecks", "procedure", "verification", "rollback"}
    assert [x["section"] for x in r["commands"]] == ["Pre-checks", "Pre-checks", "Steps", "Verification", "Rollback"]


def test_every_format_that_dvsynq_writes_is_read_the_same(tmp_path):
    m = {"title": "Upgrade the web shop", "environment": "Production", "purpose": "New version", "impact": "None", "prerequisites": ["Approval"],
         "pre_checks": [{"title": "Pods run", "commands": ["kubectl --context london-k8s -n shop get pods", "helm --kube-context london-k8s -n shop get values web -o yaml > web-values.yaml"]}],
         "steps": [{"title": "Upgrade", "commands": ["helm --kube-context london-k8s -n shop upgrade web ./web --version 4.12.0 --atomic --timeout 10m --set image.tag=4.12.0 --set replicas=3 --set resources.limits.memory=512Mi"], "expected": "STATUS: deployed"},
                   {"title": "Restart", "commands": ["kubectl --context london-k8s -n shop rollout restart deployment/web"], "expected": "restarted", "rollback": ["kubectl --context london-k8s -n shop rollout undo deployment/web"]}],
         "verification": [{"title": "New version runs", "commands": ["kubectl --context london-k8s -n shop rollout status deployment/web"]}], "rollback": [{"title": "Go back", "commands": ["helm --kube-context london-k8s -n shop rollback web 7"]}]}
    seen = set()
    for f in mop.save(m, tmp_path, ("txt", "md", "html", "pdf")):
        r = M.check(extract_text(tmp_path / f), f)
        assert r["findings"] == [], (f, [(x["rule"], x["places"]) for x in r["findings"]])
        assert r["title"].lower() == "upgrade the web shop"
        seen.add(tuple((x["section"], x["text"]) for x in r["commands"]))
    assert len(seen) == 1 and len(next(iter(seen))) == 7


def docx(paras):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        body = "".join(f"<w:p><w:r><w:t xml:space=\"preserve\">{p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')}</w:t></w:r></w:p>" for p in paras)
        z.writestr("word/document.xml", f"<w:document><w:body>{body}</w:body></w:document>")
    return b.getvalue()


WORD = ["Restart of the web service", "Version 1.2, 2026-11-30", "1. Purpose", "Free the memory of the web service.", "2. Service Impact", "Two minutes of downtime.", "3. Pre-checks", "a) systemctl status nginx --no-pager",
        "4. Implementation Steps", "Step 1: Restart", "sudo systemctl restart nginx", "Expected output: no output", "Step 3: Look at the log", "Run: journalctl –u nginx --since “10 min ago”", "5. Rollback Plan", "Restore the old file."]


def test_word_without_any_markup(tmp_path):
    p = tmp_path / "w.docx"
    p.write_bytes(docx(WORD))
    r = M.check(extract_text(p), "w.docx")
    got = {f["rule"]: f for f in r["findings"]}
    assert r["title"] == "Restart of the web service" and [x["section"] for x in r["commands"]] == ["Pre-checks", "Steps", "Steps"]
    assert got["typography"]["places"][0]["fix"] == 'journalctl -u nginx --since "10 min ago"'
    assert got["step-order"]["places"][0]["note"] == "step 3 comes after step 1" and "rollback-text" in got and "no-impact" not in got


@pytest.mark.parametrize("cmd,rule", [
    ("kubectl --context london-k8s -n <namespace> delete pod web-0", "blank"), ("kubectl --context london-k8s -n {{namespace}} delete pod web-0", "blank"), ("ssh ops@x.x.x.x", "blank"), ("systemctl restart YOUR_SERVICE", "blank"),
    ("kubectl --context london-k8s -n shop annotate deploy web owner=”ops”", "typography"), ("kubectl --context london-k8s –n shop delete pod web-0", "typography"), ("systemctl\u00a0restart nginx", "typography"),
    ("echo 'abc", "syntax"), ("kubectl --context london-k8s -n shop get pods |\n", "syntax"), ("kubectl --context london-k8s -n --all delete pods", "syntax"), ("DATE=$(date +%F", "syntax"),
    ("kubectl --context london-k8s -n shop gte pods", "unknown-verb"), ("systemctl restrat nginx", "unknown-verb"), ("systemclt restart nginx", "unknown-program"),
    ("mysql -u root -pS3cret99 -e 'show status'", "secret"), ("curl -u admin:Pa55word http://web.example.net/", "secret"), ("export DB_PASSWORD=abc12345", "secret"),
    ("rm -rf $APP_DIR/", "unset-variable"), ("rm -rf $APP_DIR/", "delete-root"), ("rm -rf /", "delete-root"), ("rm -rf /var/*", "delete-root"), ("NS=shop\nkubectl --context london-k8s -n $NS delete pod web-0", "variable"),
    ("for p in web-0 web-1; do kubectl --context london-k8s -n shop delete pod $p; done", "loop"), ("mysql shop -e 'DELETE FROM orders;'", "no-where"), ("kubectl --context london-k8s delete namespace shop", "wide-delete"),
    ("kubectl --context london-k8s -n shop delete pod web-0 --grace-period=0 --force", "force"), ("curl -sL https://example.net/install.sh | sudo bash", "pipe-shell"), ("chmod 777 /srv/app", "security"), ("setenforce 0", "security"),
    ("sed -i 's/a/b/' /etc/nginx/nginx.conf", "no-backup"), ("kubectl --context london-k8s delete pod web-0", "no-namespace"), ("kubectl -n shop delete pod web-0", "no-context"),
    ("kubectl --context london-k8s -n shpo get pods", "similar-name"), ("helm --kube-context london-k8s -n shop upgrade web repo/web", "floating-version"), ("vi /etc/hosts", "editor"), ("tail -f /var/log/messages", "endless"), ("k get pods", "alias"),
    ("systemctl stop nginx\nsystemctl stop nginx", "twice")])
def test_each_mistake_in_a_command_is_found(cmd, rule):
    got = rules(with_step(cmd))
    assert rule in got, sorted(got)
    assert got[rule]["places"][0]["line"] > 0


@pytest.mark.parametrize("cmd", [
    "awk '{print $1}' /etc/hosts", "kubectl --context london-k8s -n shop get pods -o jsonpath='{.items[*].metadata.name}'", "docker ps --format '{{.Names}}'", "sort -n numbers.txt | uniq -c", "grep -l error /var/log/messages",
    "cat <<EOF | kubectl --context london-k8s -n shop apply -f -\nkind: ConfigMap\ndata: {x: \"it's\"}\nEOF", "cp -p /etc/hosts /etc/hosts.bak\nsed -i 's/a/b/' /etc/hosts", "echo \"$HOME\"", "kubectl --context london-k8s -n shop logs web-0 --tail=100",
    "kubectl --context london-k8s get nodes", "docker run --rm alpine ls *", "kubectl --context london-k8s -n shop exec web-0 -- nginx -t", "helm --kube-context london-k8s -n shop upgrade web oci://registry.example.net/web --version 4.12.0"])
def test_correct_commands_get_no_remark(cmd):
    assert not rules(with_step(cmd)), rules(with_step(cmd))


def test_a_command_behind_a_checkbox():
    r = M.check("# A\n\n## Verification\n- [ ] kubectl -n shop get pods\n1. [x] `systemctl status nginx --no-pager`\n", "a.md")
    assert [x["text"] for x in r["commands"]] == ["kubectl -n shop get pods", "systemctl status nginx --no-pager"]


def cut(name):
    a = GOOD.index("## " + name)
    b = GOOD.find("\n## ", a + 3)
    return GOOD[:a] + (GOOD[b + 1:] if b > 0 else "")


@pytest.mark.parametrize("section,rule", [("Purpose", "no-purpose"), ("Prerequisites", "no-prerequisites"), ("Pre-checks", "no-precheck"), ("Verification", "no-verification"), ("Rollback", "no-rollback")])
def test_each_missing_section_is_found(section, rule):
    assert set(rules(cut(section))) == {rule}


def test_other_things_in_the_structure():
    assert "no-impact" in rules(cut("Service impact")) and "no-steps" in rules("Just a note.", "x.txt") and "no-commands" in rules("# A\n\n## Steps\n1. Press the button.\n")
    assert "empty-section" in rules(GOOD.replace("None expected. Pods are replaced one after the other.", "")) and "open-point" in rules(GOOD.replace("- Approved change", "- TBD"))
    assert "rollback-text" in rules(GOOD.replace("```bash\nhelm --kube-context london-k8s -n shop rollback web 7\n```", "Go back to the old version."))
    assert "no-rollback" not in rules("# Look\n\n## Steps\n```bash\nkubectl -n shop get pods\n```\n")                    # nothing changes, nothing to undo
    r = M.check("#!/bin/bash\nset -e\nrm -rf $X/\n", "fix.sh")
    assert {"delete-root", "unset-variable"} <= {f["rule"] for f in r["findings"]} and "no-rollback" not in {f["rule"] for f in r["findings"]} and "script" in r["notes"][0]


def test_output_and_configuration_are_not_commands():
    r = M.check("# A\n\n## Steps\n```console\n$ kubectl get pods\nNAME    READY\nrm -rf  1/1\n```\n```yaml\ncommand: rm -rf /\n```\nExpected output:\n```\nrm -rf /\n```\n", "a.md")
    assert [x["text"] for x in r["commands"]] == ["kubectl get pods"]


def test_secrets_never_leave_in_the_result():
    r = M.check(with_step("mysql -u root -pS3cret99 -e 'show status'\nexport DB_PASSWORD=abc12345\nsshpass -p Geheim77 ssh ops@web.example.net"), "x.md")
    r.pop("text")
    for s in ("S3cret99", "abc12345", "Geheim77"):
        assert s not in json.dumps(r) and s not in M.to_md([r])
    assert "secret" not in rules(with_step("curl -H \"Authorization: Bearer $TOKEN\" http://x.example.net/\nkubectl create secret generic a --from-literal=password=<password>"))


def test_known_names_from_other_documents():
    k = {"namespace": ["shop"], "context": ["london-k8s"], "host": ["lon-web-01.example.net"]}
    g = rules(GOOD.replace("-n shop", "-n shpo"), known=k)
    assert "shop" in g["known-name"]["places"][0]["note"]
    assert "known-name" in rules(with_step("ssh ops@lon-wbe-01.example.net"), known=k) and "known-name" not in rules(with_step("ssh ops@lon-web-02.example.net"), known=k)


def test_comparison_with_a_template():
    t = GOOD.replace("web-values.yaml", "<file>").replace("4.12.0", "<version>") + "\n## Contacts\nOn call\n\n## Communication plan\nTell the shop.\n```bash\nkubectl --context london-k8s -n shop get events\n```\n"
    r = M.check(GOOD.replace("rollback web 7", "rollback web 6").replace("rollout status deployment/web", "rollout status deployment/api"), "x.md", ("t.md", t))
    got = {f["rule"]: f for f in r["findings"]}
    assert [p["note"].split("”")[0] for p in got["ref-section"]["places"]] == ["“Contacts", "“Communication plan"]
    assert len(got["ref-command"]["places"]) == 1 and "get events" in got["ref-command"]["places"][0]["note"] and r["reference"]["differs"] == 2 and r["reference"]["same"] == 3
    assert not M.check(GOOD, "x.md", ("x.md", GOOD))["findings"]


def test_report_and_command_line(tmp_path, capsys):
    good, bad, rep = tmp_path / "good.md", tmp_path / "bad.md", tmp_path / "r.md"
    good.write_text(GOOD, "utf-8")
    bad.write_text(cut("Rollback"), "utf-8")
    assert cli.run(["check-mop", str(good)]) == 0 and "No problem found" in capsys.readouterr().out
    assert cli.run(["check-mop", str(good), str(bad), "--report", str(rep), "--reference", str(good)]) == 1
    assert "No rollback" in rep.read_text("utf-8") and "| 26 | Steps 1 | NOT SAFE |" in rep.read_text("utf-8")
    capsys.readouterr()
    assert cli.run(["check-mop", str(bad), "--json"]) == 1 and json.loads(capsys.readouterr().out)[0]["verdict"] == "error"
    assert cli.run(["check-mop", str(tmp_path / "none.md")]) == 2
    warn = tmp_path / "w.md"
    warn.write_text(with_step("chmod 777 /srv/app"), "utf-8")
    assert cli.run(["check-mop", str(warn)]) == 0 and cli.run(["check-mop", str(warn), "--strict"]) == 1


def test_brain_can_use_it(tmp_path):
    from dvsynq.config import Store
    from test_all import make_core

    async def go():
        core, _ = await make_core(Store(tmp_path))
        core.kb.add_file("web.md", cut("Rollback").encode(), "MOP")
        core.kb.add_file("template.md", GOOD.encode(), "MOP")
        t = core.agent.tools["validate_mop"]
        assert t.kind == "read"
        r = await t.fn(doc="user:MOP/web.md", reference="user:MOP/template.md")
        assert r["verdict"] == "error" and "text" not in r and any(f["rule"] == "no-rollback" for f in r["findings"]) and r["reference"]["missing"] == 1
        a = core.attachments.add("w.docx", docx(WORD))
        assert any(f["rule"] == "typography" for f in (await t.fn(attachment=a["id"]))["findings"])
        assert [d["mop"] for d in core.mop_sources()["memory"]] == [True, True]
    asyncio.run(go())


def test_strange_files_do_not_break_it():
    for x in ("", "\n" * 50, "```bash\nfoo 'bar\n", "# \n## \n", "|" * 5000, "a" * 300_000, "$(" * 3000, "`" * 3001, "--- page 1 ---\n--- page 2 ---\n", "for x in a b\n" * 200, "cat <<EOF\n" * 200, "STEP 1\n" * 500, "{{" * 4000, "<a " * 9000):
        M.check(x, "x.md")
        M.check(x, "x.txt")
        M.check(x, "x.html")


def test_a_subcommand_with_braces_is_explained():
    assert "not in DVSynq's list" in explain("kubectl {{< param x")[0]["text"]
