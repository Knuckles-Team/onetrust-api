"""The one declared mechanism for every served tool's effect (R006).

CONN-ONETRUST-API-CONNECTOR-CONTENT-R006: every read tool returning
configuration or credential-capable data has a closed named output model;
value-bearing tools are destructive; every write tool is explicitly declared
destructive.

The generated client under ``onetrust_api/api/`` is never hand-edited, so the
declarations live here and are re-applied at package import time
(``onetrust_api/__init__.py`` imports this module last):

* the verb loop below reads the operation manifest (the same source the SDK
  registers from), sets every Api method's ``__http_method__`` to the verb its
  request sends, and applies the explicit
  ``scion_sdk.mcp.destructive.destructive_operation`` declaration to every
  method whose verb is POST/PUT/PATCH/DELETE — the served effect follows the
  declared HTTP verb, never the tool name;
* the GET-verb methods the fleet effect check classifies as writes (a
  write-class name token), the value-bearing GET reads and the raw request
  escape hatch are declared destructive in the explicit table below, each
  entry carrying its ``# Row:`` comment and reason;
* the three credential/config reads that serve closed allowlist models return
  fixed-field pydantic models built from the upstream response by an
  import-time override on the generated DOMAIN classes (the facade
  ``api_client.py`` is untouched; the MRO picks the overrides), so a new
  upstream field cannot leak;
* :func:`align_served_effects` runs after registration (the single choke
  point of both serve paths calls it at the end of ``register_server_surface``)
  and aligns the served annotations and output schemas to those declarations,
  failing closed on a tool no declaration names. scion-sdk 0.16 derives the
  served annotations from the verb alone (a GET always serves read-only), so
  the declared GET exceptions and the ingest tools need this pass.
"""

from __future__ import annotations

import functools
import importlib
import inspect
import pkgutil
from typing import Any

from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict
from scion_sdk.mcp.destructive import destructive_operation, is_declared_destructive
from scion_sdk.mcp.tool_surface import registered_tools

from onetrust_api.api._operation_manifest import OPERATIONS
from onetrust_api.api.api_client_data_catalog import OneTrustDataCatalog
from onetrust_api.api.api_client_data_discovery import OneTrustDataDiscovery
from onetrust_api.api.api_client_user_provisioning import OneTrustUserProvisioning

_MANIFEST_BY_METHOD: dict[str, dict[str, Any]] = {
    str(entry["method"]): entry for entry in OPERATIONS
}

_WRITE_VERBS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

# The fleet effect check's name vocabulary (rca4/effect-check.py): a tool
# whose name carries a write token and no read hint is classified as a write
# whatever its verb says. The served effect follows the declaration, never
# the name: a declared or write-class tool is served destructive and not
# read-only (the arbiter refuses a tool serving both hints); every other
# tool is served read-only and not destructive.
_WRITE_TOKENS = frozenset(
    {
        "reconcile",
        "link",
        "unlink",
        "login",
        "init",
        "seal",
        "unseal",
        "join",
        "sign",
        "create",
        "update",
        "delete",
        "remove",
        "set",
        "add",
        "ensure",
        "grant",
        "revoke",
        "send",
        "map",
        "unmap",
        "request",
        "enable",
        "disable",
        "logout",
        "reset",
        "write",
        "put",
        "post",
        "patch",
        "invite",
        "assign",
        "unassign",
        "rotate",
        "reveal",
        "approve",
        "merge",
        "block",
        "unblock",
        "activate",
        "deactivate",
        "sync",
        "import",
        "run",
        "trigger",
        "start",
        "stop",
        "restart",
        "kill",
        "cancel",
        "upload",
        "move",
        "rename",
        "archive",
        "unarchive",
    }
)
_READ_HINT_TOKENS = frozenset({"status", "lookup", "list", "health", "metadata"})


# --------------------------------------------------------------------------
# The three closed output models (Rule 1): fixed fields, allowlist picks
# from the upstream response, extra="ignore" so a new upstream field never
# leaks. Field names are asserted in tests/test_closed_output_models.py.
# --------------------------------------------------------------------------


