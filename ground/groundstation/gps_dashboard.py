"""The live GPS panel for the sensor Pico's MAVLink GPS_RAW_INT reports."""
from __future__ import annotations

import os

GPS_STALE_S = 75.0
GPS_HISTORY_S = 180.0
NOT_REPORTED = '—'
FIX_LABELS = {
    0: 'Receiver unavailable', 1: 'No fix', 2: '2D fix', 3: '3D fix',
    4: 'Differential fix', 5: 'RTK float', 6: 'RTK fixed', 7: 'Static fix', 8: 'PPP fix',
}

GPS_METRICS = {
    'satellites_visible': ('Satellites', '', 1, 0, (255,)),
    'eph': ('Horizontal dilution (HDOP)', '', 100, 2, (65535,)),
    'epv': ('Vertical dilution (VDOP)', '', 100, 2, (65535,)),
    'alt': ('Elevation above sea level', 'm', 1000, 1, ()),
    'vel': ('Ground speed', 'm/s', 100, 2, (65535,)),
    'cog': ('Course over ground', '°', 100, 1, (65535,)),
    'alt_ellipsoid': ('Ellipsoid height', 'm', 1000, 1, (0,)),
    'h_acc': ('Horizontal accuracy', 'm', 1000, 2, (0,)),
    'v_acc': ('Vertical accuracy', 'm', 1000, 2, (0,)),
    'vel_acc': ('Speed accuracy', 'm/s', 1000, 2, (0,)),
    'hdg_acc': ('Heading accuracy', '°', 100000, 2, (0,)),
    'yaw': ('GPS yaw', '°', 100, 1, (0, 65535)),
}


def gps_position(fields):
    """Use coordinates only with a valid fix and in-range signed coordinates."""
    lat, lon = fields.get('lat'), fields.get('lon')
    if fields.get('fix_type') not in range(2, 9) or lat is None or lon is None:
        return None
    if not (-900_000_000 <= lat <= 900_000_000 and -1_800_000_000 <= lon <= 1_800_000_000):
        return None
    return lat / 1e7, lon / 1e7


def gps_value(fields, key):
    _, _, scale, _, missing = GPS_METRICS[key]
    raw = fields.get(key)
    if raw is None or raw in missing or (key in ('alt', 'alt_ellipsoid') and gps_position(fields) is None):
        return None
    if key == 'yaw' and raw == 36000:
        return 0.0
    return raw / scale


def format_gps_value(fields, key):
    value = gps_value(fields, key)
    if value is None:
        return NOT_REPORTED
    _, unit, _, digits, _ = GPS_METRICS[key]
    return f'{value:.{digits}f}' + (f' {unit}' if unit else '')


