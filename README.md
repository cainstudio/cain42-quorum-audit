# CAIN-42 Quorum / SAFE Policy Engine (Open Core)

**Deterministic quorum and approval decisions for agent actions.**

Evaluate whether an action should be allowed, denied, or requires N approvals from specific roles. Useful for agent payments, deploys, data access, and other high-risk actions.

Open Core #10 in the CAIN-42 open-core series.

## Quickstart
```bash
pip install -e .
quorum-audit check --policy policy.json --request @request.json
```

## Example policy
```json
{"default":"deny","rules":[
  {"id":"small-read","action":"read","effect":"allow","reason":"reads ok"},
  {"id":"large-payment","action":"payment","amount_gte":100,"min_approvals":2,"roles_any":["finance","admin"],"effect":"require_approval","reason":"large payment needs quorum"}
]}
```

## Request
```json
{"action":"payment","amount":500,"approvals":[{"actor":"alice","role":"finance","decision":"approve"}]}
```

Returns `allow`, `deny`, or `require_approval` with reasons.

## License
Apache-2.0 © 2026 FIRME AI CORPORATION.
