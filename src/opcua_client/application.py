"""Main application.

Each main loop iteration the app:

1. Ensures it has a live OPC UA session (reconnecting if needed).
2. Pushes any new values the user has entered in the UI write controls to the
   server (see :meth:`_process_writes`).
3. Reads every configured node and publishes it to its tag, which the bound UI
   variable displays automatically.
4. Updates the connection / status tags.
"""

import logging
import time

from pydoover.docker import Application

from .app_config import OpcuaClientConfig
from .app_tags import OpcuaClientTags
from .app_ui import OpcuaClientUI
from .opcua_client import OpcuaClient
from . import nodes

log = logging.getLogger(__name__)


class OpcuaClientApplication(Application):
    """Polls configured OPC UA read nodes and writes user input back to the server."""

    config_cls = OpcuaClientConfig
    tags_cls = OpcuaClientTags
    ui_cls = OpcuaClientUI

    async def setup(self):
        """Build the OPC UA client from config and open the initial session."""
        self.client = OpcuaClient(
            self.config.opcua_uri.value,
            username=self.config.username.value or None,
            password=self.config.password.value or None,
        )
        self._last_write_values: dict = {}
        self._last_error: str | None = None
        self.loop_target_period = max(1.0, float(self.config.poll_interval.value or 5))

        # Best-effort initial connect (also keeps startup logs informative).
        await self._ensure_connected()

    async def main_loop(self):
        """Process writes, read every node into its tag, and update status."""
        if not await self._ensure_connected():
            await self._set_status(connected=False)
            return

        await self._process_writes()

        specs = nodes.read_specs(self.config)
        failures = 0
        for spec in specs:
            definition = self.tags.get_definition(spec["tag_name"])
            kind = nodes.kind_from_tag_type(
                definition.tag_type if definition is not None else "string"
            )
            try:
                raw = await self.client.read(spec["node_id"])
                await self.tags.get_tag(spec["tag_name"]).set(
                    nodes.coerce_read(kind, raw)
                )
            except Exception as e:  # noqa: BLE001
                failures += 1
                self._last_error = f"Read {spec['node_id']}: {e}"
                log.warning(self._last_error)

        if specs and failures == len(specs):
            # Whole batch failed - assume the session dropped and reconnect.
            log.warning("All reads failed; reconnecting to %s", self.client.url)
            await self.client.disconnect()
            await self._set_status(connected=False)
            return

        await self._set_status(connected=True, ok=(failures == 0))

    async def _process_writes(self):
        """Write any changed UI input values back to their OPC UA nodes.

        The current value of each write control is polled; when it differs from
        the last value we wrote, it is coerced to the configured type and sent
        to the server. ``_last_write_values`` prevents re-writing unchanged
        input on every loop.
        """
        for spec, element in self.ui.write_controls:
            try:
                current = element.value
            except KeyError:
                continue  # nothing entered yet
            if current is None:
                continue
            if self._last_write_values.get(spec["name"]) == current:
                continue

            try:
                value = nodes.coerce_write(spec["data_type"], current)
                await self.client.write(spec["node_id"], value)
                self._last_write_values[spec["name"]] = current
                log.info("Wrote %r to %s", value, spec["node_id"])
                await self.tags.last_write.set(f"{spec['display_name']} = {value}")
            except Exception as e:  # noqa: BLE001
                self._last_error = f"Write {spec['node_id']}: {e}"
                log.error(self._last_error)
                await self.tags.last_error.set(self._last_error)

    async def _ensure_connected(self) -> bool:
        """Return True if connected, attempting a (re)connect if not."""
        if self.client.connected:
            return True
        try:
            await self.client.connect()
            self._last_error = None
            return True
        except Exception as e:  # noqa: BLE001
            self._last_error = f"Connection to {self.client.url} failed: {e}"
            log.warning(self._last_error)
            return False

    async def _set_status(self, connected: bool, ok: bool = True):
        """Update the connection / last-update / last-error status tags."""
        await self.tags.connected.set(connected)
        if connected and ok:
            await self.tags.last_update.set(time.time())
            await self.tags.last_error.set("")
        elif self._last_error:
            await self.tags.last_error.set(self._last_error)
