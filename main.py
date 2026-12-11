"""Enzonic/Docker entrypoint shim.

The long-running server is started by ``enzonic-entrypoint.sh``.  This module
is kept as a conventional Python entrypoint for platforms that invoke
``python main.py`` directly.
"""

from enzonic_proxy import main


if __name__ == "__main__":
    raise SystemExit(main())
