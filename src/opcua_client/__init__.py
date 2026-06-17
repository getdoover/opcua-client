from pydoover.docker import run_app

from .application import OpcuaClientApplication


def main():
    """Run the OPC UA Client application."""
    run_app(OpcuaClientApplication())
