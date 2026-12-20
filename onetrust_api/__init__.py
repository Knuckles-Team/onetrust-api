#!/usr/bin/env python

import importlib
import inspect
import warnings

# Suppress RequestsDependencyWarning due to chardet 6.x / requests 2.32.x mismatch
# Centralized here to ensure it runs before any sub-package imports
warnings.filterwarnings("ignore", message=".*urllib3.*or chardet.*")

__all__: list[str] = []

CORE_MODULES = [
    "onetrust_api.api_client",
]

OPTIONAL_MODULES = {
    "onetrust_api.mcp_server": "mcp",
}


def _import_module_safely(module_name: str):
    """Try to import a module and return it, or None if not available."""
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return None


def _expose_members(module):
    """Expose public classes and functions from a module into globals and __all__."""
    for name, obj in inspect.getmembers(module):
        if (inspect.isclass(obj) or inspect.isfunction(obj)) and not name.startswith(
            "_"
        ):
            globals()[name] = obj
            __all__.append(name)


for module_name in CORE_MODULES:
    try:
        module = importlib.import_module(module_name)
        _expose_members(module)
    except ImportError:
        pass

for module_name, extra_name in OPTIONAL_MODULES.items():
    module = _import_module_safely(module_name)
    globals()[f"_{extra_name.upper()}_AVAILABLE"] = module is not None
    if module is not None:
        _expose_members(module)

__all__.extend(["_MCP_AVAILABLE", "_AGENT_AVAILABLE"])


"""
onetrust-api

Python OneTrust API client + MCP server + A2A agent with 100% API coverage
"""


from scion_sdk.connector import Connector
from scion_sdk.connector_hooks import RegistrationContext


def _register_legacy_surface(context: RegistrationContext) -> None:
    from onetrust_api.mcp_server import register_server_surface

    vars(context.server)["_onetrust_registered_tags"] = register_server_surface(
        context.server
    )


connector = Connector(
    instructions="OneTrust Api MCP Server",
    extra_registrations=(_register_legacy_surface,),
)

# The served-effect mechanism (CONN-ONETRUST-API-CONNECTOR-CONTENT-R006)
# is part of the package's import surface: importing this package declares
# every tool effect and wires the closed output models before any scanner,
# registration or test can observe the generated client classes.
from onetrust_api import tool_effects as tool_effects
