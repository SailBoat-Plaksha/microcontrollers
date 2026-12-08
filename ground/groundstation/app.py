"""NiceGUI ground station. Run with ``python -m groundstation.app``."""
from __future__ import annotations

import concurrent.futures
import json
import queue
import time

from boat.client import BoatClient, ImuReading
from boat.radio import LoRaModemTransport
from .gps_dashboard import build_gps_panel
from .state import STATE, TransportLog
from .transports import SerialTransport, SimulationTransport, SSHTransport

_WORKERS = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="boat-io")
_ACTION_LOCK = __import__("threading").Lock()
DEFAULT_RADIO_PARAMETER = "9,7,1,12"


def _make_pico_at_transport(port, baud, **settings):
    transport = LoRaModemTransport(port, int(baud), **settings)
    transport.name = "LoRa · Pico USB UART0 (AT bridge)"
    return transport


TRANSPORT_FACTORIES = {
    "serial": lambda port, baud: SerialTransport(port, int(baud)),
    "direct_radio": lambda port, baud, **settings: LoRaModemTransport(
        port, int(baud), **settings),
    "pico_at": lambda port, baud, **settings: _make_pico_at_transport(
        port, int(baud), **settings),
    "ssh": lambda alias, _baud: SSHTransport(alias),
    "simulation": lambda _port, _baud: SimulationTransport(),
}


def set_transport_factory(kind, factory):
    """Replace a transport constructor with any BoatClient-compatible Transport.

    The simulation constructor is the integration seam for an onboard-router
    simulator; replacement objects still carry raw frames through BoatClient.
    """
    if kind not in TRANSPORT_FACTORIES:
        raise ValueError("transport kind must be serial, direct_radio, pico_at, ssh, or simulation")
    if not callable(factory):
        raise TypeError("factory must be callable")
    TRANSPORT_FACTORIES[kind] = factory


def _call_background(fn, *args):
    def run():
        try:
            fn(*args)
        except Exception as exc:
            STATE.enqueue(exc)
            with STATE.lock:
                STATE.detail = str(exc) if isinstance(exc, ValueError) else f"{type(exc).__name__}: {exc}"
                if isinstance(exc, ValueError):
                    STATE.busy = False
                    STATE.uncertain = False
                if STATE.connected:
                    if not isinstance(exc, ValueError):
                        STATE.uncertain = True
    return _WORKERS.submit(run)


def _connect(mode, port, baud, ssh_host, radio_settings=None):
    with _ACTION_LOCK:
        with STATE.lock:
            old_client = STATE.client
            active = STATE.connected and old_client is not None and bool(
                getattr(old_client.transport, "is_connected", True))
        if active:
            raise RuntimeError("Disconnect the active transport before choosing another.")
        if old_client is not None:
            with STATE.lock:
                old_unsubscribe = STATE.unsubscribe
                STATE.unsubscribe = None
            if old_unsubscribe is not None:
                old_unsubscribe()
            STATE.drain()
            try:
                old_client.disconnect()
            except Exception:
                try:
                    old_client.transport.close()
                except Exception:
                    pass
            with STATE.lock:
                STATE.connected = False
                STATE.client = None
        key, first = (("pico_at", port) if mode.startswith("LoRa · Pico USB UART0") else
                      ("direct_radio", port) if mode.startswith("LoRa · direct USB UART") else
                      ("serial", port) if mode.startswith("LoRa") else
                      ("ssh", ssh_host) if mode.startswith("SSH") else
                      ("simulation", port))
        if key in ("direct_radio", "pico_at"):
            transport = TRANSPORT_FACTORIES[key](first, baud, **(radio_settings or {}))
        else:
            transport = TRANSPORT_FACTORIES[key](first, baud)
        client = BoatClient(transport)
        unsubscribe = client.subscribe(lambda event, owner=client: STATE.enqueue(event, owner))
        with STATE.lock:
            STATE.transport, STATE.client, STATE.unsubscribe = transport, client, unsubscribe
            STATE.mode, STATE.detail = transport.name, "Opening transport…"
            STATE.uncertain, STATE.busy, STATE.feedback_valid = True, False, False
            STATE.motor_report = STATE.motor_health = None
            STATE.gps = None
            STATE.gps_history.clear()
            STATE.imu_reading = None
            STATE.imu.clear()
            STATE.nodes.clear()
            STATE.pings.clear()
        client.connect()
        # Initial poll is read-only. It never replays a movement request.
        client.ping_all()


