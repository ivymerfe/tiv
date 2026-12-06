#!/usr/bin/env bash
set -e
f=$1
fn=$2
shift 2
cls=$(basename "$f" .funny)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
python3 -m funco.main "$f" -o "$d/$cls.class"
java -cp "$d:funrt" Run "$cls" "$fn" "$@"
