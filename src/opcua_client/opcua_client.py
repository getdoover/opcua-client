"""Thin async wrapper around the asyncua OPC UA client.

Handles connection lifecycle, optional username/password authentication, node
caching, and typed reads / writes. The application layer is responsible for
deciding *when* to (re)connect; this class only reports its connection state.
"""

import asyncio
import logging

from asyncua import Client, ua

log = logging.getLogger(__name__)


class OpcuaClient:
    def __init__(
        self,
        url: str,
        username: str | None = None,
        password: str | None = None,
        connect_timeout: float = 10.0,
    ):
        self.url = url
        self.username = username or None
        self.password = password or None
        self.connect_timeout = connect_timeout

        self.client: Client | None = None
        self._connected = False
        self._nodes: dict = {}

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self) -> None:
        """Open a session to the server, applying auth if configured."""
        client = Client(self.url, timeout=self.connect_timeout)
        if self.username:
            client.set_user(self.username)
        if self.password:
            client.set_password(self.password)

        await client.connect()
        self.client = client
        self._connected = True
        self._nodes = {}
        log.info("Connected to OPC UA server at %s", self.url)

    async def disconnect(self) -> None:
        """Close the session. Safe to call when already disconnected."""
        client, self.client = self.client, None
        self._connected = False
        self._nodes = {}
        if client is not None:
            try:
                await client.disconnect()
            except Exception as e:  # noqa: BLE001 - best-effort cleanup
                log.warning("Error during disconnect: %s", e)

    def _get_node(self, node_id: str):
        node = self._nodes.get(node_id)
        if node is None:
            node = self.client.get_node(node_id)
            self._nodes[node_id] = node
        return node

    async def read(self, node_id: str):
        """Read and return the current value of a node."""
        if not self._connected or self.client is None:
            raise ConnectionError("Not connected to OPC UA server")
        node = self._get_node(node_id)
        return await node.read_value()

    async def write(self, node_id: str, value) -> None:
        """Write a value to a node.

        asyncua infers the server's variant type from the node's DataType when
        handed a bare Python value, so coercion to the right OPC UA type happens
        automatically. We fall back to an explicit cast if that inference fails.
        """
        if not self._connected or self.client is None:
            raise ConnectionError("Not connected to OPC UA server")
        node = self._get_node(node_id)
        try:
            await node.write_value(value)
        except ua.UaError:
            variant_type = await node.read_data_type_as_variant_type()
            await node.write_value(ua.DataValue(ua.Variant(value, variant_type)))


async def probe_values(
    url: str,
    username: str | None,
    password: str | None,
    node_ids: list[str],
    timeout: float = 8.0,
) -> dict:
    """Briefly connect and read the given nodes once, for type detection.

    Best-effort: returns whatever could be read; failures are swallowed.
    """
    client = OpcuaClient(url, username, password, connect_timeout=timeout)
    out: dict = {}
    try:
        await asyncio.wait_for(client.connect(), timeout=timeout)
        for node_id in node_ids:
            try:
                out[node_id] = await client.read(node_id)
            except Exception as e:  # noqa: BLE001
                log.debug("Could not sample %s: %s", node_id, e)
    finally:
        await client.disconnect()
    return out
