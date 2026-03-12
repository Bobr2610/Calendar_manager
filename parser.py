import os
import requests
import hashlib

from dotenv import load_dotenv


def get_api_url(group_name):
    """Генерирует URL для API расписания МАИ на основе MD5 хэша названия группы."""
    group_hash = hashlib.md5(group_name.encode('utf-8')).hexdigest()
    return f"https://public.mai.ru/schedule/data/{group_hash}.json"


def get_schedule_from_api(group_name):
    """Получает расписание из API public.mai.ru"""
    url = get_api_url(group_name)
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    response = requests.get(url, headers=headers)
    if response.status_code == 404:
        raise ValueError(f"Расписание для группы {group_name} не найдено. Проверьте название группы.")
    response.raise_for_status()
    return response.json()


def parse_api_schedule(group_name):
    """Парсит расписание из API и возвращает в формате, совместимом с ics_export.py"""
    data = get_schedule_from_api(group_name)
    
    dates = []
    schedule = []
    
    for date_str, day_data in data.items():
        if date_str == 'group':
            continue
        
        day_name = day_data.get('day', '')
        dates.append(f"{date_str} {day_name}")
        
        day_schedule = {
            'time': [],
            'period': [],
            'type': [],
            'title': [],
            'location': [],
            'lecturer': []
        }
        
        pairs = day_data.get('pairs', {})
        
        for time_key, lessons in pairs.items():
            for lesson_name, lesson_info in lessons.items():
                time_start = lesson_info.get('time_start', '')
                time_end = lesson_info.get('time_end', '')
                
                day_schedule['time'].append(f"{time_start} – {time_end}")
                
                lesson_types = lesson_info.get('type', {})
                lesson_type = list(lesson_types.keys())[0] if lesson_types else ''
                day_schedule['type'].append(lesson_type)
                
                day_schedule['title'].append(lesson_name)
                
                rooms = lesson_info.get('room', {})
                room = list(rooms.values())[0] if rooms else ''
                day_schedule['location'].append(room)
                
                lectors = lesson_info.get('lector', {})
                lector_name = list(lectors.values())[0] if lectors else ''
                day_schedule['lecturer'].append({'name': lector_name, 'link': ''})
        
        schedule.append(day_schedule)
    
    return dates, schedule


def get_schedule(group_name):
    """Основная функция для получения расписания (использует новый API)"""
    return parse_api_schedule(group_name)


if __name__ == '__main__':
    load_dotenv()
    group = os.getenv('GROUP')
    if not group:
        print("Error: GROUP is not set in .env. Copy .env.example to .env and configure.")
        exit(1)
    dates, schedule = get_schedule(group)
    print(f"Загружено {len(dates)} дней расписания")
    for i in range(min(3, len(dates))):
        print(f"\n{dates[i]}:")
        for j in range(len(schedule[i]['title'])):
            print(f"  {schedule[i]['time'][j]} - {schedule[i]['type'][j]} {schedule[i]['title'][j]}")
