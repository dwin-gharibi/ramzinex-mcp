# Deploying ramzinex-mcp

`ramzinex-mcp` is a small, stateless Python process. It reads all configuration
from the environment, so it deploys cleanly as a container and scales
horizontally. For network access, run it with an HTTP transport:

```bash
python -m ramzinex_mcp --transport streamable-http --host 0.0.0.0 --port 8000
```

This directory contains four ways to deploy it.

## 1. Docker / Compose

From the repo root:

```bash
docker build -t ramzinex-mcp:latest .
docker compose up            # one process, two instances (see ../docker-compose.yml)
```

## 2. Kubernetes (raw manifests)

[`kubernetes/`](./kubernetes) holds plain manifests plus a Kustomization:

```bash
# Put the real API token in a Secret first (do NOT commit real values):
cp kubernetes/secret.example.yaml kubernetes/secret.yaml
$EDITOR kubernetes/secret.yaml

kubectl apply -k kubernetes/
```

Included: `namespace`, `configmap`, `secret.example`, `deployment`, `service`,
`ingress`, `hpa`, and `kustomization`. The ConfigMap carries the base URLs,
`api_version`, the safety flags (`enable_trading`, `enable_withdrawals`,
`read_only`, `send_x_api_key`), and the default instance; the Secret carries the
credentials (`api_token`, or `api_key` + `secret`).

## 3. Helm

[`helm/ramzinex-mcp/`](./helm/ramzinex-mcp) is a self-contained chart:

```bash
helm install ramzinex-mcp ./helm/ramzinex-mcp \
  --set-string secrets.RAMZINEX__INSTANCES__DEFAULT__API_TOKEN=your-api-token \
  --set-string env.RAMZINEX__INSTANCES__DEFAULT__ENABLE_TRADING=false \
  --set-string env.RAMZINEX__INSTANCES__DEFAULT__ENABLE_WITHDRAWALS=false \
  --set-string env.RAMZINEX__INSTANCES__DEFAULT__READ_ONLY=false
# Or use the api_key + secret login flow instead of a pre-issued token:
#   --set-string secrets.RAMZINEX__INSTANCES__DEFAULT__API_KEY=your-api-key \
#   --set-string secrets.RAMZINEX__INSTANCES__DEFAULT__SECRET=your-api-secret
```

Toggle autoscaling and ingress via `values.yaml`.

## 4. Terraform

[`terraform/`](./terraform) templates the Kubernetes Deployment + ConfigMap +
Secret with a typed `instances` map so each named Ramzinex account gets its own
base URLs, (sensitive) credentials, and safety flags. Credential and flag fields
are `optional()`, so set only what you need:

```hcl
module "ramzinex_mcp" {
  source = "./terraform"
  instances = {
    personal = {
      public_base_url  = "https://publicapi.ramzinex.com"
      private_base_url = "https://ramzinex.com"
      api_token        = var.personal_token   # sensitive
      enable_trading   = false
    }
    # "bot" uses the api_key + secret getToken login flow:
    bot = {
      public_base_url    = "https://publicapi.ramzinex.com"
      private_base_url   = "https://ramzinex.com"
      api_key            = var.bot_api_key     # sensitive
      secret             = var.bot_secret      # sensitive
      send_x_api_key     = true
      enable_trading     = true
      enable_withdrawals = false
    }
    # strictly read-only viewer:
    readonly = {
      public_base_url  = "https://publicapi.ramzinex.com"
      private_base_url = "https://ramzinex.com"
      api_token        = var.viewer_token      # sensitive
      read_only        = true
    }
  }
  default_instance = "personal"
}
```

```bash
cd terraform
terraform init
terraform apply
```

## Configuration

Every deployment configures the server through the same environment variables as
the CLI (see the top-level [README](../README.md)):

- Shorthand: `RAMZINEX_API_TOKEN` (or `RAMZINEX_API_KEY` + `RAMZINEX_SECRET`),
  `RAMZINEX_SEND_X_API_KEY`, `RAMZINEX_ENABLE_TRADING`,
  `RAMZINEX_ENABLE_WITHDRAWALS`, `RAMZINEX_READ_ONLY`, `RAMZINEX_API_VERSION`,
  `RAMZINEX_PUBLIC_BASE_URL`, `RAMZINEX_PRIVATE_BASE_URL`.
- Nested / multi-instance: `RAMZINEX__INSTANCES__<NAME>__API_TOKEN` (or
  `__API_KEY` + `__SECRET`), `__ENABLE_TRADING`, `__ENABLE_WITHDRAWALS`,
  `__READ_ONLY`, `__SEND_X_API_KEY`, `__PRIVATE_BASE_URL`,
  `RAMZINEX__DEFAULT_INSTANCE`.

Keep credentials (api_token / api_key / secret) in Secrets (Kubernetes/Helm) or
a secret manager (Terraform) — never in ConfigMaps or version control. The
`list_instances` tool never returns credential values.

## Money-moving safety

Two independent gates (both default `false`), carried in the ConfigMap:

- `enable_trading` gates order placement/cancellation; and
- `enable_withdrawals` gates submitting/confirming withdrawals.

A master `read_only` flag forces **both** off. Leave the gates off for
read-only/personal accounts and turn them on only for accounts you intend to act
with. When a gate is off, the relevant tools return a structured
`trading_disabled` / `withdrawals_disabled` refusal and never touch the API.

## Scaling notes

- The process is stateless; run multiple replicas freely.
- One process can front many Ramzinex accounts — add more
  `RAMZINEX__INSTANCES__<NAME>__*` variables, no code change.
- The HPA manifests scale on CPU so bursty load spreads across replicas. Back
  off on HTTP 429 if the exchange rate-limits you.
