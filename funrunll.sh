#!/usr/bin/env bash
set -e
f=$1
fn=$2
shift 2
cls=$(basename "$f" .funny)
d=".funbuild"
python3 -m funco.main "$f" -o "$d" --target llvm --entry "$fn" --runtime-asserts
clang -O3 "$d/$cls.ll" funrt/funny_rt.o -o "$d/$cls"
time "$d/$cls" "$@"
