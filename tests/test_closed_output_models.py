"""The three credential/config reads serve closed fixed-field allowlist models (CONN-ONETRUST-API-CONNECTOR-CONTENT-R006).

Each model names the tool's real function: the allowlist is the fixed set of
non-secret fields the endpoint documents, a new upstream field cannot enter,
and a secret-like field minted at run time in an upstream payload is dropped.
The value-bearing credential reads (get_credential_by_id, get_token_using_get,
get_email_link_token_by_data_subject_v4) are the case the row rules on: they
are declared destructive and return the real content in full, so no closed
model narrows them to an id or a name.
"""

from __future__ import annotations

import asyncio
import functools
import json
import secrets
from typing import Any

import pytest
import requests
from pydantic import BaseModel
from scion_sdk.connector import build_server

from onetrust_api import tool_effects
from onetrust_api.api_client import Api

#: The exact fields each modeled tool serves, asserted by name.
EXPECTED_FIELDS: dict[str, set[str]] = {
    "onetrust_get_credentials": {"records"},
    "onetrust_get_service_provider_config_using_get": {
        "schemas",
        "patch",
        "bulk",
        "filter",
        "sort",
        "etag",
        "xml_data_format",
        "authentication_schemes",
        "meta",
    },
    "onetrust_get_tag_details_with_associated_terms": {"tag", "term_names"},
}

#: The exact fields of the nested closed models the three views are built from.
NESTED_FIELDS: dict[str, set[str]] = {
    "CredentialItemView": {
        "id",
        "name",
        "description",
        "system_name",
        "worker_node_name",
    },
    "CapabilityView": {"supported"},
    "BulkCapabilityView": {"supported", "max_operations", "max_payload_size"},
    "FilterCapabilityView": {"supported", "max_results"},
    "AuthenticationSchemeView": {
        "name",
        "description",
        "spec_url",
        "documentation_url",
        "type",
        "primary",
    },
    "ServiceProviderMetaView": {
        "created",
        "last_modified",
        "location",
        "version",
        "attributes",
        "resource_type",
    },
    "TagView": {
        "id",
        "tag_id",
        "name",
        "description",
        "type",
        "created_by",
        "created_date",
        "updated_by",
        "updated_date",
        "athena_id",
    },
}

#: No model field may be named for a secret (the row's field-name rule).
SECRET_FIELD_TOKENS = ("secret", "token", "password", "key", "credential")


def _fake_response(payload: Any) -> requests.Response:
    """A real requests.Response — the Response model validates isinstance."""
    resp = requests.Response()
    resp.status_code = 200
    resp._content = json.dumps(payload).encode()
    resp.headers["Content-Type"] = "application/json"
    return resp


def _client() -> Api:
    # The fixture token is minted at run time (never a committed literal);
    # the client's _request is replaced in every scenario below, so the
    # value never reaches a wire.
    return Api(url="https://test.my.onetrust.com", token=secrets.token_hex(16))


@functools.cache
def _served_tools() -> dict[str, Any]:
    """The served surface, built once per session."""

    async def listed() -> dict[str, Any]:
        _, mcp = build_server(
            "onetrust_api",
            command_args=["--transport", "stdio", "--auth-type", "none"],
        )
        return {tool.name: tool for tool in await mcp.list_tools()}

    return asyncio.run(listed())


# spec: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
@pytest.mark.spec("CONN-ONETRUST-API-CONNECTOR-CONTENT-R006")
def test_the_closed_reads_serve_closed_allowlist_models() -> None:
    served = _served_tools()
    assert set(tool_effects._CLOSED_MODELS_BY_TOOL) == set(EXPECTED_FIELDS)
    for tool_name, expected in sorted(EXPECTED_FIELDS.items()):
        model = tool_effects._CLOSED_MODELS_BY_TOOL[tool_name]
        assert set(model.model_fields) == expected, (
            f"{tool_name}: the model fields drifted from the asserted allowlist"
        )
        schema = served[tool_name].output_schema or {}
        properties = set((schema.get("properties") or {}).keys())
        assert properties == expected, (
            f"{tool_name}: the served schema fields drifted from the allowlist"
        )
    for model_name, expected in sorted(NESTED_FIELDS.items()):
        model = getattr(tool_effects, model_name)
        assert set(model.model_fields) == expected, (
            f"{model_name}: the nested model fields drifted from the allowlist"
        )


# spec: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
@pytest.mark.spec("CONN-ONETRUST-API-CONNECTOR-CONTENT-R006")
def test_no_closed_model_field_is_named_for_a_secret() -> None:
    models = [
        obj
        for obj in vars(tool_effects).values()
        if isinstance(obj, type)
        and issubclass(obj, BaseModel)
        and obj.__module__ == tool_effects.__name__
    ]
    assert len(models) >= len(EXPECTED_FIELDS) + len(NESTED_FIELDS), (
        "the mechanism defines no models"
    )
    offenders = [
        f"{model.__name__}.{field}"
        for model in models
        for field in model.model_fields
        for token in SECRET_FIELD_TOKENS
        if token in field.casefold()
    ]
    assert not offenders, f"model fields named for a secret: {offenders}"


