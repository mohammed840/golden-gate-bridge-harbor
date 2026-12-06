#!/bin/sh
set -eu
exec python /tests/grade.py /app/output/bridge.dxf /logs/verifier
