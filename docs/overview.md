# Overview

`onetrust-api` wraps the entire OneTrust public API surface and exposes it three
ways: a typed Python client, an MCP server, and an A2A agent.

## 100% coverage, generated from the specs

OneTrust publishes 35 machine-readable OpenAPI 3.x specifications. This package
**vendors** all of them under `onetrust_api/specs/*.json` and runs
the committed client and manifest below, which cover every operation:

- `onetrust_api/api/api_client_<domain>.py` — one method per operation, composed
  into the single `Api` class via multiple inheritance.
- `onetrust_api/api/_operation_manifest.py` — the `operationId → method` map that
  drives coverage verification and the typed MCP tools (one per operation).

`tests/test_onetrust_coverage.py` asserts that spec operations, client methods and
MCP tools are mutually consistent. If OneTrust revises a
spec, re-running the generator and the test guarantees nothing silently drops.

## Product areas

| Area | Example domains (MCP tags) |
| --- | --- |
| AI Governance | `ai_governance` |
| Consent & Preference Management | `cmp`, `consent_receipts`, `cookie_consent`, `universal_consent`, `privacy_notices`, `mobile_app_consent`, `cross_device_consent` |
| Data Use Governance | `data_catalog`, `data_discovery`, `data_discovery_worker` |
| Privacy Automation | `dsar`, `assessments`, `data_mapping`, `incidents` |
| Tech Risk & Compliance | `audit_management`, `compliance_automation`, `policy_management`, `issues_management`, `it_risk_management`, `training` |
| Third-Party Management | `tprm` |
| ESG | `esg` |
| Platform | `access_management`, `bulk_export`, `documents`, `integrations`, `inventory`, `object_manager`, `task_management`, `user_provisioning` |

## Architecture

```mermaid
graph TD
    User([User / A2A]) --> Agent[Pydantic-AI Agent]
    Agent --> MCP[FastMCP Server]
    MCP --> Tools[one typed tool per operation]
    Tools --> Api[Composite Api client]
    Api --> Base[OneTrustApiBase: auth / pagination / retry]
    Base --> OneTrust([OneTrust REST API])
```

## Hosts and regions

The client resolves the tenant host from `ONETRUST_URL` when it is set, and
otherwise from `ONETRUST_REGION` (default `us`). Each generated method carries the
host template declared by its OpenAPI spec: the tenant placeholder always routes
to the configured tenant host, the consent privacy-portal hosts route to
`ONETRUST_CONSENT_URL` when it is set, and the on-prem Data Discovery worker
routes to `ONETRUST_WORKER_URL` when it is set. Without those two settings the
spec's own host is kept.

## Pagination

List operations (`GET`) that the spec marks as paginated collect every page and
return the combined items in `.data`. Both OneTrust styles are handled: offset
(`page` / `size`, stopping at the `totalPages` the response reports) and cursor
(continuation tokens such as `nextPageToken`). At most 10 pages are fetched by
default; pass `max_pages` to the call to change the limit.

## Rate limits and transient errors

A `429` response honours the `Retry-After` header (capped at 60 seconds). `429`,
`502`, `503` and `504` are retried up to 3 times with exponential backoff capped
at 30 seconds when no `Retry-After` is sent. A `401` raises an authentication error
and a `403` an unauthorized error; other statuses are returned to the caller.

## Credentials check

The client refuses to start unless `ONETRUST_TOKEN`, or both `ONETRUST_CLIENT_ID`
and `ONETRUST_CLIENT_SECRET`, are set. See [Installation](installation.md) for the
two credential modes.