def _disconnect():
    with _ACTION_LOCK:
        with STATE.lock:
            client, unsubscribe = STATE.client, STATE.unsubscribe
        if client is not None:
            try:
                client.disconnect()
                if unsubscribe is not None:
                    unsubscribe()
                STATE.drain()
            except Exception as exc:
                if unsubscribe is not None:
                    unsubscribe()
                try:
                    client.transport.close()
                finally:
                    with STATE.lock:
                        STATE.client = None
                        STATE.connected = False
                        STATE.uncertain = True
                        STATE.detail = f"Disconnect reported {type(exc).__name__}: {exc}"
                    STATE.enqueue(exc)


def _check_modem_health(port=None, baud=115200, radio_settings=None):
    with STATE.lock:
        transport = STATE.transport
        connected = STATE.connected
    if connected and transport is not None and callable(getattr(transport, "check_health", None)):
        try:
            report = transport.check_health()
        except Exception as exc:
            with STATE.lock:
                STATE.detail = f"LoRa modem health check failed: {type(exc).__name__}: {exc}"
                if not getattr(transport, "is_connected", True):
                    STATE.uncertain = True
            return {"healthy": False, "error": f"{type(exc).__name__}: {exc}"}
        transport_name = transport.name
    elif port:
        from .modem_check import verify_modem
        settings = dict(radio_settings or {})
        try:
            report = verify_modem(
                port=port,
                baudrate=int(baud),
                command_timeout_s=1.0,
                local_address=settings.get("local_address", 2),
                peer_address=settings.get("peer_address", 1),
                network_id=settings.get("network_id", 18),
                band_hz=settings.get("band_hz"),
                parameter=settings.get("parameter", DEFAULT_RADIO_PARAMETER),
            )
        except Exception as exc:
            with STATE.lock:
                STATE.detail = f"LoRa modem standalone check failed: {type(exc).__name__}: {exc}"
            return {"healthy": False, "error": f"{type(exc).__name__}: {exc}"}
        transport_name = "LoRa modem (standalone probe)"
    else:
        raise RuntimeError("Connect the direct USB-UART LoRa modem before checking modem health.")

    responses = report["responses"]
    summary = (f"LoRa modem health {'OK' if report['healthy'] else 'CHECK FAILED'} · "
               f"address {responses.get('address', '?')} · "
               f"network {responses.get('network_id', '?')} · "
               f"band {responses.get('band_hz', '?')} Hz · "
               f"parameters {responses.get('parameter', '?')} · "
               f"{responses.get('version', '?')} · UID {responses.get('uid', '?')}")
    with STATE.lock:
        STATE.detail = summary
    STATE.enqueue(TransportLog(transport_name, summary))
    return report


def _send_at_command_action(command_str, port=None, baud=115200):
    with STATE.lock:
        transport = STATE.transport
        connected = STATE.connected
    clean = (command_str or "").strip()
    if not clean:
        raise ValueError("AT command cannot be empty.")
    if not clean.upper().startswith("AT"):
        raise ValueError("AT command must start with 'AT'.")

    if connected and transport is not None and callable(getattr(transport, "send_at_command", None)):
        try:
            resp = transport.send_at_command(clean)
        except Exception as exc:
            msg = f"{clean} -> error: {type(exc).__name__}: {exc}"
            with STATE.lock:
                STATE.detail = msg
            STATE.enqueue(TransportLog(transport.name, msg))
            return msg
        transport_name = transport.name
    elif port:
        from .modem_check import send_raw_at_command
        try:
            resp = send_raw_at_command(clean, port=port, baudrate=int(baud), timeout=1.5)
        except Exception as exc:
            msg = f"{clean} -> error: {type(exc).__name__}: {exc}"
            with STATE.lock:
                STATE.detail = msg
            STATE.enqueue(TransportLog("LoRa modem", msg))
            return msg
        transport_name = "LoRa modem (direct AT)"
    else:
        raise RuntimeError("No serial port specified and transport is not connected.")

    msg = f"{clean} -> {resp}"
    with STATE.lock:
        STATE.detail = msg
    STATE.enqueue(TransportLog(transport_name, msg))
    return resp


