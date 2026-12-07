#!/usr/bin/env bash
set -e
f=$1
fn=$2
shift 2
cls=$(basename "$f" .funny)
d=".funbuild"
python3 -m funco.main "$f" -o "$d" --runtime-asserts
time java -cp "$d:funrt" Run "$cls" "$fn" "$@"