def build_gps_panel(ui):
    """Build the GPS panel and return its periodic refresh callback."""
    with ui.card().classes('w-full min-w-0 gap-4'):
        with ui.row().classes('w-full items-center justify-between gap-2'):
            ui.label('GPS').classes('text-xl font-semibold')
            status = ui.label('Disconnected').classes('rounded px-3 py-1 text-sm font-semibold bg-slate-100 text-slate-700')
        with ui.element('div').classes('w-full grid grid-cols-2 lg:grid-cols-4 gap-3'):
            summaries = {}
            for field, title in (('satellites_visible', 'Satellites'), ('eph', 'HDOP'),
                                 ('alt', 'Elevation (MSL)'), ('age', 'Last packet')):
                with ui.column().classes('min-w-0 gap-1 border border-slate-200 rounded-lg px-3 py-2'):
                    ui.label(title).classes('text-sm text-slate-600')
                    summaries[field] = ui.label(NOT_REPORTED).classes('text-xl font-semibold tabular-nums')

        with ui.element('div').classes('w-full grid grid-cols-1 lg:grid-cols-2 gap-4'):
            with ui.column().classes('w-full min-w-0 gap-2'):
                with ui.row().classes('w-full items-center justify-between gap-1'):
                    ui.label('Position').classes('font-semibold')
                    recenter = ui.button('Center on GPS', icon='my_location').props('flat dense')
                    recenter.disable()
                with ui.element('div').classes('relative w-full overflow-hidden rounded-lg border border-slate-200').style('height: 290px'):
                    with ui.column().classes('absolute inset-0 items-center justify-center p-4 text-center bg-slate-50') as map_empty:
                        ui.icon('location_off').classes('text-3xl text-slate-500')
                        map_message = ui.label('Connect to receive GPS packets.').classes('text-sm text-slate-700')
                    map_host = ui.element('div').classes('absolute inset-0')
            with ui.column().classes('w-full min-w-0 gap-2'):
                with ui.row().classes('w-full items-center justify-between gap-1'):
                    ui.label('Recent GPS readings').classes('font-semibold')
                    metric = ui.select({key: spec[0] for key, spec in GPS_METRICS.items()},
                                       value='satellites_visible', label='Plot metric').props('dense').classes('w-48 max-w-full')
                with ui.element('div').classes('relative w-full overflow-hidden rounded-lg border border-slate-200').style('height: 290px'):
                    chart = ui.echart({
                        'animation': False, 'color': ['#245b66'],
                        'tooltip': {'trigger': 'item'},
                        'grid': {'left': 64, 'right': 22, 'bottom': 47, 'top': 28},
                        'xAxis': {'type': 'value', 'name': 'Elapsed (s)', 'nameLocation': 'middle',
                                  'nameGap': 28, 'minInterval': 1},
                        'yAxis': {'type': 'value', 'minInterval': 1, 'name': 'Satellites'},
                        'series': [{'type': 'line', 'data': [], 'symbolSize': 7,
                                    'connectNulls': False, 'lineStyle': {'width': 2}}],
                    }).classes('absolute inset-0 w-full h-full')
                    chart_empty = ui.label('Waiting for GPS packets.').classes(
                        'absolute inset-0 flex items-center justify-center text-center p-4 text-sm text-slate-700 bg-slate-50')

        with ui.expansion('GPS telemetry details', icon='sensors').classes('w-full'):
            ui.label('— means the receiver has no usable value for that field.').classes('text-xs text-slate-600')
            details = {}
            with ui.element('div').classes('w-full grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-x-4 gap-y-3 py-3'):
                for field, title in (('lat', 'Latitude'), ('lon', 'Longitude'), ('fix_type', 'Fix type'),
                                     ('time_usec', 'GPS message timestamp'),
                                     *((key, spec[0]) for key, spec in GPS_METRICS.items())):
                    with ui.column().classes('min-w-0 gap-0 border-b border-slate-200 pb-2'):
                        ui.label(title).classes('text-sm text-slate-600')
                        details[field] = ui.label(NOT_REPORTED).classes('font-medium tabular-nums')

    active_map = None
    marker = None
    mapped_position = None
    latest_position = None
    chart_samples = ()
    latest_packet = None

    def update_chart():
        key = metric.value
        axis_label, unit, *_ = GPS_METRICS[key]
        start = chart_samples[0][0] if chart_samples else 0
        points = [[round(at - start, 1), gps_value(fields, key)] for at, fields in chart_samples]
        chart.options['series'][0].update(name=axis_label, data=points)
        chart.options['yAxis'].update(name=unit or axis_label.split(' (')[0],
                                     minInterval=1 if key == 'satellites_visible' else 0)
        chart.update()
        chart_empty.set_text(f'No {axis_label.lower()} readings reported.' if chart_samples else 'Waiting for GPS packets.')
        chart_empty.set_visibility(not any(value is not None for _, value in points))

    def center_map():
        if active_map is not None and latest_position is not None:
            active_map.set_center(latest_position)
            active_map.set_zoom(16)

    metric.on_value_change(lambda _: update_chart())
    recenter.on_click(center_map)

    def refresh(connected, packet, history, now):
        nonlocal active_map, marker, mapped_position, latest_position, chart_samples, latest_packet
        received, fields = packet if connected and packet is not None else (None, {})
        age = max(0, now - received) if received is not None else None
        pos = gps_position(fields)
        fix_label = FIX_LABELS.get(fields.get('fix_type'), 'Unknown fix type')
        if not connected:
            label, reason = 'Disconnected', 'Connect to receive GPS packets.'
        elif age is None:
            label, reason = 'Waiting for GPS', 'Waiting for the first GPS packet from the sensor Pico.'
        elif age > GPS_STALE_S:
            label, reason = 'Stale GPS', 'No recent GPS packet. The map will return with a fresh fix.'
        elif pos is None:
            label, reason = (fix_label, 'A position fix is needed to show the map.') if fields.get('fix_type', 0) < 2 else (
                'Position unavailable', 'The GPS report does not contain usable coordinates.')
        else:
            label, reason = fix_label, ''

        status.set_text(label)
        status.classes(replace='rounded px-3 py-1 text-sm font-semibold ' + (
            'bg-emerald-100 text-emerald-950' if not reason else
            'bg-amber-100 text-amber-950' if age is not None else 'bg-slate-100 text-slate-700'))
        summaries['age'].set_text(f'{age:.0f} s ago' if age is not None else NOT_REPORTED)
        if latest_packet != received:
            latest_packet = received
            for field, target in summaries.items():
                if field != 'age':
                    target.set_text(format_gps_value(fields, field))
            for field in GPS_METRICS:
                details[field].set_text(format_gps_value(fields, field))
            details['lat'].set_text(f'{pos[0]:.6f}°' if pos else NOT_REPORTED)
            details['lon'].set_text(f'{pos[1]:.6f}°' if pos else NOT_REPORTED)
            details['fix_type'].set_text(f'{fix_label} ({fields["fix_type"]})' if fields else NOT_REPORTED)
            timestamp = fields.get('time_usec')
            details['time_usec'].set_text(f'{timestamp:,} µs' if timestamp else NOT_REPORTED)

        samples = tuple((at, sample) for at, sample in history if now - at <= GPS_HISTORY_S) if connected else ()
        if samples != chart_samples:
            chart_samples = samples
            update_chart()

        map_empty.set_visibility(bool(reason))
        map_message.set_text(reason)
        recenter.set_enabled(not reason)
        latest_position = pos if not reason else None
        if latest_position is None:
            if active_map is not None:
                map_host.clear()
                active_map = marker = mapped_position = None
        elif active_map is None:
            with map_host:
                active_map = ui.leaflet(center=latest_position, zoom=16,
                                        options={'scrollWheelZoom': False}).classes('w-full h-full').props('aria-label="Live GPS position map"')
                active_map.clear_layers()
                active_map.tile_layer(
                    url_template=os.environ.get('ARSEM_GPS_TILE_URL', 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'),
                    options={'attribution': '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'},
                )
                marker = active_map.marker(latlng=latest_position, options={'alt': 'Boat GPS position'})
            mapped_position = latest_position
        elif mapped_position != latest_position:
            marker.move(*latest_position)
            mapped_position = latest_position

    return refresh
