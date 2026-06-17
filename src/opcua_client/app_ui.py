"""Declarative UI for the OPC UA Client app.

Status elements are static and bound to status tags. The read variables and
write controls are built dynamically in ``setup()`` from the configured nodes:

- each read node becomes a Variable bound to its ``read_<i>`` tag (auto-updates)
- each write node becomes an input control whose value is polled by the
  application and pushed to the server when it changes.
"""

import logging

from pydoover import ui

from . import nodes
from .app_tags import OpcuaClientTags

log = logging.getLogger(__name__)


class OpcuaClientUI(ui.UI):
    connected = ui.BooleanVariable("Connected", value=OpcuaClientTags.connected)
    last_update = ui.DateTimeVariable("Last Update", value=OpcuaClientTags.last_update)
    last_write = ui.TextVariable("Last Write", value=OpcuaClientTags.last_write)
    last_error = ui.TextVariable("Last Error", value=OpcuaClientTags.last_error)

    async def setup(self):
        # Populated for the application to poll user input from.
        self.write_controls: list[tuple[dict, ui.Interaction]] = []

        for spec in nodes.read_specs(self.config):
            self.add_element(self._build_read_element(spec))

        for spec in nodes.write_specs(self.config):
            element = self._build_write_element(spec)
            self.add_element(element)
            self.write_controls.append((spec, element))

    def _build_read_element(self, spec: dict):
        definition = self.tags.get_definition(spec["tag_name"])
        tag_type = definition.tag_type if definition is not None else "string"
        kind = nodes.kind_from_tag_type(tag_type)

        binding = ui.bind_tag(spec["tag_name"], nodes.bind_type_for(kind))
        kwargs = {"name": spec["tag_name"]}
        if spec["units"]:
            kwargs["units"] = spec["units"]

        if kind == nodes.BOOLEAN:
            return ui.BooleanVariable(spec["display_name"], value=binding, **kwargs)
        if kind == nodes.STRING:
            return ui.TextVariable(spec["display_name"], value=binding, **kwargs)

        precision = 0 if kind == nodes.INTEGER else spec["precision"]
        return ui.NumericVariable(
            spec["display_name"], value=binding, precision=precision, **kwargs
        )

    def _build_write_element(self, spec: dict):
        kwargs = {"name": spec["name"]}
        if spec["units"]:
            kwargs["units"] = spec["units"]

        if spec["data_type"] == nodes.BOOLEAN:
            return ui.Switch(spec["display_name"], **kwargs)
        if spec["data_type"] == nodes.STRING:
            return ui.TextInput(spec["display_name"], **kwargs)
        return ui.FloatInput(spec["display_name"], **kwargs)
