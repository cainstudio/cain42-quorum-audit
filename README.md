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
- **Tests:** 38, most of them attacks and edge cases. Run `pip install -e . pytest && pytest`.
- **Fixed on 28 December 2026:** one person approving twice counted as two approvals, and an amount of NaN or minus infinity was allowed. Now every approval needs a name in `actor`, one name counts once, someone who also rejects does not count, and an amount that is not a finite number is denied.
- **Also fixed, found while preparing Scan 15:** a name with an invisible character counted as a second person; the person named in `requester` could approve their own request; a rule that needs approvals could ask for none.
- **Fixed after the Scan 15 audit:** `min_approvals` of `1.9` or `true` counted as 1; a name mixing alphabets counted as a second person. New: `"approvers": {"ann": ["cfo"]}` in the policy; then only these people count, with these roles. **Without it, roles are whatever the request says.**
- **Still open:** approvals are not signed, so the caller must check who sent them. Negative amounts fall below every `amount_gte` limit; add a rule for them.
- **Still open:** names and roles are believed as given. Nothing proves who approved, so the caller must check identities first. A missing amount counts as 0.

**Independent checks: none.** All tests are our own. What FIRME AI claims about CAIN-42, with evidence and failures, is kept in one place: [status](https://github.com/cainstudio/cain-42-public-evidence/blob/main/README.md). This repository holds no result of the CAIN-42 research.

License: Apache-2.0.