class _ClosedModel(BaseModel):
    """Base of the closed models: unknown upstream fields never enter."""

    model_config = ConfigDict(extra="ignore")


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _flag(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


def _count(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _text_list(value: Any) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return list(value)
    return None


def _section(raw: Any, name: str) -> dict[str, Any]:
    value = raw.get(name) if isinstance(raw, dict) else None
    return value if isinstance(value, dict) else {}


class CredentialItemView(_ClosedModel):
    """One discovery-scan credential of the credential list.

    Fixed allowlist of the documented non-secret CredentialV2Dto metadata
    fields. The upstream ``referenceKey`` is deliberately not a served field:
    a field named for a key can carry key material, and the row's field-name
    rule keeps it out of the served view (the full record stays reachable
    through the destructive credential reads).
    """

    id: str | None = None
    name: str | None = None
    description: str | None = None
    system_name: str | None = None
    worker_node_name: str | None = None


class CredentialListView(_ClosedModel):
    """GET /api/discovery-scan-config/v2/credentials: the credential list.

    The client aggregates every page into one list of records; the closed
    view serves each record's fixed non-secret metadata fields. The response
    holds no secret value — CredentialV2Dto documents id, name, description,
    systemName, referenceKey and workerNodeName only.
    """

    records: list[CredentialItemView] | None = None


class CapabilityView(_ClosedModel):
    """A SCIM service-provider capability flag."""

    supported: bool | None = None


class BulkCapabilityView(_ClosedModel):
    """The SCIM bulk operation capability."""

    supported: bool | None = None
    max_operations: int | None = None
    max_payload_size: int | None = None


class FilterCapabilityView(_ClosedModel):
    """The SCIM filter capability."""

    supported: bool | None = None
    max_results: int | None = None


class AuthenticationSchemeView(_ClosedModel):
    """One SCIM authentication scheme the provider supports."""

    name: str | None = None
    description: str | None = None
    spec_url: str | None = None
    documentation_url: str | None = None
    type: str | None = None
    primary: bool | None = None


class ServiceProviderMetaView(_ClosedModel):
    """The SCIM resource metadata of the service provider config."""

    created: str | None = None
    last_modified: str | None = None
    location: str | None = None
    version: str | None = None
    attributes: list[str] | None = None
    resource_type: str | None = None


class ServiceProviderConfigView(_ClosedModel):
    """GET /api/scim/v3/ServiceProviderConfig: the SCIM capability view.

    Fixed allowlist of the documented non-secret capability fields: the
    supported extensions with their limits, the authentication schemes and
    the resource metadata. The upstream ``changePassword`` capability is
    deliberately not a served field: its name carries a password token and
    the row's field-name rule keeps it out of the served view.
    """

    schemas: list[str] | None = None
    patch: CapabilityView | None = None
    bulk: BulkCapabilityView | None = None
    filter: FilterCapabilityView | None = None
    sort: CapabilityView | None = None
    etag: CapabilityView | None = None
    xml_data_format: CapabilityView | None = None
    authentication_schemes: list[AuthenticationSchemeView] | None = None
    meta: ServiceProviderMetaView | None = None


class TagView(_ClosedModel):
    """One glossary tag of the tag-details read."""

    id: str | None = None
    tag_id: int | None = None
    name: str | None = None
    description: str | None = None
    type: str | None = None
    created_by: str | None = None
    created_date: str | None = None
    updated_by: str | None = None
    updated_date: str | None = None
    athena_id: str | None = None


class TagTermsView(_ClosedModel):
    """GET /api/glossary/v1/tags/{name}/details: the tag and its terms.

    Fixed allowlist: the tag's documented non-secret fields plus the
    associated term names. The upstream wrapper (``data`` / ``meta``) and
    any field outside the allowlist never enter.
    """

    tag: TagView | None = None
    term_names: list[str] | None = None


def _build_credential_list(raw: Any) -> CredentialListView:
    payload = getattr(raw, "data", raw)
    records = payload if isinstance(payload, list) else []
    return CredentialListView(
        records=[
            CredentialItemView(
                id=_text(record.get("id")),
                name=_text(record.get("name")),
                description=_text(record.get("description")),
                system_name=_text(record.get("systemName")),
                worker_node_name=_text(record.get("workerNodeName")),
            )
            for record in records
            if isinstance(record, dict)
        ]
    )


def _build_service_provider_config(raw: Any) -> ServiceProviderConfigView:
    payload = getattr(raw, "data", raw)
    body = payload if isinstance(payload, dict) else {}
    return ServiceProviderConfigView(
        schemas=_text_list(body.get("schemas")),
        patch=CapabilityView(supported=_flag(_section(body, "patch").get("supported"))),
        bulk=BulkCapabilityView(
            supported=_flag(_section(body, "bulk").get("supported")),
            max_operations=_count(_section(body, "bulk").get("maxOperations")),
            max_payload_size=_count(_section(body, "bulk").get("maxPayloadSize")),
        ),
        filter=FilterCapabilityView(
            supported=_flag(_section(body, "filter").get("supported")),
            max_results=_count(_section(body, "filter").get("maxResults")),
        ),
        sort=CapabilityView(supported=_flag(_section(body, "sort").get("supported"))),
        etag=CapabilityView(supported=_flag(_section(body, "etag").get("supported"))),
        xml_data_format=CapabilityView(
            supported=_flag(_section(body, "xmlDataFormat").get("supported"))
        ),
        authentication_schemes=[
            AuthenticationSchemeView(
                name=_text(scheme.get("name")),
                description=_text(scheme.get("description")),
                spec_url=_text(scheme.get("specUrl")),
                documentation_url=_text(scheme.get("documentationUrl")),
                type=_text(scheme.get("type")),
                primary=_flag(scheme.get("primary")),
            )
            for scheme in body.get("authenticationSchemes") or []
            if isinstance(scheme, dict)
        ],
        meta=ServiceProviderMetaView(
            created=_text(_section(body, "meta").get("created")),
            last_modified=_text(_section(body, "meta").get("lastModified")),
            location=_text(_section(body, "meta").get("location")),
            version=_text(_section(body, "meta").get("version")),
            attributes=_text_list(_section(body, "meta").get("attributes")),
            resource_type=_text(_section(body, "meta").get("resourceType")),
        ),
    )


def _build_tag_terms(raw: Any) -> TagTermsView:
    payload = getattr(raw, "data", raw)
    details = _section(payload, "data")
    tag = _section(details, "tagresponse")
    return TagTermsView(
        tag=TagView(
            id=_text(tag.get("id")),
            tag_id=_count(tag.get("tagId")),
            name=_text(tag.get("name")),
            description=_text(tag.get("description")),
            type=_text(tag.get("type")),
            created_by=_text(tag.get("createdBy")),
            created_date=_text(tag.get("createdDate")),
            updated_by=_text(tag.get("updatedBy")),
            updated_date=_text(tag.get("updatedDate")),
            athena_id=_text(tag.get("athenaId")),
        ),
        term_names=_text_list(details.get("termnames")),
    )


# --------------------------------------------------------------------------
# The modeled Api methods: import-time overrides on the generated domain
# classes (the generated files are never hand-edited; re-applied on every
# import, so regeneration cannot drop them). Each override calls the
# generated method and picks the allowlist into its closed model.
# --------------------------------------------------------------------------


def _allowlist_override(
    method_name: str,
    original: Any,
    build: Any,
) -> Any:
    """Wrap a generated method so it returns its closed allowlist model."""

    @functools.wraps(original)
    def _override(self: Any, **kwargs: Any) -> BaseModel:
        return build(original(self, **kwargs))

    _override.__doc__ = (
        f"{(original.__doc__ or '').strip()}\n\n"
        "Returns the closed allowlist model of this operation "
        "(CONN-ONETRUST-API-CONNECTOR-CONTENT-R006)."
    )
    return _override


# Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
OneTrustDataDiscovery.get_credentials = _allowlist_override(
    "get_credentials", OneTrustDataDiscovery.get_credentials, _build_credential_list
)
# Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
OneTrustUserProvisioning.get_service_provider_config_using_get = _allowlist_override(
    "get_service_provider_config_using_get",
    OneTrustUserProvisioning.get_service_provider_config_using_get,
    _build_service_provider_config,
)
# Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
OneTrustDataCatalog.get_tag_details_with_associated_terms = _allowlist_override(
    "get_tag_details_with_associated_terms",
    OneTrustDataCatalog.get_tag_details_with_associated_terms,
    _build_tag_terms,
)

_CLOSED_MODELS_BY_TOOL: dict[str, type[BaseModel]] = {
    "onetrust_get_credentials": CredentialListView,
    "onetrust_get_service_provider_config_using_get": ServiceProviderConfigView,
    "onetrust_get_tag_details_with_associated_terms": TagTermsView,
}


# --------------------------------------------------------------------------
# The declarations (Rules 2-4). The verb loop below is the one mechanism for
# the writes; the explicit table declares the GET-verb exceptions. Name-token
# guessing is never a declaration: every declaration here is keyed on the
# operation's own manifest verb or on the explicit table.
# --------------------------------------------------------------------------

#: The GET-verb methods declared destructive, each with its reason. The verb
#: loop never touches them; the fleet effect check classifies these names as
#: writes (write token without a read hint) or as value-bearing (a credential
#: or a token in the name), so each carries the explicit declaration the
#: arbiter requires. The served effect follows the declaration, never the
#: tool name.
_EXPLICIT_GET_DESTRUCTIVE: dict[str, str] = {
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "login_history": "write-class name (login token); the arbiter classifies it a write",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_link_record_information_using_link_type_id_using_get": "write-class name (link token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_link_record_information_using_link_type_id_using_get_x": "write-class name (link token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_link_type_using_get": "write-class name (link token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_link_tokens_using_get": "write-class name (link token); returns data-subject link tokens",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_assessment_delete_logs_using_get": "write-class name (delete token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_export_run_details_get": "write-class name (run token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_all_group_by_request_using_get": "write-class name (request token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_request_by_id_using_get": "write-class name (request token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_request_history": "write-class name (request token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_request_history_by_id_using_get": "write-class name (request token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_request_creation_logs_using_get": "write-class name (request token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_all_request_queues_v2_using_get": "write-class name (request token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_paged_merge_request_using_get": "write-class name (merge, request tokens)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_merge_request_using_get": "write-class name (merge, request tokens)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_v3_datasubject_profiles_using_post": "write-class name (post token)",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_credential_by_id": "value-bearing (credential token): the single credential record, referenceKey included",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_token_using_get": "value-bearing (token): the collection-point token",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "withdraw_transaction_by_purpose_and_identifier_using_get": "withdraws a data subject's consent although it is sent as GET",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_email_link_tokens_list_v4": "returns the link tokens of data subjects",
    # Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
    "get_email_link_token_by_data_subject_v4": "value-bearing (token) and write-class name (link token)",
}

#: The raw request escape hatch: it sends the verb its caller names (GET,
#: POST, PUT, PATCH or DELETE) with a free-form body, so it can write and
#: carries free-form payloads. Declared destructive on the Api method itself.
# Row: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
_REQUEST_TOOL_METHOD = "api_request"

#: The ingest tools are registered by hand (``register_ingest_tools``) without
#: annotations; they read the vendor API and never mutate it (they push typed
#: nodes into the connector's own knowledge graph), so they are served
#: read-only.
_INGEST_READ_TOOLS = frozenset(
    {
        "onetrust_ingest_assessments",
        "onetrust_ingest_cookies",
        "onetrust_ingest_inventories",
    }
)


def _scanned_methods() -> tuple[dict[str, Any], dict[str, Any]]:
    """The Api method names the fleet effect check scans, in scan order.

    Replicates the check's pkgutil walk of ``onetrust_api.api`` (public
    methods first-wins, private methods kept under their stripped name) so
    the alignment pass resolves a served tool to the same Api method the
    check does — a regenerated or reordered client file cannot silently move
    a declaration.
    """
    methods: dict[str, Any] = {}
    privates: dict[str, Any] = {}
    api_pkg = importlib.import_module("onetrust_api.api")
    for module_info in pkgutil.iter_modules(api_pkg.__path__):
        try:
            module = importlib.import_module(f"onetrust_api.api.{module_info.name}")
        except Exception:
            continue
        for _, klass in inspect.getmembers(module, inspect.isclass):
            if klass.__module__ != module.__name__:
                continue
            for name, fn in vars(klass).items():
                if not callable(fn):
                    continue
                if name.startswith("_"):
                    privates.setdefault(name[1:], fn)
                else:
                    methods.setdefault(name, fn)
    return methods, privates


def _served_method(tool: str, methods: dict[str, Any]) -> str | None:
    """The method the fleet effect check resolves a served tool to."""
    for method in methods:
        if tool.endswith("_" + method) or tool == method:
            return method
    return None


def align_served_effects(mcp: Any) -> None:
    """Serve every tool the annotation and output schema its declaration names.

    Fails closed: a served tool no declaration names raises instead of being
    served undeclared. The served effect follows the declaration, never the
    tool name (the fleet arbiter's rule): a declared or write-class tool is
    served destructive and not read-only; every other tool is served
    read-only and not destructive. The modeled reads additionally serve
    their closed output schema.
    """
    methods, privates = _scanned_methods()
    for name, tool in registered_tools(mcp).items():
        method = _served_method(name, methods)
        if method is None:
            method = _served_method(name, privates)
        owner = methods.get(method) if method is not None else None
        if owner is None and method is not None:
            owner = privates.get(method)
        declared = owner is not None and is_declared_destructive(owner)
        if name in _INGEST_READ_TOOLS:
            destructive = False
        elif method in _MANIFEST_BY_METHOD or declared:
            words = set(name.casefold().split("_"))
            write_class = bool(words & _WRITE_TOKENS) and not (
                words & _READ_HINT_TOKENS
            )
            verb = (
                str(_MANIFEST_BY_METHOD[method]["http"]).upper()
                if method in _MANIFEST_BY_METHOD
                else None
            )
            verb_write = verb in _WRITE_VERBS
            destructive = declared or write_class or verb_write
        else:
            raise ValueError(
                f"tool {name!r} has no declared effect; add it to the effect "
                "declarations in onetrust_api/tool_effects.py (R006)"
            )
        annotations = tool.annotations
        if annotations is None:
            annotations = ToolAnnotations()
            tool.annotations = annotations
        annotations.destructive_hint = destructive
        annotations.read_only_hint = not destructive
        model = _CLOSED_MODELS_BY_TOOL.get(name)
        if model is not None:
            tool.output_schema = model.model_json_schema()


# --------------------------------------------------------------------------
# The import-time mechanism: one loop over every Api method of every
# generated domain class (and the hand-authored base), keyed on the
# operation manifest's own verb. Applied once when this module is imported
# (the last import of onetrust_api/__init__.py), so the declarations exist
# before the fleet check scans the client classes and before any server
# build reads them.
# --------------------------------------------------------------------------

_api_pkg = importlib.import_module("onetrust_api.api")
for _module_info in pkgutil.iter_modules(_api_pkg.__path__):
    try:
        _module = importlib.import_module(f"onetrust_api.api.{_module_info.name}")
    except Exception:
        continue
    for _class_name, _klass in inspect.getmembers(_module, inspect.isclass):
        if _klass.__module__ != _module.__name__:
            continue
        for _name, _fn in vars(_klass).items():
            if not callable(_fn) or _name.startswith("_"):
                continue
            _operation = _MANIFEST_BY_METHOD.get(_name)
            if _operation is None:
                continue
            _verb = str(_operation["http"]).upper()
            _fn.__http_method__ = _verb
            if _verb in _WRITE_VERBS:
                destructive_operation(_fn)

_scanned, _scanned_privates = _scanned_methods()
for _name in _EXPLICIT_GET_DESTRUCTIVE:
    destructive_operation(_scanned[_name])

destructive_operation(_scanned[_REQUEST_TOOL_METHOD])
