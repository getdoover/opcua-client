"""A small OPC UA server for exercising the OPC UA Client app locally.

Exposes a handful of typed nodes under namespace index 2 that drift over time
and are writable, so both reading and writing can be tested end to end:

  ns=2;s=Temperature   (float,   read - drifts around 25.0)
  ns=2;s=Pressure      (float,   read - drifts around 4.0)
  ns=2;s=Counter       (int,     read - increments each second)
  ns=2;s=PumpRunning   (bool,    read - toggles occasionally)
  ns=2;s=Status        (string,  read - "OK" / "WARN")
  ns=2;s=Setpoint      (float,   write target, default 50.0)
"""

import asyncio
import logging
import random

from asyncua import Server

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("opcua-sim")

ENDPOINT = "opc.tcp://0.0.0.0:4840"
NAMESPACE = "http://doover.com/opcua-sim"


async def run():
    server = Server()
    await server.init()
    server.set_endpoint(ENDPOINT)
    server.set_server_name("Doover OPC UA Simulator")

    idx = await server.register_namespace(NAMESPACE)
    obj = await server.nodes.objects.add_object(idx, "Sim")

    temperature = await obj.add_variable(f"ns={idx};s=Temperature", "Temperature", 25.0)
    pressure = await obj.add_variable(f"ns={idx};s=Pressure", "Pressure", 4.0)
    counter = await obj.add_variable(f"ns={idx};s=Counter", "Counter", 0)
    pump = await obj.add_variable(f"ns={idx};s=PumpRunning", "PumpRunning", False)
    status = await obj.add_variable(f"ns={idx};s=Status", "Status", "OK")
    setpoint = await obj.add_variable(f"ns={idx};s=Setpoint", "Setpoint", 50.0)

    for node in (temperature, pressure, counter, pump, status, setpoint):
        await node.set_writable()

    log.info("OPC UA simulator running at %s (namespace index %s)", ENDPOINT, idx)

    async with server:
        count = 0
        while True:
            await asyncio.sleep(1)
            count += 1
            await temperature.write_value(round(25.0 + random.uniform(-2, 2), 2))
            await pressure.write_value(round(4.0 + random.uniform(-0.5, 0.5), 2))
            await counter.write_value(count)
            if random.random() < 0.1:
                await pump.write_value(not await pump.read_value())
            await status.write_value("WARN" if random.random() < 0.05 else "OK")


def main():
    asyncio.run(run())


if __name__ == "__main__":
    main()
