#!/usr/bin/env python3
"""Independent cross-check for Blood Petition.

A second implementation in Python of the template body builder (with the
same JSON escaping) and the FNV-1a 64 digest. It runs the Blood binary
against the court's Blood Mock (allow, deny, template error), then the
BG-01 negative battery: prohibited petitions driven at Mock through a
tallying proxy that counts every request it forwards, so a refusal is
proven by a count that does not move, not by an absence assumed. A
positive control passes through the same proxy before and after the
battery, so the counter itself is proven live. Then the BG-01-A
battery: the structural cases the SOL review named (an escaped
forbidden key, content after the root object, a duplicate key at a
nested level, an invalid literal, a broken array, a member that tries
to stand beside the envelope's own) earn their named refusals with the
count still unmoved, and all twelve registered operations pass through
the proxy while it records each request body, so the outbound method
is read from the wire, not from the spell's word. Finally the live
XRPL testnet proof runs again under the registered-operations shape,
and the node's answers are compared with an independent curl control
fetched by this script.

Usage: python3 petition.py check
Every line must read AGREE.
"""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MOCK = os.path.join(HERE, "..", "blood-mock", "blood_mock")
PETITION = os.path.join(HERE, "blood_petition")
PORT = 8797
PROXY_PORT = 8798
NODE = "http://s.altnet.rippletest.net:51234/"
ACCOUNT = "r4p5dvZ9qg4Uy5Ct8GZFDkqmvam52rvEML"


