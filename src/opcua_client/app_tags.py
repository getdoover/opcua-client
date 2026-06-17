import logging

from pydoover.tags import Tags, Tag, Boolean, Number, String

from . import nodes
from .opcua_client import probe_values

log = logging.getLogger(__name__)


class OpcuaClientTags(Tags):
    # Connection / status tags (bound to the status UI elements).
    connected = Boolean(default=False)
    last_update = Number(default=None)
    last_write = String(default="")
    last_error = String(default="")

    async def setup(self):
        """Add one live tag per configured read node.

        For nodes left as 'auto', briefly connect to the server to sample the
        value and infer its type. This is best-effort: if the server is
        unreachable at startup, auto nodes fall back to a string display.
        """
        specs = nodes.read_specs(self.config)

        auto_ids = [s["node_id"] for s in specs if s["data_type"] == nodes.AUTO]
        samples = {}
        if auto_ids:
            try:
                samples = await probe_values(
                    self.config.opcua_uri.value,
                    self.config.username.value or None,
                    self.config.password.value or None,
                    auto_ids,
                )
            except Exception as e:  # noqa: BLE001
                log.warning("Could not sample node types at startup: %s", e)

        for s in specs:
            kind = nodes.resolve_kind(s["data_type"], samples.get(s["node_id"]))
            self.add_tag(
                s["tag_name"],
                Tag(nodes.tag_type_for(kind), default=None, live=True),
            )
