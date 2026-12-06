#!/usr/bin/env bash
set -e
f=$1
fn=$2
shift 2
cls=$(basename "$f" .funny)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
python3 -m funco.main "$f" -o "$d" --target llvm --entry "$fn"
clang -O1 "$d/$cls.ll" funrt/funny_rt.o -o "$d/$cls"
"$d/$cls" "$@"
