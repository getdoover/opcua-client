"""Shared helpers for parsing the configured read/write nodes.

Kept free of any pydoover.ui / pydoover.tags imports so it can be used from
the config, tags, UI and application layers without circular imports.
"""

AUTO = "auto"
FLOAT = "float"
INTEGER = "integer"
BOOLEAN = "boolean"
STRING = "string"


def read_specs(config) -> list[dict]:
    """Parse the configured read nodes into plain dicts."""
    specs = []
    for i, el in enumerate(config.read_nodes.elements):
        node_id = (el.node_id.value or "").strip()
        if not node_id:
            continue
        precision = el.decimal_places.value
        specs.append(
            {
                "index": i,
                "tag_name": f"read_{i}",
                "node_id": node_id,
                "display_name": el.display_name.value or node_id,
                "data_type": (el.data_type.value or AUTO).strip().lower(),
                "units": el.units.value or "",
                "precision": int(precision) if precision is not None else 2,
            }
        )
    return specs


def write_specs(config) -> list[dict]:
    """Parse the configured write nodes into plain dicts."""
    specs = []
    for i, el in enumerate(config.write_nodes.elements):
        node_id = (el.node_id.value or "").strip()
        if not node_id:
            continue
        specs.append(
            {
                "index": i,
                "name": f"write_{i}",
                "node_id": node_id,
                "display_name": el.display_name.value or node_id,
                "data_type": (el.data_type.value or FLOAT).strip().lower(),
                "units": el.units.value or "",
            }
        )
    return specs


def resolve_kind(data_type: str, sample) -> str:
    """Resolve a node's display kind, using a sample value for 'auto'."""
    if data_type in (FLOAT, INTEGER, BOOLEAN, STRING):
        return data_type
    if isinstance(sample, bool):
        return BOOLEAN
    if isinstance(sample, int):
        return INTEGER
    if isinstance(sample, float):
        return FLOAT
    if isinstance(sample, str):
        return STRING
    return STRING


def tag_type_for(kind: str) -> str:
    return {
        BOOLEAN: "boolean",
        INTEGER: "integer",
        FLOAT: "float",
        STRING: "string",
    }.get(kind, "string")


def kind_from_tag_type(tag_type: str) -> str:
    return {
        "boolean": BOOLEAN,
        "integer": INTEGER,
        "float": FLOAT,
        "number": FLOAT,
        "string": STRING,
    }.get(tag_type, STRING)


def bind_type_for(kind: str) -> str:
    if kind == BOOLEAN:
        return "boolean"
    if kind == STRING:
        return "string"
    return "number"


def coerce_read(kind: str, value):
    """Coerce a value read from the server into its display type."""
    if value is None:
        return None
    try:
        if kind == BOOLEAN:
            return bool(value)
        if kind == INTEGER:
            return int(value)
        if kind == FLOAT:
            return float(value)
        return str(value)
    except (TypeError, ValueError):
        return str(value)


def coerce_write(data_type: str, raw):
    """Coerce a value entered in the UI into the configured OPC UA type."""
    if data_type == BOOLEAN:
        if isinstance(raw, str):
            return raw.strip().lower() in ("on", "true", "1", "yes")
        return bool(raw)
    if data_type == INTEGER:
        return int(float(raw))
    if data_type == STRING:
        return str(raw)
    return float(raw)
