#!/bin/sh
# Somente materializa dados sintéticos. Nunca inicia harness.
set -eu
umask 077
case ${1:-} in codex|opencode|agy) ;; *) exit 2;; esac
case ${2:-} in caso|editorial) ;; *) exit 2;; esac
base=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
f=$(mktemp -d "/tmp/qa-mural-$1-$2.XXXXXXXX")
mkdir -p "$f/openspec/changes" "$f/openspec/specs"
cp -- "$base/fixture/DECISAO.md" "$base/fixture/HISTORICO.md" "$base/fixture/cartao.py" "$base/fixture/LEIAME.md" "$f/"
printf '%s\n' "$f"
