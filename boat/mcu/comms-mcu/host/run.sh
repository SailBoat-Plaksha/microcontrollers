#!/bin/sh
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -d "$script_dir/../../../../protocol" ]; then
  ROOT=$(CDPATH= cd -- "$script_dir/../../../.." && pwd)
  COMMS="$ROOT/boat/mcu/comms-mcu"
else
  ROOT=$(CDPATH= cd -- "$script_dir/../.." && pwd)
  COMMS="$ROOT/comms-mcu"
fi
OUT=${TMPDIR:-/tmp}/boat-comms-relay-host-test
cc -std=c11 -Wall -Wextra -Werror \
  -I"$COMMS/include" \
  -I"$ROOT/protocol" \
  -I"$ROOT/protocol/gen/C" \
  -I"$ROOT/protocol/gen/C/arsem_standalone" \
  "$COMMS/relay.c" "$COMMS/modem.c" \
  "$COMMS/host/test_relay.c" \
  -o "$OUT"
"$OUT"
MAILBOX_OUT=${TMPDIR:-/tmp}/boat-comms-mailbox-host-test
cc -std=c11 -Wall -Wextra -Werror \
  -I"$COMMS/host/fakes" \
  -I"$COMMS/include" \
  -I"$ROOT/protocol" \
  -I"$ROOT/protocol/gen/C" \
  -I"$ROOT/protocol/gen/C/arsem_standalone" \
  "$COMMS/mailbox_transport.c" "$COMMS/relay.c" \
  "$COMMS/modem.c" "$COMMS/host/test_mailbox_transport.c" \
  -o "$MAILBOX_OUT"
"$MAILBOX_OUT"
RUNTIME_OUT=${TMPDIR:-/tmp}/boat-comms-main-runtime-host-test
cc -std=c11 -Wall -Wextra -Werror \
  -I"$COMMS/host/fakes" \
  -I"$COMMS/include" \
  -I"$COMMS" \
  -I"$ROOT/protocol" \
  -I"$ROOT/protocol/gen/C" \
  -I"$ROOT/protocol/gen/C/arsem_standalone" \
  "$COMMS/host/test_main_runtime.c" \
  "$COMMS/mailbox_transport.c" "$COMMS/relay.c" \
  "$COMMS/modem.c" \
  -o "$RUNTIME_OUT"
"$RUNTIME_OUT"
