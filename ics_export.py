# -*- coding: utf-8 -*-
"""
Экспорт расписания МАИ в формат iCalendar (.ics).
Файл можно импортировать в любой календарь: Google, Outlook, Apple и т.д.
"""
import os
import datetime
import uuid

from icalendar import Calendar, Event


def parse_time(time_str, date_str):
    """Парсит строку времени и даты в datetime объекты."""
    time_match = time_str.strip().split(' – ')
    if not time_match:
        return None, None

    time_start = time_match[0].strip()
    time_end = time_match[1].strip() if len(time_match) > 1 else time_start

    day, month = map(int, date_str.split()[0].split('.')[:2])
    year = int(date_str.split()[0].split('.')[2]) if len(date_str.split()[0].split('.')) > 2 else datetime.datetime.now().year

    start_dt = datetime.datetime(
        year, month, day,
        int(time_start.split(':')[0]),
        int(time_start.split(':')[1])
    )
    end_dt = datetime.datetime(
        year, month, day,
        int(time_end.split(':')[0]),
        int(time_end.split(':')[1])
    )

    return start_dt, end_dt


OUTPUT_DIR = 'output'


def _monday_of_week(dt):
    """Понедельник текущей недели (weekday: 0=Пн, 6=Вс)."""
    return dt - datetime.timedelta(days=dt.weekday())


def _abbreviate_name(full_name):
    """Иванов Иван Иванович -> Иванов И.И. (избегаем переноса в .ics)."""
    parts = full_name.strip().split()
    if len(parts) < 2:
        return full_name
    if '.' in full_name: 
        return full_name
    initials = '.'.join(p[0].upper() for p in parts[1:]) + '.'
    return f"{parts[0]} {initials}"


def _parse_skip_days(skip_days_str):
    """Парсит SKIP_DAYS из env: 'Ср,Вс' -> {'Ср', 'Вс'}."""
    if not skip_days_str or not skip_days_str.strip():
        return set()
    return {d.strip() for d in skip_days_str.split(',') if d.strip()}


def export_schedule_to_ics(group_name, weeks_ahead=4, skip_days=None):
    """
    Парсит расписание группы и сохраняет в .ics файл.
    Файл: output/schedule_<group>_<weeks>weeks.ics

    Args:
        group_name: Название группы (например, М4О-311Б-16)
        weeks_ahead: Сколько недель вперёд включать
        skip_days: Множество дней для пропуска (Пн, Вт, Ср, Чт, Пт, Сб, Вс)

    Returns:
        Путь к созданному файлу
    """
    skip_days = skip_days or set()
    import parser
    dates, schedule = parser.get_schedule(group_name)

    cal = Calendar()
    cal.add('prodid', '-//MAI Schedule//Calendar Manager//RU')
    cal.add('version', '2.0')
    cal.add('X-WR-CALNAME', f'Расписание {group_name}')

    today = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_date = _monday_of_week(today)
    end_date = start_date + datetime.timedelta(weeks=weeks_ahead) - datetime.timedelta(days=1)

    events_count = 0

    for day_idx, day_schedule in enumerate(schedule):
        if day_idx >= len(dates):
            continue

        date_str = dates[day_idx]
        date_parts = date_str.split()[0].split('.')
        day = int(date_parts[0])
        month = int(date_parts[1])
        year = int(date_parts[2]) if len(date_parts) > 2 else datetime.datetime.now().year
        lesson_date = datetime.datetime(year, month, day)

        if lesson_date < start_date:
            continue
        if lesson_date > end_date:
            continue

        day_name = date_str.split()[1] if len(date_str.split()) > 1 else ''
        if day_name in skip_days:
            continue

        for lesson_idx in range(len(day_schedule['title'])):
            start_dt, end_dt = parse_time(
                day_schedule['time'][lesson_idx],
                date_str
            )

            if not start_dt or not end_dt:
                continue

            lecturer = day_schedule['lecturer'][lesson_idx]
            lecturer_name = lecturer['name'] if isinstance(lecturer, dict) else str(lecturer)
            if lecturer_name == 'None':
                lecturer_name = ''
            else:
                lecturer_name = _abbreviate_name(lecturer_name)

            event = Event()
            event.add('uid', f'{uuid.uuid4()}@mai-schedule')
            event.add('summary', day_schedule['title'][lesson_idx])
            event.add('dtstart', start_dt)
            event.add('dtend', end_dt)
            event.add('location', day_schedule['location'][lesson_idx])
            lesson_type = day_schedule['type'][lesson_idx]
            desc = f"{lesson_type}. {lecturer_name}" if lecturer_name else lesson_type
            event.add('description', desc)

            cal.add_component(event)
            events_count += 1

    safe_group = group_name.replace('/', '-').replace('\\', '-')
    date_range = f"{start_date.day:02d}-{start_date.month:02d}_{end_date.day:02d}-{end_date.month:02d}"
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_file = os.path.join(OUTPUT_DIR, f'schedule_{safe_group}_{date_range}.ics')

    with open(output_file, 'wb') as f:
        f.write(cal.to_ical())

    return output_file, events_count


if __name__ == '__main__':
    from dotenv import load_dotenv

    load_dotenv()

    group = os.getenv('GROUP')
    weeks_ahead = int(os.getenv('WEEKS_AHEAD', '4'))
    skip_days = _parse_skip_days(os.getenv('SKIP_DAYS', ''))
    if not group:
        print("Error: GROUP is not set in .env. Copy .env.example to .env and configure.")
        exit(1)

    print(f"Exporting schedule for group: {group} ({weeks_ahead} weeks ahead)")
    if skip_days:
        print(f"Skipping days: {', '.join(sorted(skip_days))}")
    path, count = export_schedule_to_ics(group, weeks_ahead, skip_days=skip_days)
    print(f"Done! Created {path} with {count} events.")
    print("Import this file into any calendar (Google, Outlook, Apple, etc.)")
