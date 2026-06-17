#!/usr/bin/env python3
"""Validate chosen OPC UA nodes against a live server and emit app config.

Reads a spec (JSON) describing the server and the nodes to read/write, connects
to confirm each node is reachable, auto-detects data types where not given, fills
in display names from the server's browse names, and prints the OPC UA Client app
config JSON.

Spec format (from --spec FILE or stdin) - `reads`/`writes` items may be a bare
NodeId string or an object with overrides:

    {
      "opcua_uri": "opc.tcp://HOST:4840",
      "username": "", "password": "", "poll_interval": 5.0,
      "reads": [
        "ns=2;s=Temperature",
        {"node_id": "ns=2;s=Level", "display_name": "Tank Level",
         "data_type": "auto", "units": "%", "decimal_places": 1}
      ],
      "writes": [
        {"node_id": "ns=2;s=Setpoint", "data_type": "float", "units": "%"}
      ]
    }

Usage:
    uv run --with asyncua python build_config.py --spec spec.json
    uv run --with asyncua python build_config.py --spec spec.json --write simulators/app_config.json
    uv run --with asyncua python build_config.py --spec spec.json --no-validate
"""

import argparse
import asyncio
import json
import sys

from asyncua import Client


def _kind(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    return "string"


def _norm(entry):
    return {"node_id": entry} if isinstance(entry, str) else dict(entry)


async def _read_node(client, node_id):
    node = client.get_node(node_id)
    value = await node.read_value()
    try:
        bname = (await node.read_browse_name()).Name
    except Exception:
        bname = None
    return value, bname


async def build(spec, validate):
    uri = spec["opcua_uri"]
    client = None
    if validate:
        client = Client(uri, timeout=spec.get("timeout", 10.0))
        if spec.get("username"):
            client.set_user(spec["username"])
        if spec.get("password"):
            client.set_password(spec["password"])
        await client.connect()

    errors = []

    async def sample(node_id, label):
        if not validate:
            return None, None
        try:
            return await _read_node(client, node_id)
        except Exception as ex:
            errors.append(f"{label} {node_id}: {ex}")
            return None, None

    reads = []
    for entry in spec.get("reads", []):
        e = _norm(entry)
        nid = e["node_id"]
        value, bname = await sample(nid, "READ")
        dt = (e.get("data_type") or "auto").lower()
        if dt == "auto" and value is not None:
            dt = _kind(value)
        reads.append(
            {
                "node_id": nid,
                "display_name": e.get("display_name") or bname or nid,
                "data_type": dt,
                "units": e.get("units", ""),
                "decimal_places": int(e.get("decimal_places", 2)),
            }
        )

    writes = []
    for entry in spec.get("writes", []):
        e = _norm(entry)
        nid = e["node_id"]
        value, bname = await sample(nid, "WRITE")
        dt = (e.get("data_type") or "").lower()
        if dt in ("", "auto"):
            # Write nodes need a concrete type; fall back to float if unknown.
            dt = _kind(value) if value is not None else "float"
        writes.append(
            {
                "node_id": nid,
                "display_name": e.get("display_name") or bname or nid,
                "data_type": dt,
                "units": e.get("units", ""),
            }
        )

    if client is not None:
        await client.disconnect()

    config = {
        "opcua_uri": uri,
        "username": spec.get("username", ""),
        "password": spec.get("password", ""),
        "poll_interval": float(spec.get("poll_interval", 5.0)),
        "read_nodes": reads,
        "write_nodes": writes,
    }
    return config, errors


async def main():
    p = argparse.ArgumentParser(description="Build & validate OPC UA Client config.")
    p.add_argument("--spec", help="Path to spec JSON (defaults to stdin).")
    p.add_argument("--write", help="Also write the generated config to this path.")
    p.add_argument(
        "--no-validate",
        action="store_true",
        help="Don't connect to the server (offline generation, no type detection).",
    )
    args = p.parse_args()

    raw = open(args.spec).read() if args.spec else sys.stdin.read()
    spec = json.loads(raw)

    config, errors = await build(spec, validate=not args.no_validate)

    out = json.dumps(config, indent=4)
    if args.write:
        with open(args.write, "w") as f:
            f.write(out + "\n")
        print(f"Wrote config to {args.write}", file=sys.stderr)
    print(out)

    if errors:
        print("\n# WARNING: some nodes could not be read:", file=sys.stderr)
        for e in errors:
            print(f"#   {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    asyncio.run(main())
