"""Find schedule data in MAI pages."""
import os
import requests
from urllib.parse import quote
from bs4 import BeautifulSoup
import re
from dotenv import load_dotenv

load_dotenv()
group = os.getenv('GROUP')
if not group:
    print("Error: GROUP is not set in .env. Copy .env.example to .env and configure.")
    exit(1)
base = 'https://mai.ru/education/studies/schedule'

endpoints = [
    ('index.php', {'group': group}),
    ('schedule.php', {'group': group}),
    ('data.php', {'group': group}),
    ('ajax.php', {'group': group}),
    ('get_schedule.php', {'group': group}),
]
for name, params in endpoints:
    try:
        r = requests.get(base + '/' + name, params=params, timeout=10)
        print(name, r.status_code, len(r.text), '| schedule:', 'расписание' in r.text.lower(), '| sc-container:', r.text.count('sc-container'))
    except Exception as e:
        print(name, 'Error:', e)

# Search index.php HTML for script/iframe that loads schedule
print('\nSearching for schedule load pattern...')
r = requests.get(base + '/index.php', params={'group': group}, timeout=10)
# Find all script src
soup = BeautifulSoup(r.text, 'lxml')
for s in soup.find_all('script', src=True):
    src = s.get('src', '')
    if 'schedule' in src or 'mai' in src:
        print('Script:', src[:80])
# Find iframes
for i in soup.find_all('iframe'):
    print('Iframe src:', i.get('src', '')[:80])
