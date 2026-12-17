# CONN-ONETRUST-API-CONNECTOR-CONTENT — The connector serves its packaged content

Owner: onetrust-api. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `onetrust-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Delivery mapping

Component: onetrust-api connector
Part: conn.security.onetrust-api — onetrust-api

Code: ../../onetrust_api/__init__.py

## Why a new spec

Searched `specs/` of `onetrust-api` with `git grep` for the terms of this spec. No other spec of this repository owns the capability, so this spec owns it.

## User Scenarios & Testing

### User Story 1 - Default content (Priority: P1)

The fleet operator and the engine rely on this behaviour of `onetrust-api`: `pyproject.toml` declares `onetrust-mcp` as the single `scion_sdk.connector` entry point. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `onetrust-api` connector built from the default branch, **When** `tests/test_default_content_surfaces.py::test_default_content_surfaces` runs, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.

### User Story 2 - Declare access contracts for the competency reads of onetrust-api (Priority: P1)

The fleet operator and the engine rely on this behaviour of `onetrust-api`: Subsystem: connector `onetrust-api`. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `onetrust-api` connector built from the default branch, **When** `tests/test_access_contracts.py::test_competency_contracts_certified` runs, **Then** test: `tests/test_access_contracts.py::test_competency_contracts_certified` (L2) runs the connector ontology certification and validates each recording against its contract.

### User Story 3 - The pack extends only the core ontology (Priority: P1)

The fleet operator and the engine rely on this behaviour of ``: its pack adds terms under the core ontology and declares no second copy of a core term. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `` connector built from the default branch, **When** `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` runs, **Then** the served Turtle declares none of the listed core terms.

### Edge Cases

- The vendor service is unreachable or rejects the credential: the connector returns the SDK typed error and never a partial result.
- An argument outside the documented inputs is refused with the SDK typed refusal and causes no effect on the vendor service.

## Requirements

- **FR-001**: Default content. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R001`.
- **FR-002**: Declare access contracts for the competency reads of onetrust-api. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R002`.
- **FR-003**: The pack extends only the core ontology. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R003`.
- **FR-004**: Consent Manager agent. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006`.
- **FR-005**: OneTrust operator agent. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R007`.
- **FR-006**: Platform Administrator agent: keep tenant access least-privilege and exports controlled. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R008`.
- **FR-007**: Privacy Program Manager agent. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R009`.
- **FR-008**: Privacy Request Handler agent. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R010`.
- **FR-009**: Risk And Compliance Officer agent: track risks, vendor engagements, audits and issues to resolution. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R011`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R001`.
- **SC-002**: Test: `tests/test_access_contracts.py::test_competency_contracts_certified` (L2) runs the connector ontology certification and validates each recording against its contract. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R002`.
- **SC-003**: The served Turtle declares none of the listed core terms. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R003`.
- **SC-004**: The prompt `onetrust-api-consent-manager` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006`.
- **SC-005**: The prompt `onetrust-api-operator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R007`.
- **SC-006**: The prompt `onetrust-api-platform-administrator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R008`.
- **SC-007**: The prompt `onetrust-api-privacy-program-manager` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R009`.
- **SC-008**: The prompt `onetrust-api-privacy-request-handler` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R010`.
- **SC-009**: The prompt `onetrust-api-risk-compliance-officer` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R011`.

## Assumptions

- The `onetrust-api` package keeps the entry point and module layout named in the rows.
- The shared SDK supplies the transport, authentication, retry and certification helpers the rows reuse.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R001` | plan.md Production caller chain | T-001 | tests/test_default_content_surfaces.py::test_default_content_surfaces |
| FR-002 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R002` | plan.md Production caller chain | T-002 | tests/test_access_contracts.py::test_competency_contracts_certified |
| FR-003 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R003` | plan.md Production caller chain | T-003 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |
| FR-004 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` | [plan.md](plan.md) | T-004 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R007` | [plan.md](plan.md) | T-005 | [test-spec.md](test-spec.md) |
| FR-006 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R008` | [plan.md](plan.md) | T-006 | [test-spec.md](test-spec.md) |
| FR-007 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R009` | [plan.md](plan.md) | T-007 | [test-spec.md](test-spec.md) |
| FR-008 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R010` | [plan.md](plan.md) | T-008 | [test-spec.md](test-spec.md) |
| FR-009 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R011` | [plan.md](plan.md) | T-009 | [test-spec.md](test-spec.md) |