class CountingProxy:
    """A one-request-per-connection HTTP proxy that counts every
    request it forwards to the Mock server. The count is the
    evidence: a petition refused before the wire leaves the count
    unchanged, and the count is read, never assumed."""

    def __init__(self, listen_port, target_port):
        self.count = 0
        self.bodies = []
        self.lock = threading.Lock()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", listen_port))
        self.sock.listen(16)
        self.target_port = target_port
        self.thread = threading.Thread(target=self._serve, daemon=True)

    def start(self):
        self.thread.start()

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass

    def _serve(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(conn,),
                             daemon=True).start()

    @staticmethod
    def _read_message(conn):
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = conn.recv(65536)
            if not chunk:
                return None
            data += chunk
        head, _, rest = data.partition(b"\r\n\r\n")
        length = 0
        for line in head.split(b"\r\n")[1:]:
            if line.lower().startswith(b"content-length:"):
                length = int(line.split(b":", 1)[1].strip())
        while len(rest) < length:
            chunk = conn.recv(65536)
            if not chunk:
                break
            rest += chunk
        return head + b"\r\n\r\n" + rest[:length]

    def _handle(self, conn):
        try:
            conn.settimeout(15)
            request = self._read_message(conn)
            if request is None:
                return
            body = request.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in request else b""
            with self.lock:
                self.count += 1
                self.bodies.append(body)
            with socket.create_connection(("127.0.0.1", self.target_port),
                                          timeout=15) as up:
                up.sendall(request)
                response = self._read_message(up)
            if response is not None:
                conn.sendall(response)
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass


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
    proxy = CountingProxy(PROXY_PORT, PORT)
    try:
        line = server.stdout.readline().strip()
        assert line == f"MOCK listening on 127.0.0.1:{PORT} fixtures=1", line
        proxy.start()
        time.sleep(0.2)
        url = f"http://127.0.0.1:{PORT}/"
        proc = run_petition(["fixtures/policy-lab.txt", url, "account_info", "fixtures/template-account-info.json",
                             f"account={ACCOUNT}"])
        head = f"POSTED status=200 bytes={len(mock_body)} fnv1a64={fnv1a64(mock_body)} url={url}\n"
        results.append(report("mock post", proc.stdout == head + mock_body.decode() and proc.returncode == 0,
                              f"exit={proc.returncode} stdout={proc.stdout!r}"))
        proc = run_petition(["fixtures/policy-deny.txt", url, "server_info", "fixtures/template-server-info.json"])
        results.append(report("deny before wire", proc.stdout == f"DENY rule=cleartext_http url={url}\n"
                              and proc.returncode == 1, f"exit={proc.returncode} stdout={proc.stdout!r}"))
        proc = run_petition(["fixtures/policy-lab.txt", url, "account_info", "fixtures/template-account-info.json"])
        results.append(report("template error", proc.stdout == "TEMPLATE_ERROR missing=account\n"
                              and proc.returncode == 2, f"exit={proc.returncode} stdout={proc.stdout!r}"))

        # BG-01 negative battery. Every prohibited petition is
        # aimed at Mock through the tallying proxy. The control
        # POST passes first and moves the count to 1. Each
        # prohibited run must earn its named refusal, and the
        # count must still read 1 when the battery ends: zero of
        # the prohibited petitions reached the Mock server.
        purl = f"http://127.0.0.1:{PROXY_PORT}/"
        phead = f"POSTED status=200 bytes={len(mock_body)} fnv1a64={fnv1a64(mock_body)} url={purl}\n"
        proc = run_petition(["fixtures/policy-proxy.txt", purl, "account_info",
                             "fixtures/template-account-info.json", f"account={ACCOUNT}"])
        results.append(report("proxy control post",
                              proc.stdout == phead + mock_body.decode() and proc.returncode == 0
                              and proxy.count == 1,
                              f"exit={proc.returncode} count={proxy.count} stdout={proc.stdout!r}"))
        negatives = [
            ("op submit refused",
             ["fixtures/policy-proxy.txt", purl, "submit", "fixtures/template-account-info.json",
              f"account={ACCOUNT}"],
             "PETITION_ERROR op=submit\n"),
            ("op submit_multisigned refused",
             ["fixtures/policy-proxy.txt", purl, "submit_multisigned", "fixtures/template-account-info.json",
              f"account={ACCOUNT}"],
             "PETITION_ERROR op=submit_multisigned\n"),
            ("op unknown refused",
             ["fixtures/policy-proxy.txt", purl, "account_infox", "fixtures/template-account-info.json",
              f"account={ACCOUNT}"],
             "PETITION_ERROR op=account_infox\n"),
            ("param tx_blob refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-forbidden.json",
              f"account={ACCOUNT}"],
             "PARAM_ERROR forbidden=tx_blob\n"),
            ("param secret refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-secret.json",
              f"account={ACCOUNT}"],
             "PARAM_ERROR forbidden=secret\n"),
            ("param missing account refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-empty.json"],
             "PARAM_ERROR missing=account\n"),
            ("param unregistered key refused",
             ["fixtures/policy-proxy.txt", purl, "server_info", "fixtures/template-account-info.json",
              f"account={ACCOUNT}"],
             "PARAM_ERROR key=account\n"),
            ("param wrong kind refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-kind.json"],
             "PARAM_ERROR kind=account\n"),
            ("param nested method refused",
             ["fixtures/policy-proxy.txt", purl, "book_offers", "fixtures/template-nested-method.json"],
             "PARAM_ERROR forbidden=method\n"),
            ("param any-of group refused",
             ["fixtures/policy-proxy.txt", purl, "amm_info", "fixtures/template-empty.json"],
             "PARAM_ERROR missing=amm_account|account|asset\n"),
            ("over-ceiling limit refused",
             ["fixtures/policy-proxy.txt", purl, "server_info", "fixtures/template-server-info.json",
              "max_bytes=2097152"],
             "PETITION_ERROR max_bytes=2097152 ceiling=1048576\n"),
        ]
        for name, args, want in negatives:
            proc = run_petition(args)
            results.append(report(name, proc.stdout == want and proc.returncode == 2,
                                  f"exit={proc.returncode} stdout={proc.stdout!r} want={want!r}"))
        results.append(report("zero prohibited requests at Mock",
                              proxy.count == 1,
                              f"count={proxy.count} after {len(negatives)} prohibited petitions "
                              f"(the 1 is the control)"))
        # The counter is still live after the battery: one more
        # registered read passes and moves the count to 2.
        proc = run_petition(["fixtures/policy-proxy.txt", purl, "server_info",
                             "fixtures/template-server-info.json"])
        results.append(report("proxy still counts after battery",
                              proc.stdout == phead + mock_body.decode() and proc.returncode == 0
                              and proxy.count == 2,
                              f"exit={proc.returncode} count={proxy.count} stdout={proc.stdout!r}"))

        # BG-01-A battery. The structural boundary cases the SOL
        # review named, driven at Mock through the same proxy.
        # Each earns its named refusal, and the count must not
        # move across any of them: zero of the structural cases
        # reached the Mock server. Then all twelve registered
        # operations pass through the proxy, and the body the
        # proxy recorded for each names the method the table
        # sent — the outbound method is read from the wire.
        base = proxy.count
        a_negatives = [
            ("escaped forbidden key refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-escaped-secret.json",
              f"account={ACCOUNT}"],
             "PARAM_ERROR forbidden=secret\n"),
            ("trailing content refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-trailing.json",
              f"account={ACCOUNT}"],
             "PARAM_ERROR shape\n"),
            ("nested duplicate key refused",
             ["fixtures/policy-proxy.txt", purl, "book_offers", "fixtures/template-dup-nested.json"],
             "PARAM_ERROR duplicate=currency\n"),
            ("bad literal refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-bad-literal.json"],
             "PARAM_ERROR shape\n"),
            ("bad array refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-bad-array.json"],
             "PARAM_ERROR shape\n"),
            ("envelope member refused",
             ["fixtures/policy-proxy.txt", purl, "account_info", "fixtures/template-envelope-member.json",
              f"account={ACCOUNT}"],
             "PARAM_ERROR forbidden=method\n"),
        ]
        for name, args, want in a_negatives:
            proc = run_petition(args)
            results.append(report(name, proc.stdout == want and proc.returncode == 2,
                                  f"exit={proc.returncode} stdout={proc.stdout!r} want={want!r}"))
        results.append(report("zero BG-01-A cases at Mock",
                              proxy.count == base,
                              f"count={proxy.count} base={base} after {len(a_negatives)} structural cases"))
        ops = [
            ("server_info", "fixtures/template-server-info.json", []),
            ("fee", "fixtures/template-server-info.json", []),
            ("validators", "fixtures/template-server-info.json", []),
            ("ledger", "fixtures/template-server-info.json", []),
            ("account_info", "fixtures/template-account-info.json", [f"account={ACCOUNT}"]),
            ("account_lines", "fixtures/template-account.json", [f"account={ACCOUNT}"]),
            ("account_objects", "fixtures/template-account.json", [f"account={ACCOUNT}"]),
            ("account_tx", "fixtures/template-account.json", [f"account={ACCOUNT}"]),
            ("account_nfts", "fixtures/template-account.json", [f"account={ACCOUNT}"]),
            ("book_offers", "fixtures/template-book-offers.json", []),
            ("amm_info", "fixtures/template-account.json", [f"account={ACCOUNT}"]),
            ("tx", "fixtures/template-tx.json", []),
        ]
        for op, template_file, extra in ops:
            seen = len(proxy.bodies)
            proc = run_petition(["fixtures/policy-proxy.txt", purl, op, template_file] + extra)
            method = None
            if len(proxy.bodies) > seen:
                try:
                    method = json.loads(proxy.bodies[-1])["method"]
                except Exception:  # noqa: BLE001 — an unparseable body is a failed proof
                    method = None
            results.append(report(f"op {op} sends its method",
                                  proc.stdout == phead + mock_body.decode() and proc.returncode == 0
                                  and method == op,
                                  f"exit={proc.returncode} method={method!r} stdout={proc.stdout!r}"))
        results.append(report("twelve operations counted at Mock",
                              proxy.count == base + 12,
                              f"count={proxy.count} base={base}"))
    finally:
        proxy.close()
        server.kill()

    # Live testnet: the Blood binary's answers against a curl control.
    template = open(os.path.join(HERE, "fixtures", "template-server-info.json")).read().strip()
    body, problem = build_body(template, [])
    assert problem == ""
    proc = run_petition(["fixtures/policy-testnet.txt", NODE, "server_info", "fixtures/template-server-info.json"])
    try:
        blood = json.loads(proc.stdout.split("\n", 1)[1])
        control = curl_rpc({"method": "server_info", "params": [json.loads(body)]})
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
    proc = run_petition(["fixtures/policy-testnet.txt", NODE, "account_info", "fixtures/template-account-info.json",
                         f"account={ACCOUNT}"])
    try:
        blood = json.loads(proc.stdout.split("\n", 1)[1])
        control = curl_rpc({"method": "account_info", "params": [json.loads(body)]})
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
