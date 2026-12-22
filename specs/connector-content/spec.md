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

## Overlap check

Considered: the other connectors that hold consent, risk, vendor or policy records of their own system. None of them serves OneTrust, whose API, credentials and identifiers are its own, so this connector does.

## Cross-connector use cases

### CQ-1 — Which OneTrust risks does a ServiceNow incident remediate?

Classes: `Risk` here, `Incident` from `servicenow-api`.

- Join keys: the risk register's key field `id` of the `risk` access contract and the risk's `serviceRef` field, which names the service the incident works on.
- OWL: `Risk` is declared a subclass of the core `Assessment` class, and the access contract binds `name` and `serviceRef` as datatype properties over it.
- SHACL: a risk node carries one contract key field, and each bound field holds a single datatype value.
- UQL: match risk records whose `serviceRef` names a service with an open incident and return the risks with their incident records.

### CQ-2 — Which privacy incidents are discussed in which channels?

Classes: `PrivacyIncident` here, `Channel` from `mattermost-mcp`.

- Join keys: the incident's human-facing `number` and the channel's incident reference under the fleet's `incident:<number>` timeline key.
- OWL: `PrivacyIncident` is declared a subclass of the core `Incident` class; the channel's timeline reference points at the same key node the incident anchors.
- SHACL: a privacy incident with a usable number has one key node, and a channel names each incident at most once.
- UQL: match incident key nodes that carry a channel reference and return the incidents with the channels discussing them.

### CQ-3 — Which inventory records back the applications of the ServiceNow CMDB?

Classes: `Inventory` here, `CmdbApplication` from `servicenow-api`.

- Join keys: the inventory's `externalId` (its native OneTrust identifier) and the CMDB item's service reference.
- OWL: `Inventory` is declared a subclass of the core `DataAsset` class; the CMDB side keys applications by their service reference.
- SHACL: an inventory node carries one native identifier, and a CMDB item names each inventory at most once.
- UQL: match inventory records whose native identifier names a CMDB application and return the inventories with their configuration items.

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

### User Story 4 - Declared effects and closed config reads (Priority: P1)

The fleet operator and the gateway rely on this behaviour of `onetrust-api`: every tool the server serves declares its effect explicitly, so a gateway can gate writes and a scanner can prove no config read leaks a secret-capable field. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `onetrust-api` connector built from the default branch, **When** `tests/test_served_effects.py::test_every_served_tool_is_named_in_the_explicit_effect_table` runs, **Then** every served tool is named in the explicit effect table and an undeclared tool fails the test.
2. **Given** the served surface, **When** `tests/test_served_effects.py::test_the_served_annotations_match_the_explicit_effect_table` runs, **Then** every tool carries the annotation its table entry declares (destructive tools serve `destructive_hint` true; read tools serve `read_only_hint` true).
3. **Given** a config read tool, **When** `tests/test_closed_output_models.py::test_a_runtime_minted_secret_field_in_an_upstream_payload_is_dropped` runs, **Then** a secret-like field minted at run time in the upstream payload never reaches the caller: the served model keeps only its fixed allowlist fields.

### Edge Cases

- The vendor service is unreachable or rejects the credential: the connector returns the SDK typed error and never a partial result.
- An argument outside the documented inputs is refused with the SDK typed refusal and causes no effect on the vendor service.

## Requirements

- **FR-001**: Default content. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R001`.
- **FR-002**: Declare access contracts for the competency reads of onetrust-api. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R002`.
- **FR-003**: The pack extends only the core ontology. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R003`.
- **FR-004**: Every served tool declares its effect: every read tool returning configuration or credential-capable data has a closed named output model; value-bearing tools are destructive; every write tool is explicitly declared destructive (`CONN-ONETRUST-API-CONNECTOR-CONTENT-R006`).

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R001`.
- **SC-002**: Test: `tests/test_access_contracts.py::test_competency_contracts_certified` (L2) runs the connector ontology certification and validates each recording against its contract. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R002`.
- **SC-003**: The served Turtle declares none of the listed core terms. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R003`.
- **SC-004**: The whole-repo effect check prints `0 violation(s)` for every served tool, and the enumeration test over the explicit tool-to-effect table passes with no undeclared tool. Rows: `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006`.

## Assumptions

- The `onetrust-api` package keeps the entry point and module layout named in the rows.
- The shared SDK supplies the transport, authentication, retry and certification helpers the rows reuse.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R001` | plan.md Production caller chain | T-001 | tests/test_default_content_surfaces.py::test_default_content_surfaces |
| FR-002 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R002` | plan.md Production caller chain | T-002 | tests/test_access_contracts.py::test_competency_contracts_certified |
| FR-003 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R003` | plan.md Production caller chain | T-003 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |
| FR-004 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` | plan.md Production caller chain | T-004 | tests/test_served_effects.py::test_every_served_tool_is_named_in_the_explicit_effect_table and tests/test_closed_output_models.py::test_a_runtime_minted_secret_field_in_an_upstream_payload_is_dropped |
