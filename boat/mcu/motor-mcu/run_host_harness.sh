#!/usr/bin/env sh
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -d "$script_dir/../../../protocol" ]; then
  repo_root=$(CDPATH= cd -- "$script_dir/../../.." && pwd)
  motor_mcu="$repo_root/boat/mcu/motor-mcu"
  servo_chip="$repo_root/boat/mcu/Servo-Chip"
else
  repo_root=$(CDPATH= cd -- "$script_dir/.." && pwd)
  motor_mcu="$repo_root/motor-mcu"
  servo_chip="$repo_root/Servo-Chip"
fi
out=${TMPDIR:-/tmp}/boat-motor-adapter-harness
stdio_out=${TMPDIR:-/tmp}/boat-motor-adapter-host-stdio
cc -std=c11 -Wall -Wextra -Werror \
  -I"$repo_root/protocol/gen/C" \
  -I"$repo_root/protocol/gen/C/arsem_standalone" \
  -I"$motor_mcu" \
  -I"$repo_root/protocol" \
  "$motor_mcu/adapter.c" "$repo_root/protocol/led_control.c" \
  "$motor_mcu/host_harness.c" \
  -o "$out"
"$out"
cc -std=c11 -Wall -Wextra -Werror \
  -I"$repo_root/protocol/gen/C" \
  -I"$repo_root/protocol/gen/C/arsem_standalone" \
  -I"$motor_mcu" \
  -I"$repo_root/protocol" \
  "$motor_mcu/adapter.c" "$repo_root/protocol/led_control.c" \
  "$motor_mcu/host_stdio.c" \
  -o "$stdio_out"
python3 "$motor_mcu/host_integration.py" "$stdio_out"
mailbox_out=${TMPDIR:-/tmp}/boat-motor-pico-mailbox-shim
cc -std=c11 -Wall -Wextra -Werror \
  -I"$motor_mcu/tests/pico_shim" \
  -I"$servo_chip/include" \
  -I"$repo_root/protocol/gen/C" \
  -I"$repo_root/protocol/gen/C/arsem_standalone" \
  -I"$motor_mcu" \
  -I"$repo_root/protocol" \
  "$motor_mcu/adapter.c" "$repo_root/protocol/led_control.c" \
  "$motor_mcu/tests/pico_mailbox_shim.c" \
  -o "$mailbox_out"
"$mailbox_out"
