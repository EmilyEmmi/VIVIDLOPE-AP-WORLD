from __future__ import annotations
import asyncio
import bsdiff4
import websockets
import functools

import Utils

from MultiServer import Endpoint
from Utils import async_start, logging
from worlds.vividlope.LinuxProxy import proxy, proxy_loop

# The proxy stuff was lifted from the DELTARUNE client

# Try importing gui_enabled in Utils first before trying to import them from CommonClient
# Core AP will be officially moving it to Utils in the future, so this is in accommodation for that
gui_loaded_from_utils: bool = False
try:
    from Utils import gui_enabled

    gui_loaded_from_utils = True
except ImportError:
    pass

from CommonClient import ClientCommandProcessor, CommonContext as SuperContext, get_base_parser, server_loop

if not gui_loaded_from_utils:
    from CommonClient import gui_enabled

class VividlopeCommandProcessor(ClientCommandProcessor):
    def __init__(self, ctx):
        super().__init__(ctx)

    def _cmd_resync(self):
        """Manually trigger a resync."""
        if isinstance(self.ctx, VividlopeContext):
            self.output(f"Syncing items.")
            self.ctx.syncing = True

    async def _cmd_proxy(self, port: int = 38281):
        """Creates a proxy between Archipelago Server and your game"""
        self.ctx.proxy = websockets.serve(
            functools.partial(proxy, ctx=self.ctx),
            host="localhost",
            port=port,
            ping_timeout=999999,
            ping_interval=999999,
        )
        self.ctx.proxy_task = asyncio.create_task(proxy_loop(self.ctx), name="ProxyLoop")

        await self.ctx.proxy
        self.output(f"You should now be able to connect to localhost:{port} in game")
        await self.ctx.proxy_task


class VividlopeContext(SuperContext):
    tags = {"TextOnly"}
    game = "VIVIDLOPE"
    command_processor = VividlopeCommandProcessor
    items_handling = 0b111
    proxy = None
    connected = False
    authenticated = False
    proxy_endpoint: Endpoint = None
    proxy_task = None
    proxy_server_msgs = []
    proxy_message_queue = []
    room_info = {}
    connected_msg = {}
    is_processing_outgoing_messages = False

    def __init__(self, server_address, password):
        super().__init__(server_address, password)
        self.game = "VIVIDLOPE"

    def is_connected(self) -> bool:
        return self.server and self.server.socket.open

    def is_proxy_connected(self) -> bool:
        return self.proxy_endpoint and self.proxy_endpoint.socket.open

    async def disconnect_proxy(self):
        if self.proxy_endpoint and not self.proxy_endpoint.socket.closed:
            await self.proxy_endpoint.socket.close()
        if self.proxy_task is not None:
            await self.proxy_task

    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict):
        super().on_package(cmd, args)
        if self.proxy != None:
            logging.info(f"Server -> Proxy | {args}")
        if cmd == "Connected":
            self.game = self.slot_info[self.slot].game
            self.connected_msg = args
            self.connected = True
            self.authenticated = True
        elif cmd == "RoomInfo":
            self.room_info = args
            logging.info(f"Room info received: {args}")
        elif self.proxy != None:
            if cmd != "PrintJSON":
                self.proxy_server_msgs.append(args)

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago VIVIDLOPE Proxy"
        ui.logging_pairs = [("Client", "Archipelago")]
        return ui


def main():
    Utils.init_logging("VividlopeProxy", exception_logger="Client")

    async def _main():
        ctx = VividlopeContext(None, None)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")

        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()

        await ctx.exit_event.wait()
        await ctx.shutdown()

    import colorama

    colorama.init()

    asyncio.run(_main())
    colorama.deinit()


if __name__ == "__main__":
    parser = get_base_parser(description="VIVIDLOPE proxy.")
    args = parser.parse_args()
    main()
