# OPC UA Client

A configurable Doover device app that acts as a general-purpose **OPC UA client**.
Point it at any OPC UA server, list the nodes you want to read and (optionally) the
nodes you want to write, and the app brings those values straight into the Doover UI —
no code required.

- **Read** any number of nodes and display their live values in Doover (numeric,
  boolean and text values are all supported, with optional units and decimal places).
- **Write** to nodes directly from the Doover UI using input controls.
- **Auto type detection** — leave a read node's type as `auto` and the app infers it
  from the server on startup, or pin it explicitly (`float`, `integer`, `boolean`,
  `string`).
- Optional username / password authentication, automatic reconnection, and a status
  panel showing the connection state, last update time, last write and last error.

## Configuration

| Setting | Description |
|---------|-------------|
| **OPC UA Server Address** | Endpoint URL, e.g. `opc.tcp://192.168.1.10:4840` |
| **Username / Password** | Optional credentials. Leave blank for anonymous access. |
| **Poll Interval (seconds)** | How often the configured nodes are read. |
| **Read Nodes** | List of nodes to read and display. Each has a Node ID, display name, data type (`auto`/`float`/`integer`/`boolean`/`string`), units and decimal places. |
| **Write Nodes** | List of nodes the user can write to. Each has a Node ID, display name, data type and units. |

**Node IDs** use standard OPC UA syntax, for example:

- `ns=2;i=3` — numeric identifier
- `ns=2;s=Temperature` — string identifier
- `ns=3;s="DB_OPCUA_AnalogValues"."LevelTank1"` — structured (e.g. Siemens) identifier

### Example configuration

```json
{
    "opcua_uri": "opc.tcp://192.168.1.10:4840",
    "username": "",
    "password": "",
    "poll_interval": 5.0,
    "read_nodes": [
        {"node_id": "ns=2;s=Temperature", "display_name": "Tank Temperature", "data_type": "float", "units": "degC", "decimal_places": 1},
        {"node_id": "ns=2;s=Level", "display_name": "Tank Level", "data_type": "auto", "units": "%"},
        {"node_id": "ns=2;s=PumpRunning", "display_name": "Pump Running", "data_type": "boolean"}
    ],
    "write_nodes": [
        {"node_id": "ns=2;s=Setpoint", "display_name": "Pump Setpoint", "data_type": "float", "units": "%"}
    ]
}
```

### How values reach the UI

Each read node is published to a Doover tag and bound to a UI variable, so the
dashboard updates automatically every poll. Each write node becomes an input control;
when you enter a new value it is coerced to the configured type and written to the
server, and the "Last Write" status field is updated.

### Status panel

The app always shows a small status block so you can see the connection at a glance:

| Field | Meaning |
|-------|---------|
| **Connected** | Whether a live OPC UA session is currently open. |
| **Last Update** | Timestamp of the most recent successful read cycle. |
| **Last Write** | The most recent value written to the server, and which node. |
| **Last Error** | The most recent connection / read / write error (blank when healthy). |

If the whole read batch fails, the app drops the session and reconnects on the next
loop, so transient network or PLC restarts recover automatically.

## Installing on a device

1. In the Doover admin panel, add the **OPC UA Client** app to your device.
2. Open the app's configuration and set the **OPC UA Server Address** (and
   credentials if the server requires them).
3. Add a **Read Node** for each value you want to display, and a **Write Node** for
   each value you want to control.
4. Save. The configured values appear on the device dashboard and update every poll
   interval.

## Generating the config with Claude (skill)

This repo ships a [Claude Code](https://claude.com/claude-code) skill,
**`opcua-config-builder`**, that turns a description of your OPC UA server into a
ready-to-use config. It can browse a live server to discover NodeIds, auto-detect
each node's data type, and validate your selections before producing the JSON.

It lives in `.claude/skills/opcua-config-builder/`.

### Installing the skill

- **Working inside this repo:** nothing to do — Claude Code automatically loads
  project skills from `.claude/skills/` when you open the repo.
- **Using it from anywhere:** copy (or symlink) the skill into your personal skills
  directory:

  ```bash
  cp -r .claude/skills/opcua-config-builder ~/.claude/skills/
  ```

The skill's helper scripts only need `asyncua`, which is fetched on demand via
`uv run --with asyncua ...`, so no project virtualenv is required.

### Using the skill

Ask Claude something like *"generate an OPC UA client config"*, *"configure the
opcua client for my server"*, or *"browse my opcua server"*. Claude will:

1. Ask for your server endpoint, optional credentials and poll interval.
2. Optionally **browse the live server** to list available nodes:

   ```bash
   uv run --with asyncua python .claude/skills/opcua-config-builder/scripts/opcua_browse.py \
       --url opc.tcp://HOST:4840 [--username U --password P]
   ```

3. **Validate and build** the config (connecting to read each node, auto-detecting
   types and filling display names from the server):

   ```bash
   uv run --with asyncua python .claude/skills/opcua-config-builder/scripts/build_config.py \
       --spec spec.json [--write simulators/app_config.json] [--no-validate]
   ```

4. Hand you the final config JSON to paste into the app's configuration in the
   Doover admin panel (or save to `simulators/app_config.json` for local testing).

You can also run the scripts directly without Claude if you prefer — see the
header comment in each script for the full options.

## Running locally

A bundled simulator provides a real OPC UA server with a handful of changing,
writable nodes (`Temperature`, `Pressure`, `Counter`, `PumpRunning`, `Status`,
`Setpoint`) so you can try the app end to end:

```bash
doover app run
```

This starts the device agent, the OPC UA simulator and the app together (see
`simulators/docker-compose.yml`). The app is pre-configured against the simulator in
`simulators/app_config.json`.

## Testing

```bash
uv run pytest tests
```

## Project structure

```
src/opcua_client/
  application.py    Main application - polls reads, processes writes, manages connection
  app_config.py     Config schema (server address, auth, read/write node lists)
  app_tags.py       Declarative tags (status + one live tag per read node)
  app_ui.py         Declarative UI (status panel + dynamic read/write elements)
  opcua_client.py   Async OPC UA client wrapper (connect, read, write, type probe)
  nodes.py          Shared helpers for parsing nodes and coercing values
simulators/         Local OPC UA server + docker-compose for testing
tests/              Import / config / wiring tests
.claude/skills/opcua-config-builder/   Claude skill: browse a server & generate config
```

## Troubleshooting

| Symptom | Likely cause / fix |
|---------|--------------------|
| **Connected = false**, error mentions connection | Check the server address/port and that the OPC UA server is reachable from the device. If the server requires authentication, set the username and password. |
| A read value never appears | Verify the **Node ID** is correct (namespace index and identifier). Many servers expose a browse tree you can use to confirm the exact NodeId. |
| A numeric value shows as text | The node's value arrived as a string, or its type is `auto` and was sampled while the server was down. Set the node's **Data Type** explicitly to `float` or `integer`. |
| Writes don't take effect | Confirm the node is writable on the server and that the **Data Type** matches what the server expects. Check the **Last Error** field. |
| Values update slowly | Lower the **Poll Interval (seconds)**. The loop runs at most once per second. |
