# Blood Petition — the spell

**Status:** Cast

## Purpose

The spell carries one restricted HTTP POST. The spell exists for read operations that ride POST. XRPL JSON-RPC reads are POSTs. The court classifies an operation by its semantics, not by its HTTP method, and the adoption record rules it. This chapter repeats the rule in its own text: the method is POST, the operations are reads, and the spell is built and fenced for reads. A Petition body is a read. Any endpoint that would mutate state stands outside this spell's law, whatever a template says.

The operation stands in a registered table inside the spell. The caller names an operation. The table names twelve reads and nothing else. The spell builds the JSON-RPC envelope itself from the parsed params tree, so the method on the wire is the table's word, never the caller's text and never the template's text. The SOL audit named the earlier shape as finding BG-01: the destination was judged and the operation was not, and a template could carry any method to an allowed destination. The table is the fix. A later review reopened the item as BG-01-A: the shape check scanned the params text without parsing it, so escaped key spellings, trailing content, and nested duplicate keys stood outside its guarantee, and the envelope spliced the caller's raw text. The structural parser below is that fix. This chapter's classification follows the enforcement: Petition is an enforced read-only client, and the enforcement is the structural parse, the registered table, the schema check, and the Gate, each named below.

## Stance

- **Stance:** Open — Local.
- **Declared capabilities:** the first-party `pkg/http` package declares Clock, Fs, Net, Process, Random, and Scheduler. This spell's own source adds Fs reads of the policy file and the template file, and Stdio. The declared set is wide because the package's set is wide. The fact is reported, not hidden.
- **Enforced restriction:** five mechanisms bind this spell, and each is named. The operation must stand in the registered table; an unregistered operation ends the run before the Gate judgement. The Gate judgement runs before the body is built, and a DENY ends the run with no wire contact. The parsed policy becomes the `ClientFetchConfig`, so judge and client read the same document in the same run. The filled params are parsed by a restricted structural parser inside the spell — exactly one JSON object, escapes decoded, duplicate keys refused at every depth, trailing content refused — and the parsed tree must pass the schema check against the operation's registered schema; a parse or shape failure ends the run before the wire. The envelope is built from the parsed tree and serialized once, its method the registered spec's name. The response limit is enforced by `pkg/http` while the body arrives, and the limit itself stands under a compiled-in operator ceiling.
- **Stated plainly:** the spell reads only the two files named in its arguments and posts only to the URL named in its second argument. Those are disciplines of this spell's code. The capability grant itself is the wide one above, and no narrower grant is claimed.

## Protocol

Usage: `blood_petition <policy-file> <url> <op> <template-file> [key=value ...]`.

- `POSTED status=<s> bytes=<n> fnv1a64=<d> url=<u>`, then the body verbatim (lossy UTF-8). Exit 0. A status is reported, never judged.
- `DENY rule=<rule> url=<u>` — the Blood Gate verdict, verbatim. Exit 1. No request was built and no body was read from its file.
- `EXCEEDED limit=<max> len=<n> url=<u>`. Exit 1. No body is printed.
- `POST_ERROR url=<u>`. Exit 1. The transport failed.
- `TEMPLATE_ERROR missing=<key>`, `TEMPLATE_ERROR unclosed`, `TEMPLATE_ERROR file=<path>`. Exit 2. No wire contact happens after a template error.
- `PARAM_ERROR missing=<key>`, `PARAM_ERROR key=<key>`, `PARAM_ERROR kind=<key>`, `PARAM_ERROR duplicate=<key>`, `PARAM_ERROR forbidden=<key>`, `PARAM_ERROR shape`. Exit 2. The filled params failed the operation's registered schema. No wire contact happens after a param error.
- `POLICY_ERROR line=<n>`, `POLICY_ERROR file=<path>`. Exit 2, exactly as Blood Gate reports it.
- `PETITION_ERROR arg=<arg>`, `PETITION_ERROR usage`, `PETITION_ERROR max_bytes`. Exit 2.
- `PETITION_ERROR op=<op>`. Exit 2. The named operation stands outside the registered table.
- `PETITION_ERROR max_bytes=<n> ceiling=1048576`. Exit 2. The limit argument stands past the operator ceiling.

