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
export STREAMLIT_SERVER_ADDRESS=0.0.0.0
export STREAMLIT_SERVER_PORT="$PORT"
export STREAMLIT_SERVER_HEADLESS=true
export STREAMLIT_SERVER_ENABLECORS=false
export STREAMLIT_SERVER_ENABLEXSRFPROTECTION=false

exec streamlit run upload-yuancheng.py \
    --server.address=0.0.0.0 \
    --server.port="$PORT" \
    --server.headless=true \
    --server.enableCORS=false \
    --server.enableXsrfProtection=false
