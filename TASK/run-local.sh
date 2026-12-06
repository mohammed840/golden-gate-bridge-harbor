#!/bin/sh
# Harbor collects the CAD; the signed-in host Astra grades it outside the solver.
set -eu
task_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
jobs_dir=${BRIDGE_JOBS_DIR:-"$PWD/bridge-jobs"}
name="bridge-$(date +%Y%m%d-%H%M%S)-$$"
ASTRA_API_KEY= harbor run --yes -p "$task_dir" --jobs-dir "$jobs_dir" --job-name "$name" --disable-verification --artifact /app/output/bridge.dxf "$@"
if [ -n "${BRIDGE_PYTHON:-}" ]; then
    exec "$BRIDGE_PYTHON" -B "$task_dir/score-job.py" "$jobs_dir/$name"
fi
exec uv run --no-project --isolated --python 3.12 --with ezdxf==1.4.3 --with numpy==2.2.6 --with Pillow==11.3.0 python -B "$task_dir/score-job.py" "$jobs_dir/$name"
