# Blood Petition — the spell

**Status:** Cast

## Purpose

The spell carries one restricted HTTP POST. The spell exists for read operations that ride POST. XRPL JSON-RPC reads are POSTs. The court classifies an operation by its semantics, not by its HTTP method, and the adoption record rules it. This chapter repeats the rule in its own text: the method is POST, the operations are reads, and the spell is built and fenced for reads. A Petition body is a read. Any endpoint that would mutate state stands outside this spell's law, whatever a template says.

## Stance

- **Stance:** Open — Local.
- **Declared capabilities:** the first-party `pkg/http` package declares Clock, Fs, Net, Process, Random, and Scheduler. This spell's own source adds Fs reads of the policy file and the template file, and Stdio. The declared set is wide because the package's set is wide. The fact is reported, not hidden.
- **Enforced restriction:** three mechanisms bind this spell, and each is named. The Gate judgement runs before the body is built, and a DENY ends the run with no wire contact. The parsed policy becomes the `ClientFetchConfig`, so judge and client read the same document in the same run. The response limit is enforced by `pkg/http` while the body arrives.
- **Stated plainly:** the spell reads only the two files named in its arguments and posts only to the URL named in its second argument. Those are disciplines of this spell's code. The capability grant itself is the wide one above, and no narrower grant is claimed.

## Protocol

Usage: `blood_petition <policy-file> <url> <template-file> [key=value ...]`.

- `POSTED status=<s> bytes=<n> fnv1a64=<d> url=<u>`, then the body verbatim (lossy UTF-8). Exit 0. A status is reported, never judged.
- `DENY rule=<rule> url=<u>` — the Blood Gate verdict, verbatim. Exit 1. No request was built and no body was read from its file.
- `EXCEEDED limit=<max> len=<n> url=<u>`. Exit 1. No body is printed.
- `POST_ERROR url=<u>`. Exit 1. The transport failed.
- `TEMPLATE_ERROR missing=<key>`, `TEMPLATE_ERROR unclosed`, `TEMPLATE_ERROR file=<path>`. Exit 2. No wire contact happens after a template error.
- `POLICY_ERROR line=<n>`, `POLICY_ERROR file=<path>`. Exit 2, exactly as Blood Gate reports it.
- `PETITION_ERROR arg=<arg>`, `PETITION_ERROR usage`, `PETITION_ERROR max_bytes`. Exit 2.

The digest is FNV-1a 64 over the response body. The digest is a checksum. The digest is not a cryptographic hash.

## Templates

A template is a text file with `{{key}}` places. Each `key=value` argument fills its place. The special argument `max_bytes=<n>` sets the response limit (default 262144) and fills no place. A repeated key fills its place with the last value given.

A value enters the body as data. The spell JSON-escapes every value: quotes, backslashes, and control characters are escaped, and all other bytes pass through. The escaping is what keeps a value data inside the JSON body. A value is never an instruction to this spell.

A place with no argument is `TEMPLATE_ERROR missing=<key>`. A `{{` with no closing `}}` is `TEMPLATE_ERROR unclosed`. Both end the run before the wire.

## Limits

One URL, one template, one POST per run. The response body is held in memory and printed whole. The request timeout is 20 seconds. Plain HTTP only: this chapter's policies name a loopback Mock and one public testnet node in its plain-HTTP form, and `pkg/tls` stays unaudited and unused.

## Failure modes

- A denied destination earns no wire contact. The body is not even built.
- A template error earns no wire contact. The error names the missing key.
- A body past the limit earns EXCEEDED and no body. The spell never prints a truncated body as if it were whole.
- The spell never retries on its own. The spell never signs. The spell submits nothing: submission is a mutation, and mutations stand outside this spell.

## Communion battery

This spell speaks to COM-03 (destination policy), COM-06 (resource limits), COM-07 (response handling for read replies), and COM-11 (execution evidence). This chapter marks no COM gate passed. The battery stands 0/12 until a dedicated qualification run.
