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

License: Apache-2.0.
