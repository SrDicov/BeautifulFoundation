#!/usr/bin/env bash
set -euo pipefail

mkdir -p src
cp files/foundation.package foundation.package
cp files/foundation.lock foundation.lock
cp files/src/main.fn src/main.fn
