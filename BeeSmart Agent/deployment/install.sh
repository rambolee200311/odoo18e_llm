#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$HERE/deployment_tool.py" install --config "$HERE/deployment.conf" "$@"
