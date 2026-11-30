"""Dated texts, recording locators and practices from the first YOSOY cycle."""
import csv
import re
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from comparisons import link, normalized

INDEX = Path(__file__).resolve().parents[1] / 'catalogues/yosoy-daily.csv'
with INDEX.open(encoding='utf-8', newline='') as stream:
    DAYS = {int(row['Day']): row for row in csv.DictReader(stream)}

def named_days(text):
    return [DAYS[day] for day in dict.fromkeys(
        int(n) for n in re.findall(r'\b(?:day|día)\s*#?\s*(\d{1,3})\b', text, re.I)
    ) if day in DAYS]

def record(row):
    recordings = [row[k] for k in ('Recording', 'Second recording') if row[k]]
    description = ' '.join([row['Date'] + '.', row['Observation'] or row['Review']])
    if row['Syllable in recording title']:
        description += ' The original recording title gives the practice syllable '+row['Syllable in recording title']+'.'
    if row['Topics in text']:
        description += ' Text index terms: ' + row['Topics in text'].replace(' | ', ', ') + '.'
    if row['Lessons']:
        description += ' Guide lessons: ' + ', '.join(row['Lessons'].split()) + '.'
    return dict(id=0, title='YOSOY day '+row['Day']+' · '+row['Title'],
                kind=row['Text edition'], body=description, url=row['Read'],
                local='', extra=' | '.join(recordings), tier='daily')

def lookup(row):
    item = record(row)
    text = item['title']+' ('+row['Date']+'). '+(row['Observation'] or
           'The index identifies the dated reading as '+row['Title']+'.')+' [1]'
    if row['Syllable in recording title']:
        text += ' The recording title labels its practice syllable '+row['Syllable in recording title']+' [2].'
    if row['Lessons']:
        text += ' Open lesson '+row['Lessons'].split()[0]+' in the guided path for the practice.'
    sources = [item]
    for key, title in [('Recording','Recording title'),('Second recording','Second recording title')]:
        if row[key]:
            sources.append(dict(item, title=row[title], url=row[key], extra='',
                                body='Original dated recording. '+row['Review'], kind='YOSOY Red recording'))
    if not row['Recording']:
        sources.append(dict(item,title='Replay calendar, day '+row['Day'],url=row['Calendar page'],
                            kind='Program calendar',extra='',body='The entry gives no recording for this day.'))
        text += ' The replay calendar marks this date as having no video [2].'
    else:
        text += ' The dated recording'+('s are' if len(sources)>2 else ' is')+' linked below.'
    return {'answer':text,'sources':sources,'notice':None}

def page(query='', day='', selected=False):
    words = normalized(query).split()
    records = list(DAYS.values()) if not day else [DAYS[int(day)]] if day.isascii() and day.isdecimal() and int(day) in DAYS else []
    rows = [r for r in records if (not selected or r['Lessons']) and all(word in normalized(' '.join(
        r[key] for key in ('Day','Date','Title','Observation','Topics in text','Lessons','Recording title','Syllable in recording title'))) for word in words)]
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>365 daily teachings · House of Life</title><style>body{max-width:820px;margin:auto;padding:24px;background:#f6f3e9;color:#23332d;font:17px/1.55 system-ui}a{color:#17584d}h1,h2{font:normal 2.3em/1.15 Georgia,serif}h2{font-size:1.3em;margin:0}form,article{border-top:1px solid #bcbeb2;padding:16px 0}article p{margin:5px 0}input,button{padding:7px;font:inherit;max-width:95%}small{color:#465b50}label{display:block;margin:5px 0}nav{margin-bottom:22px}</style>',
             '<nav>'+link('House of Life','/')+' · '+link('Source trails and exercises','/notes/yosoy-daily-teachings.md')+'</nav>',
             '<h1>The 365 daily teachings</h1><p>Follow Matías De Stefano from August 2020 to August 2021. For a first practice with an Egyptian wall, '+link('begin at Edfu','/?lesson=2.7')+'.</p>',
             '<form action="/daily"><label for="q">Find a title, place or subject</label><input id="q" name="q" value="'+escape(query,quote=True)+'" placeholder="Edfu, Flower of Life, Libra">',
             '<label for="day">Day number</label><input id="day" type="number" name="day" min="1" max="365" value="'+escape(day,quote=True)+'">',
             '<label><input type="checkbox" name="selected" value="1"'+(' checked' if selected else '')+'> Only days linked to a practice</label><button>Find teachings</button> '+link('Show all days','/daily')+'</form>',
             '<p>'+str(len(rows))+(' teaching' if len(rows)==1 else ' teachings')+'</p>']
    for r in rows:
        n=r['Day']
        refs=[link('Read the teaching',r['Read'])]
        for k,label in [('Recording','Original recording'),('Second recording','Second recording')]:
            if r[k]:refs.append(link(label,r[k]))
        refs.append(link('Calendar page' if int(n)<=360 else 'Closing playlist',r['Calendar page']))
        for lesson in r['Lessons'].split():
            refs.append(link('Lesson '+lesson,'/?lesson='+lesson))
        parts.extend(['<article id="day-'+n+'"><h2>'+link('Day '+n+' · '+r['Title'],'/daily?'+urlencode({'day':n}))+'</h2>',
                      '<small>'+escape(r['Date']+' · '+r['Text edition']+(' · '+r['Series day'] if int(n)>360 else ''))+'</small>',
                      '<p>'+escape(r['Observation'] or r['Review'])+'</p>'])
        if r['Syllable in recording title']:
            parts.append('<p>Practice syllable in the original recording title · <strong>'+escape(r['Syllable in recording title'])+'</strong></p>')
        if r['Topics in text']:
            parts.append('<small>In the text · '+escape(r['Topics in text'].replace(' | ', ', '))+'</small>')
        parts.append('<p>'+' · '.join(refs)+'</p></article>')
    return ''.join(parts)+'</html>'
