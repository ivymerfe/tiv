#!/usr/bin/env bash
set -e
javac -cp funrt -d funrt funrt/ImmutableIntArray.java
javac -cp funrt -d funrt funrt/Run.java
clang -O2 -c funrt/funny_rt.c -o funrt/funny_rt.o
