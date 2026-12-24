#!/usr/bin/env bash
# One spiral fit with (or without) hints.
# usage: fit.sh INPUTS_JSON STORE.vcobj Z0 Z1 SEED OUT_DIR
# needs VILLA (a checkout of ScrollPrize/villa, in which spiral-fitting works) and PYTHON (its environment)
set -euo pipefail
inputs=$(realpath "$1") store=$(realpath "$2") z0=$3 z1=$4 seed=$5
mkdir -p "$6"; out=$(realpath "$6"); here=$(cd "$(dirname "$0")" && pwd)
cp "$store" "$out/store.vcobj" # the fitter writes into its store
export FIT_SPIRAL_OUT_DIR=$out FIT_SPIRAL_SKIP_SAVE_MESH=${SKIP_MESH:-}
[ -n "$FIT_SPIRAL_SKIP_SAVE_MESH" ] || unset FIT_SPIRAL_SKIP_SAVE_MESH
FIT_SPIRAL_CONFIG_OVERRIDES=$("${PYTHON:-python}" "$here/fit_config.py" "$z0" "$z1" "$seed"); export FIT_SPIRAL_CONFIG_OVERRIDES
"${PYTHON:-python}" "$VILLA/spiral-fitting/fit_spiral.py" --inputs "$inputs" --object-store "$out/store.vcobj" \
  --object-store-author wraplink --cache "$out/cache"
