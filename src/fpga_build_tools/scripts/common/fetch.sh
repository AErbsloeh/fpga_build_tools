#!/bin/bash
# Copies the results of a job: fetch.sh NAME DEST   (JOBS_DIR is set by the CLI)
set -e
mkdir -p "$2"
cp -r "${JOBS_DIR:?}/$1/out/." "$2/"
