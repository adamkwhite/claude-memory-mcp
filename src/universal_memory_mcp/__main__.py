"""Console-script entry point (``universal-memory-mcp``), also ``python -m universal_memory_mcp``.

Dispatches before importing the server: ``server_fastmcp`` builds its memory
server at import time, which loads and validates config and creates storage.
``config show`` must still work when the config file is the thing that's broken.
"""

import sys


def main() -> None:
    if sys.argv[1:2] == ["config"]:
        from .config import cli

        raise SystemExit(cli(sys.argv[2:]))
    if sys.argv[1:2] == ["export"]:
        from .exporters.cli import cli as export_cli

        raise SystemExit(export_cli(sys.argv[2:]))

    from .server_fastmcp import main as run_server

    run_server()


if __name__ == "__main__":
    main()
