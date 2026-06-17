"""
Basic tests for the OPC UA Client application.

Ensures all modules are importable and that the declarative config / tags / UI
are wired up correctly.
"""


def test_import_app():
    from opcua_client.application import OpcuaClientApplication

    assert OpcuaClientApplication
    assert OpcuaClientApplication.config_cls is not None
    assert OpcuaClientApplication.tags_cls is not None
    assert OpcuaClientApplication.ui_cls is not None


def test_config():
    from opcua_client.app_config import OpcuaClientConfig

    schema = OpcuaClientConfig.to_schema()
    assert isinstance(schema, dict)
    assert "opcua_uri" in schema["properties"]
    assert "read_nodes" in schema["properties"]
    assert "write_nodes" in schema["properties"]


def test_tags():
    from opcua_client.app_tags import OpcuaClientTags

    assert OpcuaClientTags


def test_ui():
    from pydoover.ui import UI
    from opcua_client.app_ui import OpcuaClientUI

    assert issubclass(OpcuaClientUI, UI)


def test_client_wrapper():
    from opcua_client.opcua_client import OpcuaClient

    client = OpcuaClient("opc.tcp://localhost:4840")
    assert client.connected is False


def test_node_helpers():
    from opcua_client import nodes

    assert nodes.coerce_write("integer", "5") == 5
    assert nodes.coerce_write("boolean", "on") is True
    assert nodes.resolve_kind("auto", 3.5) == nodes.FLOAT
    assert nodes.resolve_kind("auto", True) == nodes.BOOLEAN
