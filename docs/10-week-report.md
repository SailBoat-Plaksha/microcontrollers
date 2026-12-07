**WEEK 1 — 24–30 Aug: The boat remembered how to work.** This week, we brought the spring boat back to life after the summer break. We
rebuilt the Pico SDK, MicroPython and Python toolchains from scratch, re-flashed Servo-Chip and the LoRA stations, and smoke-tested every old path until it ran cleanly again.
Physically, we inventoried and labelled every Pico, radio, driver, encoder and receiver, put the motors in a clamped rig with linkages removed, and separated motor power
from logic power on the bench supply. This mattered because we could not improve a system we could not trust: by the end of the week
we had a working baseline, a wiring log, and a clear suspect for the redesign — the fragile JSON/USB command chain underneath everything.

**WEEK 2 — 31 Aug–6 Sep: The motors that lied to us.** This week, we worked on understanding the sail and rudder actuators properly, because Week 1 had shown the boat moved but
its feedback could not be trusted. We read the old `Servo()` code and found it blocked until a move finished, so STOP and RC changes were ignored mid-move, and on timeout it stored
the target angle as if it were the real position. On the bench we ran both motors uncoupled at low PWM, hand-turned each shaft through a full revolution, probed the PWM/direction/standby lines, and
measured the RC receiver pulses at neutral and at both ends, which also exposed the encoder counts-per-revolution disagreement (400 vs 830). That physical work turned into a hard specification for everything that followed:
moves must be non-blocking, position must come from measured encoder counts (GP2–GP5), STOP must always work, and a human pilot on RC (>1500 µs mode pulse) must always be able to seize control.

**WEEK 3 — 7–13 Sep: One nervous system for the whole boat.** This week, we chose how all the chips inside the hull would talk to each other, because Week 2’s actuator requirements could not
be met by the old one-USB-cable-per-chip design. We compared USB-CDC, RS-485 with a bus master granting turns, and a shared I2C bus, and we studied MAVLink 2 — its binary framing, CRC checks, and code
generation from a dialect file — together with the RYLR998 LoRA modem’s text `AT+SEND` limit of 240 characters. We drafted the first `arsem.xml` messages (200000–200007), proved a 26-byte setpoint fits a single modem packet as
36 Base64 characters, fixed the Pi Zero as the sole I2C controller, and mapped where each board would physically sit in the hull. The decision was I2C inside the hull, MAVLink 2 on every link,
and Base64 only where the modem forces it — but before rewriting any comms, we needed to make sure the power feeding all those new boards could be seen and trusted.

**WEEK 4 — 14–20 Sep: Before more brains, power had to confess.** This week, we worked on a watchdog system for the boat’s power board, because a smarter communication bus is useless if a power rail can disappear
without anyone noticing. We programmed an ATtiny13A microcontroller (PlatformIO, 1.2 MHz internal oscillator, flashed over ISP) and connected its inputs PB3 and PB4 to the 3.3 V and 5 V rails, with PB2 and PB1 driving LEDs that
mirror each rail, and PB0 as a fault LED that lights only when both rails are down. On the bench we proved every state with a variable bench supply — each rail up, each rail down, and the
both-rails-dead fault — then mounted the board at the power entry so sense lines stay away from noisy motor feeds and a failure is visible before anyone opens the hull. In the same week we cleaned up the
Servo-Chip pin map (RC inputs to GP18/GP19, RC mode to GP21, freeing GP10–GP15 for the motor driver), because the later motor node would need those pins; with power visible and pins sane, we could finally replace JSON safely.

**WEEK 5 — 21–27 Sep: Teaching every board one trustworthy language.** This week, we replaced JSON with MAVLink 2 on every link, because the old text commands had no checksum, no shared typing, and
two incompatible dialects. We created the `arsem.xml` dialect plus a Python codec and a small auditable C parser, then rewrote Servo-Chip (USB stdio), Remote-Station-LoRA (Pico relay), Base-Station-LoRA (MicroPython gateway, modem on UART1 GP4/GP5) and
the Pi master to route binary MAVLink frames, deleting both vendored cJSON copies (~6,600 lines) in the process. On the bench we looped the full chain — laptop to RYLR998 radio to Pi to
motor Pico — with short labelled serial/USB leads, and on the host we proved 100 frames chopped into 3-byte pieces reassembled in order while 100 deliberately corrupted frames were all rejected by CRC. That
success came with an obvious next question: MAVLink over USB works, but which physical wiring should carry it inside the hull — the RS-485 idea from Week 3, or I2C?

**WEEK 6 — 28 Sep–4 Oct: Putting the language onto copper.** This week, we answered that question with real hardware, because a protocol that only works over a USB cable has not yet survived contact with a boat. We first built the RS-485
alternative properly — the Pi sending 30 ms `BUS_GRANT` turns at 115200 baud while the Pico switched its driver-enable pin — and found it worked but needed transceivers, direction pins and turn scheduling that short in-hull wires simply do not need, so we
preserved it in `git stash@{0}` and chose I2C. We then proved I2C in stages: a Pi-to-Pico LED “hello bus” test, followed by a sail-motor bench where the Pi wrote one MAVLink frame to address `0x08`, the Pico checked CRC/target/ranges, drove the motor for
the requested time, then set PWM to zero and pulled standby low, protected by a 1 s hardware watchdog and a 10 kΩ pull-down on STBY so a resetting Pico could never twitch the driver. Physically the motor sat clamped with the rudder
held LOW, I2C on GP0/GP1 over a short twisted SDA/SCL/GND loom, and motor power fused and instantly isolable; I2C won on evidence, but its open-loop timed moves were only a bench proof — they were not yet safe enough to scale.

