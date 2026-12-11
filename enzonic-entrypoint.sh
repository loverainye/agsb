#!/bin/sh
set -eu

# Enzonic supplies PORT for the long-running HTTP server.  A local default
# keeps the image useful when it is run directly with `docker run`.
PORT="${PORT:-8501}"
case "$PORT" in
    ''|*[!0-9]*) echo "Enzonic: PORT must be an integer" >&2; exit 2 ;;
esac
if [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
    echo "Enzonic: PORT must be between 1 and 65535" >&2
    exit 2
fi

# Never reuse the platform HTTP port for sing-box.  Users can override this
# with SINGBOX_PORT (or the legacy VMPT variable) in deployment settings.
export SINGBOX_PORT="${SINGBOX_PORT:-${VMPT:-49999}}"
# The proxy owns the public port. It forwards the VMess WebSocket path to
# SINGBOX_PORT and sends all other HTTP traffic to an internal Streamlit port.
exec python3 enzonic_proxy.py
