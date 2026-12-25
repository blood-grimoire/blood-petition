<p align="center"><img src="assets/logo.png" alt="Blood Petition" width="280"></p>

# Blood Petition

**Status:** ✅ CAST — built and verified 2026-12-25
**Stance:** Open — Local. **Capabilities:** the first-party `pkg/http` package's declared set (`Clock`, `Fs`, `Net`, `Process`, `Random`, `Scheduler`) plus this spell's own `Fs` reads of the policy and template files and `Stdio`.
**Writing:** Communion (second batch). Petition speaks to COM-03, COM-06, COM-07, and COM-11. No COM gate is marked passed by this chapter; the battery stands 0/12.

A restricted HTTP POST for read operations that ride POST. XRPL JSON-RPC reads are POSTs, and this court classifies an operation by its semantics, not by its HTTP method. The adoption record rules it, and this chapter repeats it: the method is POST, the operations are reads, and the spell submits nothing — a mutation stands outside this spell's law, whatever a template says.

## The shape

The chain is Blood Reach's chain, unchanged: Vessel's parse, Gate's judgement, the policy as the transport configuration, the wire limit. Petition adds one piece: the body comes from a template file with `{{key}}` places, filled by `key=value` arguments. Every value is JSON-escaped as it enters the body. A value is data, and the escaping is what keeps it data. A place with no argument ends the run before the wire.

## Protocol

```
$ blood_petition fixtures/policy-lab.txt http://127.0.0.1:8797/ fixtures/template-account-info.json account=rTESTACT
POSTED status=200 bytes=112 fnv1a64=17289615322545489619 url=http://127.0.0.1:8797/
{"jsonrpc": "2.0", "id": 1, "result": {"echo": "blood-petition", "method": "server_info", "status": "success"}}

$ blood_petition fixtures/policy-lab.txt http://127.0.0.1:8797/ fixtures/template-account-info.json
TEMPLATE_ERROR missing=account

$ blood_petition fixtures/policy-testnet.txt http://s.altnet.rippletest.net:51234/ fixtures/template-server-info.json
POSTED status=200 bytes=1119 fnv1a64=... url=http://s.altnet.rippletest.net:51234/
{"result":{"info":{"build_version":"3.5.0", ... }}}
```

The full verdict set and the template rules stand in [SPELL.md](SPELL.md).

## Caller

`petition.py` is the independent cross-check. It ports the body builder and the digest to Python, runs the Blood binary against the court's Blood Mock, and then against the live XRPL testnet node, comparing the node's answers with an independent curl control fetched by the script itself.

- `python3 petition.py check` — every line must read AGREE

## Receipts (2026-12-25)

- `blood check` ok · `blood lint` 0 findings · `blood test` **7/7** (the shared chain's tests plus template substitution, JSON escaping, last-value-wins, and the two template errors)
- Binary: `blood_petition`, 1,754,944 bytes, native ELF
- Live run against Blood Mock on loopback: the account_info template POSTed and earned the fixture reply; the denying policy earned `DENY rule=cleartext_http` before the body was built; a missing key earned `TEMPLATE_ERROR missing=account`, exit 2, no wire contact
- Live run against the public XRPL testnet node (`s.altnet.rippletest.net:51234`, plain HTTP): `server_info` answered with build 3.5.0, and `account_info` for a public testnet account answered with its real account data
- Cross-check: `petition.py check` — **AGREE** on all six cases, including the live testnet answers against the curl control (build version; account, balance, and sequence)

## The law

Blood is early pre-alpha: no backward compatibility before 1.0, an ownership checker with known gaps, unaudited cryptography/TLS. Everything in this org is **laboratory work** — no keys, no payments, no production. Petition carries reads that ride POST, one bounded request per run, behind a policy that spoke first. It never signs and it submits nothing. Claims are only what the receipts show.
