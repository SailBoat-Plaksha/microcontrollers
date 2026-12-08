#!/usr/bin/env sh
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -d "$script_dir/../../../../protocol" ]; then
  root=$(CDPATH= cd -- "$script_dir/../../../.." && pwd)
  sensor_mcu="$root/boat/mcu/sensor-mcu"
else
  root=$(CDPATH= cd -- "$script_dir/../.." && pwd)
  sensor_mcu="$root/sensor-mcu"
fi
out=${TMPDIR:-/tmp}/sensor-mcu-host
mkdir -p "$out"
inc="-I$sensor_mcu/host/fakes -I$sensor_mcu/include -I$root/protocol -I$root/protocol/gen/C -I$root/protocol/gen/C/arsem_standalone"
cc -std=c11 -Wall -Wextra -Werror $inc "$sensor_mcu/sensor_node.c" "$root/protocol/led_control.c" "$sensor_mcu/mailbox_transport.c" "$sensor_mcu/host/fakes/i2c.c" "$sensor_mcu/host/test_sensor.c" -o "$out/test_sensor"
cc -std=c11 -Wall -Wextra -Werror -I"$root/Sensor-Chip/include" "$root/Sensor-Chip/gps_protocol.c" "$sensor_mcu/host/test_gps.c" -o "$out/test_gps"
"$out/test_gps"
"$out/test_sensor"
cc -std=c11 -Wall -Wextra $inc "$sensor_mcu/sensor_node.c" "$root/protocol/led_control.c" "$sensor_mcu/mailbox_transport.c" "$sensor_mcu/host/fakes/i2c.c" "$sensor_mcu/host/harness.c" -o "$out/sensor-harness"
python3 "$sensor_mcu/host/test_harness.py" "$out/sensor-harness"
echo "Harness: $out/sensor-harness"
