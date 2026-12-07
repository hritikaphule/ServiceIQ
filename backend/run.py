"""Entry point for local/dev runs (and the Docker image).

Runs uvicorn's server loop directly with an explicit SelectorEventLoop on
Windows, instead of going through `uvicorn.run()` / the `uvicorn` CLI.

Why: uvicorn hard-codes ProactorEventLoop for its main loop on Windows
(see uvicorn.loops.asyncio.asyncio_loop_factory) unless --reload or
multiple workers are in play, regardless of the ambient asyncio event loop
policy. Proactor doesn't support add_reader/add_writer, which both aiomqtt
and the embedded amqtt broker (app/mqtt_client.py) need. Driving
Server.serve() through asyncio.run(..., loop_factory=...) ourselves is the
supported way to control which loop class actually gets used.
"""

import asyncio
import sys

import uvicorn


def main() -> None:
    config = uvicorn.Config("app.main:app", host="0.0.0.0", port=8000)
    server = uvicorn.Server(config)

    if sys.platform == "win32":
        asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)
    else:
        asyncio.run(server.serve())


if __name__ == "__main__":
    main()