def _client_action(method, *args, **kwargs):
    with _ACTION_LOCK:
        with STATE.lock:
            client = STATE.client
            connected = STATE.connected
        if not connected or client is None:
            raise RuntimeError("Connect a transport first.")
        if not getattr(client.transport, "is_connected", True):
            raise ConnectionError("Transport reader is closed; reconnect and inspect fresh status.")
        if method in {"set_absolute_angle", "step"} and not STATE.can_move_actuator(args[0]):
            raise RuntimeError("movement disabled until fresh, valid motor feedback is available and the motor is idle")
        if method in {"set_absolute_angle", "step", "stop"}:
            with STATE.lock:
                STATE.busy = True
                STATE.uncertain = True
        try:
            result = getattr(client, method)(*args, **kwargs)
        except ValueError:
            with STATE.lock:
                STATE.busy = False
                STATE.uncertain = False
            raise
        return result


def build_ui(ui):
    ui.page_title("Boat ground station")
    ui.colors(primary="#245b66", secondary="#53616a", accent="#9a5b22",
              positive="#376a4b", negative="#9a3d35", warning="#9a5b22")
    with ui.column().classes("w-full min-w-0 max-w-6xl mx-auto p-4 gap-3").style("overflow-wrap: anywhere"):
        ui.label("Boat ground station").classes("text-2xl font-semibold")
        mode_badge = ui.label("DISCONNECTED · choose a transport").classes(
            "rounded px-3 py-2 bg-amber-100 text-amber-950 font-semibold")
        detail_label = ui.label("No movement is sent on connect. Reconnect requires fresh status.").classes("text-sm")

        with ui.card().classes("w-full"):
            ui.label("Connection").classes("text-lg font-medium")
            with ui.row().classes("w-full flex-wrap items-end gap-3"):
                mode = ui.select(["LoRa · Pico USB UART0 (AT bridge)",
                                  "LoRa · direct USB UART",
                                  "LoRa · ground Pico USB (raw MAVLink)",
                                  "SSH · Pi bridge",
                                  "SIMULATION · generated values"],
                                 value="LoRa · Pico USB UART0 (AT bridge)",
                                 label="Transport").classes("w-64")
                port = ui.input("USB serial port", value="/dev/ttyACM0").classes("w-56")
                baud = ui.number("Baud", value=115200, min=1200, max=3000000, precision=0).classes("w-36")
                host = ui.input("SSH config host alias", value="boat-pi").classes("w-56")
                connect_btn = ui.button("Connect", color="primary")
                disconnect_btn = ui.button("Disconnect", color="secondary")
                ping_btn = ui.button("Ping all nodes")
                modem_health_btn = ui.button("Check LoRa modem AT health")
                disconnect_btn.disable()
                ping_btn.disable()
                modem_health_btn.disable()
            ui.label("SSH uses ~/.ssh/config, strict host key checking, and python3 -m onboard bridge --config /etc/arsem/onboard.toml.").classes("text-xs text-slate-600")
            with ui.expansion("Direct radio settings", icon="settings"):
                ui.label("Configure both modems to the same network, frequency, and parameters. Blank frequency leaves the modem's current band unchanged.").classes("text-xs text-slate-600")
                with ui.row().classes("w-full flex-wrap items-end gap-3"):
                    local_address = ui.number("Local modem address", value=2, min=0, max=65535, precision=0).classes("w-44")
                    peer_address = ui.number("Expected boat modem peer", value=1, min=0, max=65535, precision=0).classes("w-48")
                    network_id = ui.number("Network ID", value=18, min=3, max=18, precision=0).classes("w-36")
                    band_hz = ui.input("Band frequency Hz (optional)", value="").classes("w-56")
                    parameter = ui.input("RF parameters (SF,BW,CR,preamble)", value=DEFAULT_RADIO_PARAMETER).classes("w-64")

            def on_mode_change(e):
                val = e.value
                if val.startswith("LoRa · Pico USB UART0") or val.startswith("LoRa · ground Pico"):
                    if port.value in ("/dev/ttyUSB0", ""):
                        port.set_value("/dev/ttyACM0")
                elif val.startswith("LoRa · direct USB UART"):
                    if port.value in ("/dev/ttyACM0", ""):
                        port.set_value("/dev/ttyUSB0")
            mode.on_value_change(on_mode_change)
            with ui.row().classes("w-full flex-wrap items-end gap-3 mt-2"):
                at_input = ui.input("Arbitrary AT command", value="AT+VER?").classes("w-72")
                send_at_btn = ui.button("Send AT")
                at_response = ui.label("").classes("text-sm font-mono text-slate-700 self-center")

        refresh_gps = build_gps_panel(ui)

        with ui.row().classes("w-full flex-wrap items-stretch"):
            with ui.card().classes("grow basis-80 min-w-0"):
                ui.label("Actuator control").classes("text-lg font-medium")
                ui.label("Movement uses fresh measured feedback. The displayed angle is measured feedback when the peer reports it; simulation is always labeled.").classes("text-sm")
                with ui.row().classes("w-full flex-wrap items-end gap-3"):
                    actuator = ui.select({1: "Sail", 2: "Rudder"}, value=1, label="Actuator").classes("w-40")
                    absolute = ui.number("Absolute angle (degrees)", value=0, min=-327.67,
                                         max=327.67, step=0.01, precision=2).classes("w-56")
                    absolute_btn = ui.button("Go to absolute", color="primary")
                with ui.row().classes("w-full flex-wrap items-end gap-3"):
                    step_size = ui.number("Degrees", value=15, min=0.01,
                                          max=180, step=0.5, precision=2).classes("w-48")
                    left_btn = ui.button("Backward 15°")
                    right_btn = ui.button("Forward 15°")
                    stop_btn = ui.button("STOP", color="negative")
                    for button in (absolute_btn, left_btn, right_btn, stop_btn):
                        button.disable()
                motor_text = ui.label("Motor: no status").classes("whitespace-pre-wrap text-sm")
                disabled_text = ui.label("").classes("text-sm text-amber-800")
                ui.label("Command history").classes("font-medium")
                history_text = ui.label("No commands sent.").classes("whitespace-pre-wrap text-sm")
                notified = set()
            with ui.card().classes("grow basis-80 min-w-0"):
                ui.label("Nodes").classes("text-lg font-medium")
                node_labels = {}
                with ui.row().classes("w-full flex-wrap items-stretch"):
                    for key, title in (((1, 1), "Pi · router / IMU"),
                                       ((1, 154), "Motor Pico"),
                                       ((1, 159), "Sensor Pico"),
                                       ((1, 158), "Comms Pico (optional)")):
                        with ui.card().classes("grow basis-52 min-w-0"):
                            ui.label(title).classes("font-medium")
                            node_labels[key] = ui.label("No heartbeat/status").classes("whitespace-pre-wrap text-sm")

        with ui.card().classes("w-full"):
            ui.label("Board LEDs").classes("text-lg font-medium")
            ui.label("LED_REQUEST over LoRa → Pi → I²C to the selected Pico's status LED (GP25). The Pico answers LED_STATUS.").classes("text-sm")
            with ui.row().classes("w-full flex-wrap items-end gap-3"):
                led_node = ui.select({"motor": "Motor Pico", "sensor": "Sensor Pico"}, value="motor",
                                     label="Board").classes("w-40")
                led_on_btn = ui.button("LED on", color="primary")
                led_off_btn = ui.button("LED off")
            with ui.row().classes("w-full flex-wrap items-end gap-3"):
                led_on_ms = ui.number("On (ms)", value=200, min=1, max=10000, precision=0).classes("w-28")
                led_off_ms = ui.number("Off (ms)", value=200, min=1, max=10000, precision=0).classes("w-28")
                led_count = ui.number("Blinks (0 = forever)", value=5, min=0, max=65535, precision=0).classes("w-44")
                led_blink_btn = ui.button("Blink", color="primary")
            for button in (led_on_btn, led_off_btn, led_blink_btn):
                button.disable()
            ui.label("LED history").classes("font-medium")
            led_history_text = ui.label("No LED commands sent.").classes("whitespace-pre-wrap text-sm")
            led_notified = set()

        with ui.card().classes("w-full"):
            ui.label("On-demand IMU · Pi acquisition owner").classes("text-lg font-medium")
            with ui.row().classes("w-full flex-wrap items-center gap-2"):
                read_imu_btn = ui.button("Read IMU", color="primary")
                read_board_imu_btn = ui.button("Read via Sensor Pico")
                read_imu_btn.disable()
                read_board_imu_btn.disable()
            imu_text = ui.label("No IMU sample received.").classes("text-sm")
            axis_names = ("accel x", "accel y", "accel z", "gyro x", "gyro y", "gyro z",
                          "mag x", "mag y", "mag z")
            chart = ui.echart({"animation": False, "tooltip": {"trigger": "axis"},
                "legend": {"data": list(axis_names), "type": "scroll", "top": 0},
                "grid": {"left": 55, "right": 115, "top": 50, "bottom": 50},
                "xAxis": {"type": "category", "name": "Elapsed (s)", "nameLocation": "middle",
                          "nameGap": 28, "data": []},
                "yAxis": [{"type": "value", "name": "mg", "position": "left"},
                          {"type": "value", "name": "mrad/s", "position": "right"},
                          {"type": "value", "name": "mgauss", "position": "right", "offset": 60}],
                "series": [{"name": name, "type": "line", "showSymbol": True,
                            "symbolSize": 5, "connectNulls": False, "data": [], "yAxisIndex": index // 3}
                           for index, name in enumerate(axis_names)]}).classes("w-full").style("height: 320px")
            ui.label("Each Read IMU reply adds a point. Invalid groups and failed requests appear as gaps.").classes("text-xs text-slate-600")

        with ui.card().classes("w-full"):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Packet and event log").classes("text-lg font-medium")
                export_btn = ui.button("Export JSONL")
            trace_text = ui.label("Waiting for events.").classes("w-full min-w-0 max-w-full font-mono text-xs whitespace-pre-wrap max-h-64 overflow-auto").style("overflow-wrap: anywhere")

        def refresh():
            with STATE.lock:
                active_transport = STATE.transport
            log_queue = getattr(active_transport, "stderr_lines", None)
            if log_queue is not None:
                while True:
                    try:
                        STATE.enqueue(TransportLog(active_transport.name, log_queue.get_nowait()))
                    except queue.Empty:
                        break
            STATE.drain()
            now = time.monotonic()
            with STATE.lock:
                active_client = STATE.client
            if active_client is not None:
                try:
                    active_client.poll_imu_requests()
                except RuntimeError:
                    pass
            with STATE.lock:
                connected = STATE.connected and bool(getattr(STATE.transport, "is_connected", True))
                if STATE.connected and not connected:
                    STATE.connected = False
                    STATE.uncertain = True
                    STATE.feedback_valid = False
                    STATE.detail = "Transport closed; reconnect and inspect status. No movement was resent."
                simulation = STATE.transport is not None and STATE.transport.name.startswith("SIMULATION")
                mode_badge.set_text(("CONNECTED · " if connected else "DISCONNECTED · ") + STATE.mode)
                mode_badge.classes(replace="rounded px-3 py-2 font-semibold " +
                    ("bg-emerald-100 text-emerald-950" if connected else "bg-amber-100 text-amber-950"))
                detail_label.set_text(STATE.detail + (" · SIMULATED VALUES" if simulation else ""))
                refresh_gps(connected, STATE.gps, STATE.gps_history, now)
                can_move = STATE.can_move()
                absolute_btn.set_enabled(can_move)
                left_btn.set_enabled(can_move)
                right_btn.set_enabled(can_move)
                connect_btn.set_enabled(not connected)
                disconnect_btn.set_enabled(connected)
                ping_btn.set_enabled(connected)
                is_lora = mode.value.startswith("LoRa · Pico USB UART0") or mode.value.startswith("LoRa · direct USB UART")
                modem_health_btn.set_enabled(
                    (connected and callable(getattr(STATE.transport, "check_health", None)))
                    or (not connected and is_lora)
                )
                send_at_btn.set_enabled(
                    (connected and callable(getattr(STATE.transport, "send_at_command", None)))
                    or (not connected and is_lora)
                )
                read_imu_btn.set_enabled(connected)
                read_board_imu_btn.set_enabled(connected)
                stop_btn.set_enabled(connected)
                for field in (mode, port, baud, host, local_address, peer_address,
                              network_id, band_hz, parameter):
                    field.set_enabled(not connected)
                selected_actuator = int(actuator.value)
                selected_report = STATE.motor_reports.get(selected_actuator)
                selected_move = STATE.can_move_actuator(selected_actuator)
                absolute_btn.set_enabled(selected_move)
                left_btn.set_enabled(selected_move)
                right_btn.set_enabled(selected_move)
                disabled_text.set_text("" if selected_move else ("Connect a transport first" if not connected else "Actuator busy" if STATE.busy else "Waiting for fresh motor status"))
                lines = []
                for aid, name in ((1, "Sail"), (2, "Rudder")):
                    m = STATE.motor_reports.get(aid)
                    if m:
                        age = max(0.0, now - STATE.motor_report_at.get(aid, now))
                        lines.append(f"{name} · measured {m.measured_position_cdeg / 100:.2f}° · target {m.requested_position_cdeg / 100:.2f}° · driving {'yes' if m.enabled else 'no'} · faults 0x{m.fault_flags:04x} · age {age:.1f}s")
                    else:
                        lines.append(f"{name} · no measured status")
                motor_text.set_text("\n".join(lines) + ("\nSIMULATED MEASUREMENTS" if simulation else ""))
                records = STATE.command_history(20)
                history_text.set_text("\n".join(f"{'✓' if r.success is True else '✗' if r.success is False else '◌'} {max(0, now-r.sent_at):.1f}s · {'Sail' if r.actuator == 1 else 'Rudder'} · {r.kind} {r.degrees:g}° · {r.state} · {r.result} · {r.reason}" for r in records) or "No commands sent.")
                for r in records:
                    key = (r.request_id, r.sent_at)
                    if r.done and key not in notified:
                        notified.add(key)
                        ui.notify(f"{r.kind}: {r.state} {r.reason}", type="positive" if r.success else "negative")
                for button in (led_on_btn, led_off_btn, led_blink_btn):
                    button.set_enabled(connected)
                led_records = STATE.led_history(10)
                led_history_text.set_text("\n".join(
                    f"{'✓' if r.success is True else '✗' if r.success is False else '◌'} {max(0, now - r.sent_at):.1f}s · "
                    f"{'Motor' if r.node == 'motor' else 'Sensor'} Pico · {r.action}{(' ' + r.detail) if r.detail else ''} · {r.state}"
                    + (f" · {r.reason}" if r.reason else "") for r in led_records) or "No LED commands sent.")
                for r in led_records:
                    key = (r.request_id, r.sent_at)
                    if r.done and key not in led_notified:
                        led_notified.add(key)
                        ui.notify(f"{'Motor' if r.node == 'motor' else 'Sensor'} LED {r.action}: {r.state} {r.reason}",
                                  type="positive" if r.success else "negative")
                for source, label in node_labels.items():
                    if source == (1, 158) and (STATE.mode.startswith("LoRa · direct USB UART") or
                                               STATE.mode.startswith("LoRa · Pico USB UART0")):
                        label.set_text("Not used in direct host AT mode")
                        continue
                    node = STATE.nodes.get(source, {})
                    age = max(0.0, now - node.get("seen", now))
                    health = node.get("health")
                    ping = node.get("rtt")
                    h = "health unknown" if health is None else (
                        f"boot {health.boot_id} · faults 0x{health.fault_flags:04x} · "
                        f"queue drops {health.queue_drops} · feedback {health.feedback_valid}")
                    if source == (1, 159) and health:
                        h += " · SD offline" if health.fault_flags & 1 else " · SD mounted"
                        if health.fault_flags & 2:
                            h += " · log loss since boot"
                        h += " · GPS stale" if health.fault_flags & 4 else " · GPS live"
                    link = node.get("link")
                    errors = ("link errors unknown" if link is None else
                              f"link RX/TX errors {link['rx_errors']}/{link['tx_errors']}")
                    label.set_text((f"{source[0]}/{source[1]} · last seen {age:.1f}s · "
                        f"RTT {'unknown' if ping is None else f'{ping:.1f} ms'}\n{h}\n{errors}")
                        + ("\nSTALE" if age > 5.0 else "")
                        if node else "No heartbeat/status")
                if STATE.imu_reading:
                    at, sample = STATE.imu_reading
                    age = sample.sample_age_ms + max(0, int((now - at) * 1000))
                    valid = sample.valid_fields if age <= 5000 else 0
                    status = BoatClient._IMU_STATUS_NAMES.get(sample.status, "INVALID")
                    axes = (
                        "accel mg: " + (", ".join(map(str, sample.accel_mg)) if valid & 1 else "invalid, invalid, invalid"),
                        "gyro mrad/s: " + (", ".join(map(str, sample.gyro_mrad_s)) if valid & 2 else "invalid, invalid, invalid"),
                        "mag mgauss: " + (", ".join(map(str, sample.mag_mgauss)) if valid & 4 else "invalid, invalid, invalid"),
                    )
                    imu_text.set_text(
                        f"Request {sample.request_id} · status {status} ({sample.status}) · "
                        f"source {sample.source[0]}/{sample.source[1]} · "
                        f"acquisition owner Pi {1}/{sample.acquisition_component} · "
                        f"sample age {age} ms · valid mask 0x{valid:04x}\n" + "\n".join(axes)
                        + ("\nSIMULATED GENERATED READING" if simulation else "")
                        + ("\nSTALE READING" if age > 5000 else "")
                        + ("\nRequest timed out" if sample.status == 4 else ""))
                elif STATE.imu:
                    at, sample = STATE.imu[-1]
                    age = now - at
                    valid = sample.valid_fields
                    accel_ok, gyro_ok = bool(valid & 1), bool(valid & 2)
                    values = (", ".join(map(str, sample.accel_mg)) if accel_ok else "invalid",
                              ", ".join(map(str, sample.gyro_mrad_s)) if gyro_ok else "invalid")
                    imu_text.set_text(f"Source {sample.source[0]}/{sample.source[1]} (Pi) · age {age:.2f}s · "
                        f"acceleration x/y/z: {values[0]} mg · angular rate x/y/z: {values[1]} mrad/s · "
                        f"magnetometer/temperature invalid unless separately reported"
                        + (" · SIMULATED SAMPLE" if simulation else "")
                        + (" · STALE" if age > 2.0 else ""))
                else:
                    imu_text.set_text("No on-demand IMU reading. Units: accel mg, gyro mrad/s, magnetometer mgauss. Acquisition owner: Pi." +
                                      (" · SIMULATION GENERATES ALL VALUES" if simulation else ""))
                times, data = STATE.imu_plot_data()
                chart.options["xAxis"]["data"] = times
                for series, points in zip(chart.options["series"], data):
                    series["data"] = points
                chart.update()
                recent_trace = list(STATE.trace)[-30:]
                trace_text.set_text((f"TRACE EVENTS DROPPED: {STATE.trace_drops}\n" if STATE.trace_drops else "") +
                                    "\n".join(json.dumps(item, default=str, separators=(",", ":"))
                                               for item in reversed(recent_trace)) or "Waiting for events.")

        def connect_selected():
            settings = None
            if mode.value.startswith("LoRa · Pico USB UART0") or mode.value.startswith("LoRa · direct USB UART"):
                try:
                    settings = {"local_address": int(local_address.value),
                                "peer_address": int(peer_address.value),
                                "network_id": int(network_id.value),
                                "band_hz": int(band_hz.value) if str(band_hz.value).strip() else None,
                                "parameter": str(parameter.value).strip()}
                except (TypeError, ValueError):
                    ui.notify("Check modem addresses, network ID and frequency.", type="negative")
                    return
            _call_background(_connect, mode.value, port.value, baud.value, host.value, settings)
        connect_btn.on_click(connect_selected)
        disconnect_btn.on_click(lambda: _call_background(_disconnect))
        ping_btn.on_click(lambda: _call_background(_client_action, "ping_all"))
        def check_modem_health_action():
            settings = None
            if mode.value.startswith("LoRa · Pico USB UART0") or mode.value.startswith("LoRa · direct USB UART"):
                try:
                    settings = {"local_address": int(local_address.value),
                                "peer_address": int(peer_address.value),
                                "network_id": int(network_id.value),
                                "band_hz": int(band_hz.value) if str(band_hz.value).strip() else None,
                                "parameter": str(parameter.value).strip()}
                except (TypeError, ValueError):
                    pass
            _call_background(_check_modem_health, port.value, baud.value, settings)

        modem_health_btn.on_click(check_modem_health_action)

        def on_send_at():
            cmd = at_input.value
            def do_send():
                try:
                    resp = _send_at_command_action(cmd, port.value, baud.value)
                    at_response.set_text(f"Reply: {resp}")
                except Exception as exc:
                    at_response.set_text(f"Error: {exc}")
            _call_background(do_send)

        send_at_btn.on_click(on_send_at)
        at_input.on("keydown.enter", on_send_at)
        read_imu_btn.on_click(lambda: _call_background(_client_action, "request_imu", "direct"))
        read_board_imu_btn.on_click(lambda: _call_background(_client_action, "request_imu", "board"))
        def send_command(kind):
            aid = int(actuator.value)
            try:
                degrees = 0.0 if kind == "stop" else float(absolute.value if kind == "absolute" else step_size.value)
                if kind in ("forward", "backward") and not 0 < degrees <= 180:
                    raise ValueError("Degrees must be greater than 0 and at most 180.")
                method = {"forward": "step", "backward": "step", "absolute": "set_absolute_angle", "stop": "stop"}[kind]
                args = (aid,) if kind == "stop" else (aid, round(degrees * 100) * (-1 if kind == "backward" else 1))
                ticket = _client_action(method, *args)
                STATE.record_command(ticket, aid, kind, degrees)
            except Exception as exc:
                STATE.record_send_failure(aid, kind, locals().get("degrees", 0.0), str(exc))
                ui.notify(str(exc), type="negative")
        step_size.on_value_change(lambda e: (right_btn.set_text(f"Forward {e.value}°"), left_btn.set_text(f"Backward {e.value}°")))
        absolute_btn.on_click(lambda: send_command("absolute"))
        left_btn.on_click(lambda: send_command("backward"))
        right_btn.on_click(lambda: send_command("forward"))
        stop_btn.on_click(lambda: send_command("stop"))

        def send_led(action):
            node = led_node.value
            detail = ""
            kwargs = {}
            try:
                if action == "blink":
                    kwargs = {"on_ms": int(led_on_ms.value or 0), "off_ms": int(led_off_ms.value or 0),
                              "count": int(led_count.value or 0)}
                    detail = (f"{kwargs['count']}× " if kwargs["count"] else "forever ") + \
                             f"{kwargs['on_ms']}/{kwargs['off_ms']} ms"
                ticket = _client_action("set_led", node, action, **kwargs)
                STATE.record_led(ticket, node, action, detail)
            except Exception as exc:
                STATE.record_led_failure(node, action, detail, str(exc))
                ui.notify(str(exc), type="negative")
        led_on_btn.on_click(lambda: send_led("on"))
        led_off_btn.on_click(lambda: send_led("off"))
        led_blink_btn.on_click(lambda: send_led("blink"))
        export_btn.on_click(lambda: ui.download(STATE.jsonl().encode("utf-8"), "boat-trace.jsonl"))
        ui.timer(0.25, refresh)


def main():
    import argparse
    from nicegui import ui
    parser = argparse.ArgumentParser(description="Boat ground station web app")
    parser.add_argument("--host", default="127.0.0.1", help="bind address (default: loopback only)")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    @ui.page("/")
    def index():
        build_ui(ui)

    ui.run(host=args.host, port=args.port, title="Boat ground station", reload=False,
           show=False)


if __name__ == "__main__":
    main()
