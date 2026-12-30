# CAIN-42 Quorum / SAFE Policy Engine (Open Core)

Deterministic quorum and approval decisions for agent actions (C42-2027-06 mapping).

## Features
- Policy check (`quorum-audit check`) for allow/deny/require_approval
- C42-2027-06 evaluator (`quorum-audit evaluate-p06`)
- HTTP API (`/health`, `/evaluate/p06`, `/evaluate/policy`) with optional bearer token
- Docker image

## Quickstart
```bash
pip install -e .
quorum-audit evaluate-p06 examples/p06_sample.json
quorum-audit serve --host 127.0.0.1 --port 8789
curl http://127.0.0.1:8789/health
```

## Docker
```bash
docker build -t cain42-quorum-audit .
docker run -p 8789:8789 cain42-quorum-audit
```

## Role, tests and limits

- **Role:** decides whether an action is allowed, denied or needs more approvals. It only answers; the calling program must obey.
- **Tests:** 143, most of them attacks and edge cases. Run `pip install -e . pytest && pytest`.
- **Fixed on 28 December 2026:** one person approving twice counted as two approvals, and an amount of NaN or minus infinity was allowed. Now every approval needs a name in `actor`, one name counts once, someone who also rejects does not count, and an amount that is not a finite number is denied.
- **Also fixed, found while preparing Scan 15:** a name with an invisible character counted as a second person; the person named in `requester` could approve their own request; a rule that needs approvals could ask for none.
- **Changed after the Scan 15 audit:** `min_approvals` of `1.9` or `true` counting as 1 was refused, and `"approvers": {"ann": ["cfo"]}` was added; with it, only these people count, with these roles. **Without it, roles are whatever the request says.** **The repair for look-alike names was not enough.** The Scan 16 audit showed `bob` and `bob\ufe0f` counting as two people, `alice` and `al\u0131ce` likewise, a requester approving their own request under a disguised name, and a rejection evaded the same way.
- **Changed after the Scan 16 audit:** names are compared by the same skeleton as `govmem` (invisible characters removed, blanks collapsed to one space, look-alike letters written as the ASCII letter they imitate). Two spellings that look alike are one person, so the count goes down, never up. **This README also said that marks are removed. That was wrong for accents:** the Scan 17 audit got two approvals from `bob` and `bób`.
- **Changed after the Scan 17 audit, names:** Accents, strokes and hooks on letters no longer make a different name (`éve`, `admín`, `bøb`), nor do joined letters, several spaces, or other hyphens and apostrophes. **The price:** José and Jose are one name here. If both are real people, use names that differ otherwise, such as an e-mail address or a staff number. Two entries in `approvers` that look the same are refused. Approvers with Greek or Russian names, who were sometimes not counted, now count.
- **Changed after the Scan 17 audit, actions and resources:** a deny rule for `vault/*` could be passed with `./vault/x`, `/vault/x`, `Vault/x` or `vault\x`. Every request is now decided twice, once as written and once with action, resource and rules in one common spelling, and the stricter answer counts. So capitals never separate two resources: a rule cannot allow `Data` and deny `data`. When a rule other than an allow rule could apply, a request with a missing action or resource, or with `*`, `?` or `[` in it, is denied.
- **Changed after the Scan 18 audit:** the invisible control characters `U+001C` to `U+001F` and `U+0085` were turned into a space, so one person counted as two (`bob` and `b\u001fob`). They are now removed before whitespace is collapsed: `b\u001fob` and `bob` are one person. A real, visible space still makes a different name (`bob` and `b ob` are two).
- **Found by our own check after Scan 21:** decoding `%25` codes had no limit, so one request of 4,000 characters could keep the check busy for 25 seconds. An action or resource that is still changing after 8 rounds is now denied.
- **Still open:** the common spelling knows paths, not meanings. `vault` is not covered by a rule for `vault/*`, and `file:///vault/x`, `vault:x`, or another word for the action, such as `remove` for `delete`, are different things to it. Links in a file system are not followed. Use `"default": "deny"` and list what is allowed.
- **Still open:** Digits, letter pairs and extra signs are not recognised as imitations (`b0b`, `a1ice`, `rnary`, `e.ve`), nor are letters outside the tables. They make a second person, and there is a test that shows one. Approvals are not signed, so **who approved is still only what the request says.**
- **Still open:** approvals are not signed, so the caller must check who sent them. Negative amounts fall below every `amount_gte` limit; add a rule for them.
- **Still open:** names and roles are believed as given. Nothing proves who approved, so the caller must check identities first. A missing amount counts as 0.

**Independent checks: none.** All tests are our own. What FIRME AI claims about CAIN-42, with evidence and failures, is kept in one place: [status](https://github.com/cainstudio/cain-42-public-evidence/blob/main/README.md). This repository holds no result of the CAIN-42 research.

License: Apache-2.0.
