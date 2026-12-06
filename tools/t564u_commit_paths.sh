#!/usr/bin/env bash
set -eu

ccy=${1:?usage: t564u_commit_paths.sh <ccy> <ok>}
case "${2:-}" in
  false) printf '%s\n' "logs/$ccy/refresh_gate.json" ;;
  true) printf '%s\n' "data/$ccy" "history/$ccy" "logs/$ccy" data/mesa history/mesa ;;
  *) echo 'usage: t564u_commit_paths.sh <ccy> <true|false>' >&2; exit 2 ;;
esac