The digest is FNV-1a 64 over the response body. The digest is a checksum. The digest is not a cryptographic hash.

## The registered operations

The table holds twelve reads: `server_info`, `account_info`, `account_lines`, `account_objects`, `account_tx`, `account_nfts`, `book_offers`, `amm_info`, `tx`, `ledger`, `fee`, and `validators`. Each entry carries a params schema: the required keys, an any-of group where the operation offers alternatives (`amm_info` asks for one of `amm_account`, `account`, or `asset`), and the allowed top-level keys with the kind of value each key takes (string, number, boolean, object, array, or any).

The filled params are parsed before any schema judgement, by a restricted structural parser inside the spell. The parser reads exactly one JSON object: malformed JSON refuses as `shape`, content after the root object refuses as `shape`, and a repeated key refuses as `duplicate=<key>` at whatever depth it stands. String escapes decode during the parse, so a key is judged by the name it spells: an escaped spelling of a forbidden key is the forbidden key, and an escaped quote inside a value stays a value. Nesting past one hundred levels refuses as `shape`. The schema check then judges the parsed tree, refusing, in this order: a forbidden key at any depth (`method`, `tx_blob`, `secret`, `seed`, `passphrase`, `master_key`, `regular_key`, `signing_key`); a top-level key outside the allowed set; a value of the wrong kind; a repeated top-level key; a missing required key; and an any-of group with no member present. The check judges the key set and the value kinds. The values themselves are the node's to judge.

`submit` and `submit_multisigned` are refused as unregistered operations, by the same verdict as any unknown name. No mutation operation enters the table without a source change and a review.

## Templates

A template is a text file holding the operation's params object, with `{{key}}` places. Each `key=value` argument fills its place. The spell builds the envelope from the parsed tree — the method member holds the registered table's name for the operation, the params member holds the tree — and serializes the envelope once, so the wire carries `{"method":"<the table's name>","params":[<the parsed params>]}` and no caller text enters it except through the tree. The special argument `max_bytes=<n>` sets the response limit (default 262144) and fills no place. A repeated key fills its place with the last value given.

A value enters the body as data. The spell JSON-escapes every value: quotes, backslashes, and control characters are escaped, and all other bytes pass through. The escaping is what keeps a value data inside the JSON body. A value is never an instruction to this spell.

A place with no argument is `TEMPLATE_ERROR missing=<key>`. A `{{` with no closing `}}` is `TEMPLATE_ERROR unclosed`. Both end the run before the wire.

## Limits

One URL, one operation, one template, one POST per run. The response body is held in memory and printed whole. The request timeout is 20 seconds. The response limit defaults to 262144 bytes and never exceeds the operator ceiling of 1 MiB, compiled into the spell (BG-05). The ceiling is the house number: Blood Measure caps at 1 MiB and the spellbook MCP caps a run at 1 MiB. A caller may request a smaller limit. A request past the ceiling earns a refusal with the ceiling named. The spell never clamps an over-ceiling request down and serves it in silence. Plain HTTP only: this chapter's policies name a loopback Mock and one public testnet node in its plain-HTTP form, and `pkg/tls` stays unaudited and unused.

## Failure modes

- An unregistered operation earns no Gate judgement, no template read, and no wire contact. The refusal names the operation.
- A denied destination earns no wire contact. The body is not even built.
- A template error earns no wire contact. The error names the missing key.
- A param shape failure earns no wire contact. The error names the key or the shape.
- A body past the limit earns EXCEEDED and no body. The spell never prints a truncated body as if it were whole.
- The spell never retries on its own. The spell never signs. The spell submits nothing: submission is a mutation, and mutations stand outside the registered table.

## Communion battery

This spell speaks to COM-03 (destination policy), COM-06 (resource limits), COM-07 (response handling for read replies), and COM-11 (execution evidence). This chapter marks no COM gate passed. The battery stands 0/12 until a dedicated qualification run.
