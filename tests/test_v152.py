"""Bugs found with real outputs, logs and questions (1.1.52). The samples here are shaped like those outputs; the real ones are in tests/e2e/realdata_sweep.py."""
import asyncio
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from dvsynq.ai.agent import Agent
from dvsynq.ai.llm import LLMError

HERE = Path(__file__).resolve().parent
node = pytest.mark.skipif(not shutil.which("node"), reason="needs node")


def call(*cases):
    r = subprocess.run(["node", str(HERE / "devops_cases.js")], input=json.dumps(cases), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def table(text):
    return call(["parseTables", text])[0]


@node
def test_tables_that_were_not_recognised():
    free, lsof, lsblk = call(*[["parseTables", t] for t in (
        "              total        used        free      shared  buff/cache   available\nMem:           7821        2210        1103         112        4507        5213\nSwap:          2047           0        2047\n",
        "COMMAND  PID TID USER   FD      TYPE DEVICE SIZE/OFF NODE NAME\nsystemd    1     root  cwd       DIR    8,1     4096    2 /\nsshd     812     root    3u     IPv4  21034      0t0  TCP *:22 (LISTEN)\n",
        "NAME   MAJ:MIN RM  SIZE RO TYPE MOUNTPOINT\nsda      8:0    0   20G  0 disk \n├─sda1   8:1    0    1G  0 part /boot\n└─sda2   8:2    0   19G  0 part \n")])
    assert free[0]["head"][1:] == ["total", "used", "free", "shared", "buff/cache", "available"] and free[0]["rows"][1] == ["Swap:", "2047", "0", "2047", "", "", ""]
    assert lsof[0]["head"] == ["COMMAND", "PID", "TID", "USER", "FD", "TYPE", "DEVICE", "SIZE/OFF", "NODE", "NAME"] and lsof[0]["rows"][1][2] == "" and lsof[0]["rows"][1][-1] == "*:22 (LISTEN)"
    assert [r[-1] for r in lsblk[0]["rows"]] == ["", "/boot", ""]


@node
def test_the_first_line_is_data_when_there_are_no_names():
    ls, mount, du = call(*[["parseTables", t] for t in ("total 12\n-rw-r--r-- 1 ops ops  220 Jan  6  2024 a b.txt\ndrwxr-xr-x 2 ops ops 4096 Feb 11 09:12 logs\n",
                                                       "proc on /proc type proc (rw,nosuid)\ntmpfs on /run type tmpfs (rw,size=386136k,mode=755)\n", "8\t/srv/a\n120\t/srv/b c\n")])
    assert ls[0]["head"][-1] == "Name" and [r[-1] for r in ls[0]["rows"]] == ["a b.txt", "logs"]
    assert len(mount[0]["rows"]) == 2 and mount[0]["rows"][0][2] == "/proc"
    assert du[0]["rows"] == [["8", "/srv/a"], ["120", "/srv/b c"]]


@node
def test_several_tables_and_what_is_around_them():
    t = table("NAME                  READY   UP-TO-DATE   AVAILABLE   AGE\ndeployment.apps/web   2/2     2            2           90d\n\nNAME          TYPE        CLUSTER-IP   EXTERNAL-IP   PORT(S)   AGE\nservice/web   ClusterIP   10.96.0.12   <none>        80/TCP    90d\n")
    assert [x["head"][1] for x in t] == ["READY", "TYPE"] and t[1]["rows"][0][2] == "10.96.0.12"
    t = table("  UNIT         LOAD   ACTIVE SUB     DESCRIPTION\n  ssh.service  loaded active running OpenBSD Secure Shell server\n  cron.service loaded active running Regular background jobs\n\nLOAD   = Reflects whether the unit definition was properly loaded.\n\n2 loaded units listed.\n")
    assert len(t) == 1 and t[0]["head"] == ["UNIT", "LOAD", "ACTIVE", "SUB", "DESCRIPTION"] and t[0]["rows"][0][-1] == "OpenBSD Secure Shell server"
    t = table("Kernel IP routing table\nDestination     Gateway         Genmask         Flags Metric Ref    Use Iface\n0.0.0.0         192.0.2.1       0.0.0.0         UG    100    0        0 eth0\n192.0.2.0       0.0.0.0         255.255.255.0   U     100    0        0 eth0\n")
    assert t[0]["title"] == "Kernel IP routing table" and t[0]["head"][-1] == "Iface" and len(t[0]["rows"]) == 2


@node
def test_names_of_two_words():
    t = table("LAST SEEN   TYPE      REASON    OBJECT      MESSAGE\n2m11s       Warning   BackOff   pod/web-0   Back-off restarting failed container\n5s          Normal    Pulled    pod/web-0   Container image already present\n")
    assert t[0]["head"] == ["LAST SEEN", "TYPE", "REASON", "OBJECT", "MESSAGE"] and t[0]["rows"][1][0] == "5s"
    t = table("NAME    SCHEDULE      SUSPEND   ACTIVE   LAST SCHEDULE   AGE\nhello   */1 * * * *   False     0        <none>          10s\n")
    assert t[0]["rows"][0] == ["hello", "*/1 * * * *", "False", "0", "<none>", "10s"]


@node
def test_docker_stats_and_a_warning_above_the_table():
    t = table("CONTAINER ID   NAME      CPU %     MEM USAGE / LIMIT   MEM %     NET I/O       BLOCK I/O    PIDS\n3f2a1b9c8d7e   web       0.02%     12.4MiB / 7.6GiB    0.16%     1.2kB / 0B    0B / 12kB    5\n")
    assert t[0]["head"] == ["CONTAINER ID", "NAME", "CPU %", "MEM USAGE / LIMIT", "MEM %", "NET I/O", "BLOCK I/O", "PIDS"] and t[0]["rows"][0][3] == "12.4MiB / 7.6GiB"
    t = table("Warning: v1 Endpoints is deprecated in v1.33+; use discovery.k8s.io/v1 EndpointSlice\nNAME   ENDPOINTS       AGE\nweb    192.0.2.1:80    3d\n")
    assert t[0]["head"] == ["NAME", "ENDPOINTS", "AGE"] and len(t[0]["rows"]) == 1


@node
@pytest.mark.parametrize("title,values", [("AGE", ["45s", "2m11s", "90m", "3h", "3d4h", "21d", "1y20d"]), ("CREATED", ["30 seconds ago", "About a minute ago", "About an hour ago", "2 hours ago", "3 weeks ago", "4 months ago"]),
                                          ("STATUS", ["Up 5 seconds", "Up 3 minutes (healthy)", "Up 2 hours"]), ("SIZE", ["0B", "6.1kB", "77.8MB", "1.2GB (virtual 3GB)"]), ("LAST SEEN", ["5s", "2m", "3h"]), ("Month", ["Jan", "Feb", "Dec"])])
def test_sorting(title, values):
    n = call(*[["sortValue", v, title] for v in values])
    assert None not in n and n == sorted(n) and len(set(n)) == len(n)


@node
def test_context_and_namespace_only_from_the_kubectl_part():
    got = call(["kubeOf", "kubectl get pods | head -n 3"], ["kubeOf", "kubectl exec web-0 -c app -- sh -c 'echo -n hello'"], ["kubeOf", "kubectl --context lab -n shop get pods | grep -n web"], ["kubeOf", 'kubectl -n "shop" get pods'], ["kubeOf", "ls -n 3"], ["kubeOf", "kubectl api-resources --namespaced=true"])
    assert got == [["", "", True], ["", "", True], ["lab", "shop", True], ["", "shop", True], ["", "", False], ["", "", True]]


@node
def test_names_to_click():
    a, b, c, d, e = call(["names", "Got exception while serving to /192.0.2.84:50010"], ["names", "node-7/192.0.2.21:62260 connected"], ["names", "read hdfs://192.0.2.11:9000/logs/app.log:21876"], ["names", "pulled registry.example.net:5000/shop/web:4.12.0@sha256:" + "a" * 64 + " in 2s, see /var/log/app.log."],
                       ["kinds", "Warning BackOff pod/web-0 deployment.apps/web svc/web node/worker-1 /srv/pod/x"])
    assert a == [["ip", "192.0.2.84:50010"]] and b == [["ip", "192.0.2.21:62260"]] and not [x for x in c if x[0] == "image"]
    assert ["image", "registry.example.net:5000/shop/web:4.12.0@sha256:" + "a" * 64] in d and ["path", "/var/log/app.log"] in d
    assert e == [["pod", "web-0"], ["deployment", "web"], ["service", "web"], ["node", "worker-1"]]


@node
def test_errors_to_jump_to():
    yes = ["2026-01-02 SEVERE Can not get assembly information", "E0127 10:15:32.104 1 reflector.go:138] watch closed", "03-17 16:16:06.872  1702  2639 E ActivityManager: unknown type", "2 errors found", "connection refused"]
    no = ["0 errors, 0 warnings", "finished with no errors", "errors: 0", '"error": null', "Enabling unmasked SIMD FPU exception support... done.", "all good"]
    assert call(*[["isError", x] for x in yes + no]) == [True] * len(yes) + [False] * len(no)


@node
@pytest.mark.parametrize("question,task", [("Find all files larger than 100 MB in the current directory", "Find files"), ("show me the logs of my pod before it crashed", "Read the logs of a pod"), ("which process is listening on port 443", "See open ports"),
                                           ("extract a tar archive to a directory", "Unpack an archive"), ("synchronize a folder with a remote server", "Copy files to another host"), ("restart nginx service", "Start, stop or restart a service")])
def test_the_builder_understands_whole_sentences(question, task):
    assert task in call(["find", question])[0][:3]


def test_too_little_credit_is_not_the_same_as_none():
    from dvsynq.ai.llm import LLMClient
    c = LLMClient("openrouter", "https://openrouter.ai/api/v1", "", "x")
    for body, want in (('{"error":{"message":"Insufficient credits. Add more using https://openrouter.ai/settings/credits","code":402}}', "no credit left"),
                       ('{"error":{"message":"You requested up to 8000 tokens, but can only afford 1200","code":402}}', "can only afford 1200")):
        with pytest.raises(LLMError) as e:
            c._check(402, body)
        assert want in str(e.value) and "{" not in str(e.value)


def test_an_empty_ai_account_is_explained_once():
    class Client:
        provider, label, model, browser, base_url = "openrouter", "openrouter", "auto", False, ""
        asked = 0

        async def list_models(self):
            return [{"id": f"google/gemini-3.{i}-flash", "tools": True, "free": False, "vision": True, "ctx": 1_000_000} for i in range(4)] + [{"id": "some/model:free", "tools": True, "free": True, "vision": False, "ctx": 100_000}]

        async def chat(self, *_a, **_k):
            Client.asked += 1
            raise LLMError("openrouter HTTP 402: this account has no credit left.")

    with pytest.raises(LLMError) as e:
        asyncio.run(Agent.choose_model(Client(), "auto"))
    assert Client.asked == 1 and "no credit" in str(e.value) and "some/model:free" in str(e.value) and "may store" in str(e.value) and len(str(e.value)) < 300


def test_a_search_engine_that_refuses_is_not_nothing_found():
    from dvsynq.webtools import results_of
    hit = '<div><a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.net%2Fa&rut=1">A <b>page</b></a><a class="result__snippet" href="x">About &amp; more</a></div>'
    assert results_of(hit) == [{"title": "A page", "url": "https://example.net/a", "snippet": "About & more"}]
    assert results_of('<div class="no-results">No results found for x</div>') == []
    for page, status, why in (("<form id='challenge-form'>Unfortunately, bots use DuckDuckGo too.</form>", 200, "human"), ("", 202, "HTTP 202")):
        with pytest.raises(RuntimeError) as e:
            results_of(page, status)
        assert why in str(e.value) and "will not help" in str(e.value)
