"""Horario de la agencia por día, a partir de un texto corto en settings.DEALERSHIP_SCHEDULE.

Formato: grupos separados por ';'. Cada grupo es un día (1 = lunes ... 7 = domingo) o un rango de días,
seguido de uno o más tramos HH:MM-HH:MM. Ejemplo: '1-5 09:00-13:00 16:00-20:00; 6 09:00-13:00'.
Los días que no aparecen quedan cerrados.
"""
import re

from django.conf import settings

DAY_NAMES = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
_RANGE_RE = re.compile(r'^(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})$')


def parse_schedule(spec):
    """Devuelve 7 listas (lunes a domingo) de tramos ('HH:MM', 'HH:MM'). Ignora lo que no entiende."""
    week = [[] for _ in range(7)]
    for group in (spec or '').split(';'):
        parts = group.split()
        if len(parts) < 2:
            continue
        days, *ranges = parts
        first, _, last = days.partition('-')
        try:
            start, end = int(first), int(last or first)
        except ValueError:
            continue
        if not 1 <= start <= end <= 7:
            continue
        spans = []
        for item in ranges:
            m = _RANGE_RE.match(item)
            if not m:
                continue
            h1, m1, h2, m2 = (int(x) for x in m.groups())
            if (h1, m1) < (h2, m2) <= (24, 0) and m1 < 60 and m2 < 60:
                spans.append((f'{h1:02d}:{m1:02d}', f'{h2:02d}:{m2:02d}'))
        for day in range(start - 1, end):
            week[day] = sorted(week[day] + spans)
    return week


def _short(hhmm):
    """'09:00' -> '9', '16:30' -> '16:30'."""
    h, m = hhmm.split(':')
    return str(int(h)) if m == '00' else f'{int(h)}:{m}'


def schedule_rows(spec=None):
    """Filas para mostrar: nombre del día y horario en texto ('9 a 13 y 16 a 20' o 'Cerrado')."""
    week = parse_schedule(spec if spec is not None else getattr(settings, 'DEALERSHIP_SCHEDULE', ''))
    return [
        {
            'name': name,
            'spans': spans,
            'text': ' y '.join(f'{_short(a)} a {_short(b)}' for a, b in spans) or 'Cerrado',
        }
        for name, spans in zip(DAY_NAMES, week)
    ]


def schedule_groups(rows):
    """Junta días seguidos con el mismo horario: 'Lunes a viernes', 'Sábado', 'Domingo'.

    Cada grupo lleva el primer y el último día (0 = lunes) para marcar "hoy" en la página.
    """
    groups = []
    for index, row in enumerate(rows):
        if groups and groups[-1]['text'] == row['text'] and groups[-1]['last'] == index - 1:
            groups[-1]['last'] = index
        else:
            groups.append({'first': index, 'last': index, 'text': row['text'], 'closed': not row['spans']})
    for group in groups:
        first, last = DAY_NAMES[group['first']], DAY_NAMES[group['last']]
        if group['first'] == group['last']:
            group['label'] = first
        elif group['last'] == group['first'] + 1:
            group['label'] = f'{first} y {last.lower()}'
        else:
            group['label'] = f'{first} a {last.lower()}'
    return groups
