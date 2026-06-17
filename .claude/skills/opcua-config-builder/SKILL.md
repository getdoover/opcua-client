---
name: opcua-config-builder
description: >-
  Generate the configuration for the OPC UA Client Doover app from a user's
  description of their OPC UA server. Gathers the server address, optional
  credentials and the nodes to read/write, can browse a live server to discover
  available NodeIds and auto-detect their types, validates the chosen nodes, and
  produces ready-to-paste app config JSON. TRIGGER on "generate opcua config",
  "configure the opcua client", "set up my opcua nodes", "build an opcua client
  config", "browse my opcua server", or when a user describes an OPC UA server
  they want this app to read/write.
---

# OPC UA Client Config Builder

Help the user produce a valid configuration for the **OPC UA Client** Doover app
(this repo). The end product is a JSON config object that the user pastes into
the app's configuration in the Doover admin panel — or into
`simulators/app_config.json` for local testing.

## What the final config looks like

```json
{
    "opcua_uri": "opc.tcp://192.168.1.10:4840",
    "username": "",
    "password": "",
    "poll_interval": 5.0,
    "read_nodes": [
        {"node_id": "ns=2;s=Temperature", "display_name": "Tank Temperature", "data_type": "float", "units": "degC", "decimal_places": 1}
    ],
    "write_nodes": [
        {"node_id": "ns=2;s=Setpoint", "display_name": "Pump Setpoint", "data_type": "float", "units": "%"}
    ]
}
```

Field rules (these mirror the app's config schema):

- `opcua_uri` — `opc.tcp://host:port` endpoint. **Required.**
- `username` / `password` — leave `""` for anonymous access.
- `poll_interval` — seconds between reads (number, minimum effective 1).
- `read_nodes[]` — `node_id` (required), `display_name`, `data_type`
  (`auto`/`float`/`integer`/`boolean`/`string`), `units`, `decimal_places`.
- `write_nodes[]` — `node_id` (required), `display_name`, `data_type`
  (`float`/`integer`/`boolean`/`string` — **not** `auto`), `units`.

## Procedure

### 1. Gather the server details

Ask the user for (only what's missing):

- The **OPC UA endpoint** (`opc.tcp://...`).
- Whether it needs a **username/password** (default: anonymous).
- How often to read (**poll interval**, default 5s).

### 2. Discover the nodes

Find out which nodes they want. Two paths:

- **They already know the NodeIds** → collect each one with a friendly display
  name, and whether it's read or write.
- **They don't know the NodeIds** (or want to confirm them) → offer to **browse
  the live server**. Only do this if the server is reachable from this machine.

  ```bash
  uv run --with asyncua python .claude/skills/opcua-config-builder/scripts/opcua_browse.py \
      --url opc.tcp://HOST:4840 [--username U --password P] [--max-depth 4]
  ```

  This prints the address-space tree with each variable's NodeId, browse name,
  current value and Python type. Use it to help the user pick nodes and to
  suggest sensible `data_type` and `display_name` values.

### 3. Build and validate the config

Write a small spec file describing the choices, then run the builder. When the
server is reachable, the builder connects, reads each node to confirm it's valid,
auto-detects types for `auto` reads, and fills in display names from the server's
browse names where the user didn't supply one.

Spec format (`reads`/`writes` accept a bare NodeId string or an object):

```json
{
  "opcua_uri": "opc.tcp://HOST:4840",
  "username": "", "password": "", "poll_interval": 5.0,
  "reads": [
    "ns=2;s=Temperature",
    {"node_id": "ns=2;s=Level", "display_name": "Tank Level", "data_type": "auto", "units": "%", "decimal_places": 1}
  ],
  "writes": [
    {"node_id": "ns=2;s=Setpoint", "data_type": "float", "units": "%"}
  ]
}
```

Run it:

```bash
# Validate against the live server (recommended)
uv run --with asyncua python .claude/skills/opcua-config-builder/scripts/build_config.py --spec spec.json

# Offline (server not reachable) — no validation/auto-detection
uv run --with asyncua python .claude/skills/opcua-config-builder/scripts/build_config.py --spec spec.json --no-validate

# Also write straight to the local simulator config
uv run --with asyncua python .claude/skills/opcua-config-builder/scripts/build_config.py --spec spec.json --write simulators/app_config.json
```

The script prints the final config JSON to stdout and reports any nodes that
could not be read (exit code 2) so you can fix NodeIds with the user.

### 4. Deliver the result

- Show the user the generated config JSON.
- Tell them where it goes:
  - **On a device:** paste it into the OPC UA Client app's configuration in the
    Doover admin panel.
  - **Local testing:** save it as `simulators/app_config.json`, then `doover app run`.
- If any nodes failed validation, list them and offer to browse the server again
  to find the correct NodeIds.

## Notes

- The scripts only need `asyncua`; `uv run --with asyncua` fetches it on demand,
  so the skill works even outside this repo's virtualenv.
- For write nodes, `data_type` must be concrete (`float`/`integer`/`boolean`/
  `string`); the builder resolves `auto`/blank to the server's detected type, or
  `float` if it can't read it.
- If the server is only reachable from the device (not from where you're
  running), generate the config with `--no-validate` and set explicit
  `data_type` values, then verify on the device via the app's status panel.
