#!/usr/bin/env bash
set -eu

ccy=${1:?usage: t564u_on_gate_fail.sh <ccy>}
paths=("data/$ccy" "history/$ccy" data/mesa history/mesa)
git checkout --no-overlay HEAD -- "${paths[@]}"
git clean -fdq -- "${paths[@]}"
