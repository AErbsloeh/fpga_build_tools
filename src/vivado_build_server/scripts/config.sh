# shellcheck shell=bash
# Settings of the scripts in this folder. Priority: environment variable, vivado.config.sh of the
# project (searched from the current folder upwards), default.
# VIVADO_HOME: folder of vivado-on-silicon-mac-main (contains the folder jobs)
_env_home=${VIVADO_HOME:-}
_dir=$PWD
while true; do
    if [ -f "$_dir/vivado.config.sh" ]; then
        source "$_dir/vivado.config.sh"
        break
    fi
    [ "$_dir" = "/" ] && break
    _dir=$(dirname "$_dir")
done
VIVADO_HOME=${_env_home:-${VIVADO_HOME:-$HOME/vivado-on-silicon-mac-main}}
