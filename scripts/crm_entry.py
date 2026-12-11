"""Container entrypoint for the CRM image.

Sellbird's dashboard refuses any bind except loopback, on purpose. Inside a
container that loopback is unreachable from the host, so this script forwards
the container's port 5556 to the dashboard's own 127.0.0.1:5555. Compose
publishes 5556 only to the host's loopback (127.0.0.1:5555), so the dashboard
is never exposed beyond this machine, and its unlock token still applies.

Any command other than `dashboard` is passed straight to `sellbird`.
"""

import asyncio
import os
import subprocess  # nosec B404 - runs our own CLI with fixed arguments
import sys
import threading

LISTEN = ("0.0.0.0", 5556)  # nosec B104 - container-internal, published to host loopback only
TARGET = ("127.0.0.1", 5555)


async def _pipe(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        writer.close()


async def _handle(client_r, client_w):
    try:
        up_r, up_w = await asyncio.open_connection(*TARGET)
    except OSError:
        client_w.close()
        return
    await asyncio.gather(_pipe(client_r, up_w), _pipe(up_r, client_w))


def _forward():
    async def serve():
        server = await asyncio.start_server(_handle, *LISTEN)
        async with server:
            await server.serve_forever()

    asyncio.run(serve())


def main(argv):
    args = argv or ["dashboard"]
    if args[0] != "dashboard":
        os.execvp("sellbird", ["sellbird", *args])  # nosec B606 B607
    threading.Thread(target=_forward, daemon=True).start()
    return subprocess.call(["sellbird", *args])  # nosec B603 B607


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
