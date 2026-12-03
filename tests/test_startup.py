"""Import / boot smoke tests."""

import os


def test_api_composes_all_domains():
    from onetrust_api.api._operation_manifest import DOMAINS
    from onetrust_api.api_client import Api

    # One base class per domain plus the shared base and Api itself.
    assert len(DOMAINS) == 35
    assert callable(Api.api_request)


def test_client_constructs_with_token():
    from onetrust_api.api_client import Api

    api = Api(
        url="https://acme.my.onetrust.com", token=os.environ.get("TEST_OT_TOKEN", "x")
    )  # nosec
    assert api.url == "https://acme.my.onetrust.com"


def test_client_requires_credentials():
    import pytest
    from scion_sdk.exceptions import MissingParameterError

    from onetrust_api.api_client import Api

    with pytest.raises(MissingParameterError):
        Api(url="https://acme.my.onetrust.com")