**WEEK 7 — 5–11 Oct: From bench messages to a safety contract.** This week, we turned those bench messages into a production protocol, because Week 6’s timed moves would be dangerous on a real sail: a
reconnect must never replay a move, and a STEP must never be applied twice. We raised `arsem.xml` to schema 1.1.0 with `ACTUATOR_REQUEST` (ABSOLUTE/STEP/STOP plus timeout and rate limit), `NODE_HEALTH`, and `REQUEST_RESULT`, generated the C and Python
bindings with `mavgen`, pinned every CRC_EXTRA in a contract test (e.g. PING = 237), and built the shared 807-line `BoatClient` library that the GUI, CLI and tests all use. We also froze the 64-byte I2C mailbox
(motor `0x08`, comms `0x09`, 100 kHz — sized from the RP2040’s 16-byte FIFO) and the node identities, taping the address plan to the rig so the physical wiring and the software could never drift apart. Those
request/session/boot correlation IDs meant every future movement would carry proof of who sent it and whether it already ran — the safety foundation that Week 9’s full integration would be built directly upon.

**WEEK 8 — 12–18 Oct: Trust the contract, trace every wire.** This week, we made the physical boat honest enough to deserve Week 7’s contract, starting with the two loose ends Week 2 had flagged: conflicting GP9/GP21 standby-vs-RC-mode pins
and the unknown encoder counts. With power off, we continuity-traced the real board pin by pin, measured actual RC pulses at the receiver (800–2200 µs bounds, 25 µs deadband, >1500 µs takeover), and wrote the branch review and hardware
checklist so no pin would ever again be trusted from memory. We then prepared the sensor expansion properly: studying the LSM9DS1 datasheet (addresses `0x6B`/`0x1E`, WHO_AM_I identity, burst reads, mg/mrad·s⁻¹/mG scaling) and reviewing its board schematic, where we caught real
faults — 470 kΩ pull-ups far too weak for I2C, an LED with no series resistor, and unshown IMU strap pins. Physically we corrected the pull-ups to sensible bus values for a short 3.3 V loom with common ground,
checked the LED current limiting, cut and labelled the I2C wiring to length, and froze the five safety rules — no replay, uncertain writes become UNKNOWN, never apply twice, bad CRC never energises a motor, RC denies MAVLink.

**WEEK 9 — 19–25 Oct: Assembling the organism.** This week, we built the full integrated system, because by now every prerequisite existed: a proven bus (Week 6), a safety contract (Week 7), traced wiring and a rescued sensor board (Week 8), and visible power (Week 4). On the Pi
Zero we built the sole-controller boat brain — a validating router with STOP-priority queues and boot tracking, an on-demand LSM9DS1 IMU broker, and a separate radio TX thread so modem waits never block the bus — while the motor Pico got a non-blocking adapter with interrupt-captured encoders, local deadlines
and RC takeover, the radios got one shared 539-line RYLR998 driver, and the laptop got the NiceGUI/CLI ground station (`BoatClient`, system 255), with comms/sensor Picos as mailbox nodes and the GPS PA1616D streaming NMEA on the bench. Physically, we dressed the near-final loom — Pi on standoffs, motor Pico
beside its PWM/direction/standby driver, short twisted SDA/SCL runs, common-ground star, antennas clear of motor leads, every connector heat-shrunk, labelled and strain-relieved, watchdog at the power entry — and integrated strictly one node at a time (ping, health, mailbox, encoder, RC) with motor power isolated until each board answered. For
the first time the whole chain worked as one machine — ground station → LoRa → Pi UART1 → I2C → sail, rudder and sensors — but “alive” is not the same as “trustworthy,” and integration immediately exposed timing races that only careful hardening could close.

**WEEK 10 — 26 Oct–1 Nov: Proving it deserved to leave the bench.** This week, we hardened and verified the integrated boat, because the races Week 9 exposed — modem ACKs racing receive callbacks, a blocking radio send stalling I2C polling, mailbox reads aborting mid-frame, stale IMU samples, and an illegal
radio parameter set (`10,7,1,12`, corrected to `9,7,1,12`) — are exactly the faults that sink real systems. We fixed each fault in its owning lane (separate TX thread and STOP-priority queue on the Pi, exact-64-byte mailbox accounting and encoder hardening on the motor Pico, gyro-ready/magnetometer fixes in the IMU driver, fresh-status gating
in `BoatClient`), then proved the result with a scenario suite that drives the real router, radio driver and compiled C firmware over fake UART/I2C — 135 Python tests, 11 scenarios with 33 checks, 5 direct-radio groups, 6 C harnesses and 15 browser-QA checks, all deterministic. Electronically and physically, we checksummed and
labelled the four UF2 firmwares (motor and relay, Pico and Pico 2), re-verified UART1/I2C wiring against the loom, photographed the dressed harness, and walked the pre-power checklist with linkage off and motor supply isolated, so nothing was ever energised by accident. That verification is the point of the whole ten weeks:
a sensor-and-actuator boat we can command from shore, override by RC, and watch over LoRa is a genuine platform for low-carbon ocean sensing and marine-robotics teaching — and its next chapter is now cleanly defined: calibrate encoder counts and travel limits, prove RC takeover and I2C under load, then water trials.
