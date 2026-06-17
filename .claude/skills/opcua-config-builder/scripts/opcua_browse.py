#!/usr/bin/env python3
"""Browse an OPC UA server's address space to discover NodeIds.

Prints each Variable node's NodeId, browse name, current value and Python type,
plus the Object/folder nodes that contain them, as an indented tree. Use the
printed NodeIds when building the OPC UA Client config.

Usage:
    uv run --with asyncua python opcua_browse.py --url opc.tcp://HOST:4840 \
        [--username U] [--password P] [--max-depth 4] [--include-standard]
"""

import argparse
import asyncio

from asyncua import Client, ua


async def browse(node, depth, max_depth, include_standard, seen):
    if depth > max_depth:
        return
    try:
        children = await node.get_children()
    except Exception:
        return

    for child in children:
        nid = child.nodeid.to_string()
        if nid in seen:
            continue
        seen.add(nid)

        # Namespace 0 is the standard OPC UA server tree - usually just noise.
        if not include_standard and child.nodeid.NamespaceIndex == 0:
            continue

        try:
            bname = (await child.read_browse_name()).Name
        except Exception:
            bname = "?"
        try:
            nclass = await child.read_node_class()
        except Exception:
            nclass = None

        indent = "  " * depth
        if nclass == ua.NodeClass.Variable:
            try:
                val = await child.read_value()
                vtype = type(val).__name__
            except Exception as e:
                val, vtype = f"<unreadable: {e}>", "?"
            print(f"{indent}- {nid}  [{bname}]  = {val!r} ({vtype})")
        else:
            label = nclass.name if nclass else "Node"
            print(f"{indent}+ {nid}  [{bname}]  <{label}>")
            await browse(child, depth + 1, max_depth, include_standard, seen)


async def main():
    p = argparse.ArgumentParser(description="Browse an OPC UA server's nodes.")
    p.add_argument("--url", required=True, help="opc.tcp://host:port endpoint")
    p.add_argument("--username", default=None)
    p.add_argument("--password", default=None)
    p.add_argument("--max-depth", type=int, default=4)
    p.add_argument(
        "--include-standard",
        action="store_true",
        help="Also show namespace 0 (standard server) nodes.",
    )
    p.add_argument("--timeout", type=float, default=10.0)
    args = p.parse_args()

    client = Client(args.url, timeout=args.timeout)
    if args.username:
        client.set_user(args.username)
    if args.password:
        client.set_password(args.password)

    await client.connect()
    try:
        print(f"Connected to {args.url}")
        print("Namespaces:")
        for i, ns in enumerate(await client.get_namespace_array()):
            print(f"  ns={i}: {ns}")
        print("\nNodes (Objects tree):")
        await browse(
            client.nodes.objects, 0, args.max_depth, args.include_standard, set()
        )
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