# spec: CONN-ONETRUST-API-CONNECTOR-CONTENT-R006
@pytest.mark.spec("CONN-ONETRUST-API-CONNECTOR-CONTENT-R006")
def test_a_runtime_minted_secret_field_in_an_upstream_payload_is_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    minted = secrets.token_hex(16)
    client = _client()

    # get_credentials: the credential list carries a reference key and a
    # password field beside the allowlisted metadata fields.
    monkeypatch.setattr(
        client,
        "_request",
        lambda *args, **kwargs: _fake_response(
            {
                "content": [
                    {
                        "id": "4f162d7c-a563-4bf1-a7c4-b7899f6dcdef",
                        "name": "MySQL Credential",
                        "description": "MySQL Ref Credential",
                        "systemName": "MySQL",
                        "referenceKey": minted,
                        "workerNodeName": "worker-1",
                        "password": minted,
                    }
                ],
                "totalPages": 1,
                "number": 0,
                "size": 20,
                "numberOfElements": 1,
                "totalElements": 1,
                "first": True,
                "last": True,
                "empty": False,
            }
        ),
    )
    view = client.get_credentials()
    assert isinstance(view, tool_effects.CredentialListView)
    assert view.records is not None and len(view.records) == 1
    item = view.records[0]
    assert item.name == "MySQL Credential"
    assert item.system_name == "MySQL"
    assert item.worker_node_name == "worker-1"
    assert minted not in view.model_dump_json()
    assert "referenceKey" not in view.model_dump()
    assert "reference_key" not in view.model_dump()
    assert "password" not in view.model_dump()

    # get_service_provider_config_using_get: the SCIM capability view carries
    # a client secret inside an authentication scheme and the changePassword
    # capability the field-name rule keeps out.
    monkeypatch.setattr(
        client,
        "_request",
        lambda *args, **kwargs: _fake_response(
            {
                "schemas": [
                    "urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"
                ],
                "patch": {"supported": True},
                "bulk": {
                    "supported": True,
                    "maxOperations": 100,
                    "maxPayloadSize": 1048576,
                },
                "filter": {"supported": False, "maxResults": 100},
                "changePassword": {"supported": True},
                "sort": {"supported": True},
                "etag": {"supported": True},
                "xmlDataFormat": {"supported": False},
                "authenticationSchemes": [
                    {
                        "name": "OAuth Bearer",
                        "description": "OAuth2 Bearer access token is used for authorization.",
                        "specUrl": "http://tools.ietf.org/html/rfc6749",
                        "documentationUrl": "http://oauth.net/2/",
                        "type": "oauthbearertoken",
                        "primary": True,
                        "clientSecret": minted,
                    }
                ],
                "meta": {
                    "created": "2026-12-19T00:00:00.000Z",
                    "lastModified": "2026-12-19T00:00:00.000Z",
                    "location": "/api/scim/v3/ServiceProviderConfig",
                    "version": 'W/"f0f2a936"',
                    "attributes": ["active", "emails"],
                    "resourceType": "ServiceProviderConfig",
                },
            }
        ),
    )
    config = client.get_service_provider_config_using_get()
    assert isinstance(config, tool_effects.ServiceProviderConfigView)
    assert config.schemas == [
        "urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"
    ]
    assert config.patch is not None and config.patch.supported is True
    assert config.bulk is not None and config.bulk.max_operations == 100
    assert config.filter is not None and config.filter.max_results == 100
    assert config.authentication_schemes is not None
    assert config.authentication_schemes[0].type == "oauthbearertoken"
    assert config.meta is not None
    assert config.meta.resource_type == "ServiceProviderConfig"
    assert minted not in config.model_dump_json()
    assert "changePassword" not in config.model_dump()
    assert "change_password" not in config.model_dump()

    # get_tag_details_with_associated_terms: the tag details carry a minted
    # vault field inside the tag and a minted access token in the wrapper.
    monkeypatch.setattr(
        client,
        "_request",
        lambda *args, **kwargs: _fake_response(
            {
                "data": {
                    "tagresponse": {
                        "id": "123e4567-e89b-12d3-a456-426614174001",
                        "tagId": 45,
                        "name": "Resume",
                        "description": "This tag is used for any information related to Resume",
                        "type": "CLASSIFICATION",
                        "createdBy": "897e4567-e89b-12d3-2345-426614174789",
                        "createdDate": "2026-01-01T00:00:00.000Z",
                        "updatedBy": "897e4567-e89b-12d3-2345-426614174789",
                        "updatedDate": "2026-01-02T00:00:00.000Z",
                        "athenaId": "athena-45",
                        "credentialVault": minted,
                    },
                    "termnames": ["URL", "Email"],
                    "accessToken": minted,
                },
                "meta": {"page": {"size": 20, "totalElements": 1}},
            }
        ),
    )
    tags = client.get_tag_details_with_associated_terms(name="resume")
    assert isinstance(tags, tool_effects.TagTermsView)
    assert tags.tag is not None
    assert tags.tag.name == "Resume"
    assert tags.tag.tag_id == 45
    assert tags.tag.athena_id == "athena-45"
    assert tags.term_names == ["URL", "Email"]
    assert minted not in tags.model_dump_json()
    assert "credentialVault" not in tags.model_dump()
    assert "accessToken" not in tags.model_dump()
