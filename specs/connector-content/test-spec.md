# CONN-ONETRUST-API-CONNECTOR-CONTENT — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R001` | `tests/test_default_content_surfaces.py::test_default_content_surfaces` | `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. |
| T-002 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R002` | `tests/test_access_contracts.py::test_competency_contracts_certified` (planned) | Test: `tests/test_access_contracts.py::test_competency_contracts_certified` (L2) runs the connector ontology certification and validates each recording against its contract. |
| T-003 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R003` | `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` | The served Turtle declares none of the listed core terms. |
| T-004 | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` | `tests/test_served_effects.py::test_every_served_tool_is_named_in_the_explicit_effect_table` and `tests/test_served_effects.py::test_the_served_annotations_match_the_explicit_effect_table` and `tests/test_served_effects.py::test_every_write_verb_api_method_is_declared_destructive` and `tests/test_served_effects.py::test_every_explicit_get_declaration_is_declared_destructive` and `tests/test_closed_output_models.py::test_the_closed_reads_serve_closed_allowlist_models` and `tests/test_closed_output_models.py::test_no_closed_model_field_is_named_for_a_secret` and `tests/test_closed_output_models.py::test_a_runtime_minted_secret_field_in_an_upstream_payload_is_dropped` | every served tool is named in the explicit effect table and served with the declared annotation, every write-verb and every explicitly listed GET-verb Api method passes the SDK declaration check, the three closed reads serve closed fixed-field allowlist models whose field names are asserted, no model field is named for a secret, and a secret-like field minted at run time in an upstream payload is dropped. |

## Negative and boundary cases

Each proving test above includes the refusal or error case that its row names. A vendor outage or an unauthorised call must return the SDK typed error.

## Quality and release proof

Run `uv run pytest tests` and `pre-commit run --all-files` from the repository root. A planned test is added by the code change that lands the row.

## Row test entries

- `CONN-ONETRUST-API-CONNECTOR-CONTENT-R004`: `tests/test_scion_0_16.py::test_the_scion_sdk_0_16_line_is_served` — parses pyproject.toml, asserts every scion-sdk requirement holds >=0.16.0,<0.17, reads uv.lock for a resolved 0.16.x scion-sdk, and imports the SDK RefusalError the served refusals ride on.
- `CONN-ONETRUST-API-CONNECTOR-CONTENT-R005`: `tests/test_surface_aggregator.py::test_the_served_surface_is_byte_identical` (planned): the served surface reads byte-identical through the declaration module alone and through the aggregator's reachable modules.
- `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006`: `tests/test_served_effects.py` and `tests/test_closed_output_models.py` — the 600-entry explicit tool-to-effect table fails for any undeclared or stale tool and for any served annotation that drifts from the table; the write-verb and explicit-GET tests prove every declaration is applied; `tests/test_served_effects.py::test_a_withdrawal_sent_as_get_needs_the_approval` calls the consent withdrawal that is sent as GET without an approval and asserts the refusal and that no request was sent; the closed-model tests assert the exact field names of the three allowlist models and drop a secret-like field minted at run time (`secrets.token_hex(16)`) from a fake upstream payload.


## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-ONETRUST-API-CONNECTOR-CONTENT-R004` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R004` (the bound test fails when a pin leaves the 0.16 line or the lock resolves another line) |
| `CONN-ONETRUST-API-CONNECTOR-CONTENT-R005` | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R005` (a malformed aggregator re-export refuses at the reader, naming the module and the line). | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R005` (the reader follows the aggregator's in-package imports; without the reachable modules it reads nothing rather than a partial surface). | n/a: the audit reads the package offline and holds no shared state. | n/a: the audit reads every reachable module in one run and reports all gaps at once. | n/a: the read is deterministic over the package content. | n/a: the read sets no limit and walks the package only. | n/a: the audit reads the package and holds no credentials. | n/a: the re-export is a module shape inside the package; a rollback restores the single-module declaration file. |
| `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` (a served tool the effect table does not name fails the enumeration test, naming the tool). | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` (without `scion_sdk.mcp.destructive` the mechanism cannot declare; the import fails loudly rather than serving undeclared writes). | n/a: the declarations are applied once at import time and the alignment pass mutates the served tools in one run. | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` (a modeled tool fed a payload with a field outside its allowlist drops that field; the served schema still names only the fixed fields). | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` (a declared-destructive method asks the connected caller to confirm before the client is called; a refused confirmation performs no call). | n/a: the mechanism sets no limit. | `CONN-ONETRUST-API-CONNECTOR-CONTENT-R006` (value-bearing tools are served destructive so the gateway gates them; the runtime confirmation gate refuses without the caller's confirmation). | n/a: the mechanism module is hand-written and re-applied at import time; regenerating the client drops no declaration. |
