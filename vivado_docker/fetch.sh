#!/bin/bash
set -e
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
home=$VIVADO_HOME
mkdir -p "$2"
cp -r "$home/jobs/$1/out/." "$2/"
