#!/usr/bin/env bash
set -e
javac -cp funrt -d funrt funrt/ImmutableIntArray.java
javac -cp funrt -d funrt funrt/Run.java
