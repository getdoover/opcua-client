from pathlib import Path

from pydoover import config

# Allowed values for the "Data Type" config fields. Plain strings keep the
# schema simple and human-editable.
READ_DATA_TYPES = "auto, float, integer, boolean, string"
WRITE_DATA_TYPES = "float, integer, boolean, string"


class ReadNode(config.Object):
    """One node to read from the server and display in the UI."""

    node_id = config.String(
        "Node ID",
        description='OPC UA NodeId, e.g. "ns=2;i=3" or ns=3;s="DB"."Tag"',
    )
    display_name = config.String(
        "Display Name",
        description="Label shown in the Doover UI. Defaults to the Node ID if blank.",
        default="",
    )
    data_type = config.String(
        "Data Type",
        description=f"How to interpret the value ({READ_DATA_TYPES}). "
        "'auto' detects the type from the first reading.",
        default="auto",
    )
    units = config.String(
        "Units",
        description="Optional unit label shown next to the value, e.g. degC, bar, %.",
        default="",
    )
    decimal_places = config.Integer(
        "Decimal Places",
        description="Number of decimal places to show for numeric values.",
        default=2,
    )


class WriteNode(config.Object):
    """One node the user can write to from the UI."""

    node_id = config.String(
        "Node ID",
        description='OPC UA NodeId to write to, e.g. "ns=2;s=Setpoint"',
    )
    display_name = config.String(
        "Display Name",
        description="Label shown in the Doover UI. Defaults to the Node ID if blank.",
        default="",
    )
    data_type = config.String(
        "Data Type",
        description=f"Type to coerce the entered value to before writing ({WRITE_DATA_TYPES}).",
        default="float",
    )
    units = config.String(
        "Units",
        description="Optional unit label shown next to the control.",
        default="",
    )


class OpcuaClientConfig(config.Schema):
    """User-facing configuration for the OPC UA Client app."""

    opcua_uri = config.String(
        "OPC UA Server Address",
        description="OPC UA endpoint URL, e.g. opc.tcp://192.168.1.10:4840",
        name="opcua_uri",
    )
    username = config.String(
        "Username",
        description="Optional username for OPC UA authentication. Leave blank for anonymous access.",
        default="",
    )
    password = config.String(
        "Password",
        description="Optional password for OPC UA authentication. Leave blank for anonymous access.",
        default="",
    )
    poll_interval = config.Number(
        "Poll Interval (seconds)",
        description="How often to read the configured nodes from the server.",
        default=5.0,
        name="poll_interval",
    )
    read_nodes = config.Array(
        "Read Nodes",
        description="Nodes to read from the server and display in the UI.",
        element=ReadNode("Read Node", description="A node to read and display."),
    )
    write_nodes = config.Array(
        "Write Nodes",
        description="Nodes the user can write to from the UI.",
        element=WriteNode("Write Node", description="A node the user can write to."),
    )


def export():
    OpcuaClientConfig.export(
        Path(__file__).parents[2] / "doover_config.json", "opcua_client"
    )


if __name__ == "__main__":
    export()
