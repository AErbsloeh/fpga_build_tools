#!/bin/bash
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
home=$VIVADO_HOME
open -a Docker
until docker info > /dev/null 2>&1; do
    sleep 2
done
if ! docker ps --format '{{.Names}}' | grep -qx vivado_container; then
    docker run -d --init --rm --name vivado_container \
        --mount type=bind,source="$home",target=/home/user \
        --platform linux/amd64 x64-linux sleep infinity
fi
docker exec vivado_container pkill -f runner.sh
docker exec vivado_container pkill -f vivado
sleep 2
docker exec -d -u user vivado_container bash /home/user/jobs/runner.sh
echo "runner started, keeping the Mac awake, stop with Ctrl-C"
caffeinate -dimsu
