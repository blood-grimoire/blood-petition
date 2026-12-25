#!/usr/bin/env python3
"""Independent cross-check for Blood Petition.

A second implementation in Python of the template body builder (with the
same JSON escaping) and the FNV-1a 64 digest. It runs the Blood binary
against the court's Blood Mock (allow, deny, template error), then
against the live XRPL testnet node, and compares the node's answers with
an independent curl control fetched by this script.

Usage: python3 petition.py check
Every line must read AGREE.
"""

import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MOCK = os.path.join(HERE, "..", "blood-mock", "blood_mock")
PETITION = os.path.join(HERE, "blood_petition")
PORT = 8797
NODE = "http://s.altnet.rippletest.net:51234/"
ACCOUNT = "r4p5dvZ9qg4Uy5Ct8GZFDkqmvam52rvEML"


def fnv1a64(data: bytes) -> int:
    h = 14695981039346656037
    for b in data:
        h = ((h ^ b) * 1099511628211) % (1 << 64)
    return h


def json_escape(value: str) -> str:
    out = []
    for ch in value:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif o < 32:
            out.append(f"\\u00{o:02x}")
        else:
            out.append(ch)
    return "".join(out)


def build_body(template, pairs):
    """Returns (body, problem) with the spell's exact semantics."""
    out = []
    rest = template
    while True:
        open_i = rest.find("{{")
        if open_i < 0:
            out.append(rest)
            return "".join(out), ""
        out.append(rest[:open_i])
        after = rest[open_i + 2:]
        close_i = after.find("}}")
        if close_i < 0:
            return "".join(out), "unclosed"
        key = after[:close_i]
        found = None
        for k, v in pairs:
            if k == key:
                found = v
        if found is None:
            return "".join(out), f"missing:{key}"
        out.append(json_escape(found))
        rest = after[close_i + 2:]


def run_petition(args):
    return subprocess.run([PETITION] + args, capture_output=True, text=True, timeout=60)


def report(name, ok, detail=""):
    print(f"{'AGREE' if ok else 'DISAGREE'} {name}")
    if not ok and detail:
        print(f"  {detail}")
    return ok


def curl_rpc(body_obj):
    req = urllib.request.Request(NODE, data=json.dumps(body_obj).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def main():
    if len(sys.argv) != 2 or sys.argv[1] != "check":
        print("usage: python3 petition.py check")
        return 2
    results = []

    # The body builder agrees on a corpus, including hostile values.
    corpus = [
        ('{"a":"{{x}}"}', [("x", "1")], '{"a":"1"}', ""),
        ('{"a":"{{x}}"}', [("x", 'he said "hi"\\bye\n')], '{"a":"he said \\"hi\\"\\\\bye\\n"}', ""),
        ("v={{k}}", [("k", "first"), ("k", "second")], "v=second", ""),
        ('{"a":"{{nope}}"}', [("a", "1")], '{"a":"', "missing:nope"),
        ("open {{a", [("a", "1")], "open ", "unclosed"),
        ("no places", [], "no places", ""),
    ]
    ok = True
    for template, pairs, want_body, want_problem in corpus:
        body, problem = build_body(template, pairs)
        if (body, problem) != (want_body, want_problem):
            ok = False
            print(f"  corpus mismatch: {template!r} -> {(body, problem)!r} want {(want_body, want_problem)!r}")
    results.append(report("body builder corpus (python side)", ok))

    fixtures = json.load(open(os.path.join(HERE, "fixtures", "mock.json")))
    mock_body = fixtures["routes"][0]["body"].encode()
    server = subprocess.Popen([MOCK, os.path.join(HERE, "fixtures", "mock.json"), str(PORT)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        line = server.stdout.readline().strip()
        assert line == f"MOCK listening on 127.0.0.1:{PORT} fixtures=1", line
        time.sleep(0.2)
        url = f"http://127.0.0.1:{PORT}/"
        proc = run_petition(["fixtures/policy-lab.txt", url, "fixtures/template-account-info.json",
                             f"account={ACCOUNT}"])
        head = f"POSTED status=200 bytes={len(mock_body)} fnv1a64={fnv1a64(mock_body)} url={url}\n"
        results.append(report("mock post", proc.stdout == head + mock_body.decode() and proc.returncode == 0,
                              f"exit={proc.returncode} stdout={proc.stdout!r}"))
        proc = run_petition(["fixtures/policy-deny.txt", url, "fixtures/template-server-info.json"])
        results.append(report("deny before wire", proc.stdout == f"DENY rule=cleartext_http url={url}\n"
                              and proc.returncode == 1, f"exit={proc.returncode} stdout={proc.stdout!r}"))
        proc = run_petition(["fixtures/policy-lab.txt", url, "fixtures/template-account-info.json"])
        results.append(report("template error", proc.stdout == "TEMPLATE_ERROR missing=account\n"
                              and proc.returncode == 2, f"exit={proc.returncode} stdout={proc.stdout!r}"))
    finally:
        server.kill()

    # Live testnet: the Blood binary's answers against a curl control.
    template = open(os.path.join(HERE, "fixtures", "template-server-info.json")).read().strip()
    body, problem = build_body(template, [])
    assert problem == ""
    proc = run_petition(["fixtures/policy-testnet.txt", NODE, "fixtures/template-server-info.json"])
    try:
        blood = json.loads(proc.stdout.split("\n", 1)[1])
        control = curl_rpc(json.loads(body))
        ok = (proc.returncode == 0
              and blood["result"]["status"] == "success"
              and blood["result"]["info"]["build_version"] == control["result"]["info"]["build_version"])
        detail = f"exit={proc.returncode} blood_build={blood['result']['info'].get('build_version')} control_build={control['result']['info'].get('build_version')}"
    except Exception as e:  # noqa: BLE001 — the check reports, never hides
        ok, detail = False, f"live server_info failed to parse: {e}"
    results.append(report("live testnet server_info", ok, detail))

    template = open(os.path.join(HERE, "fixtures", "template-account-info.json")).read().strip()
    body, problem = build_body(template, [("account", ACCOUNT)])
    assert problem == ""
    proc = run_petition(["fixtures/policy-testnet.txt", NODE, "fixtures/template-account-info.json",
                         f"account={ACCOUNT}"])
    try:
        blood = json.loads(proc.stdout.split("\n", 1)[1])
        control = curl_rpc(json.loads(body))
        b, c = blood["result"]["account_data"], control["result"]["account_data"]
        ok = (proc.returncode == 0 and blood["result"]["status"] == "success"
              and (b["Account"], b["Balance"], b["Sequence"]) == (c["Account"], c["Balance"], c["Sequence"]))
        detail = f"blood={b['Account']},{b['Balance']},{b['Sequence']} control={c['Account']},{c['Balance']},{c['Sequence']}"
    except Exception as e:  # noqa: BLE001
        ok, detail = False, f"live account_info failed to parse: {e}"
    results.append(report("live testnet account_info", ok, detail))

    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
