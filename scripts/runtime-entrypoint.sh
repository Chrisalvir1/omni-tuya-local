#!/bin/sh
set -eu
# Keep the bundled integration outside the persistent configuration mount.
mkdir -p /config/custom_components
if [ ! -e /config/custom_components/omni_tuya_local ]; then
    cp -R /opt/omni/custom_components/omni_tuya_local /config/custom_components/omni_tuya_local
fi
exec "$@"
