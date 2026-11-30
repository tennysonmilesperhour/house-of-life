"""Read, match and display the guide's cross-disciplinary case studies."""
import csv
import re
import unicodedata
from html import escape
from pathlib import Path
from urllib.parse import urlencode

CATALOGUES = Path(__file__).resolve().parents[1] / 'catalogues'

def table(name):
    with (CATALOGUES / name).open(encoding='utf-8', newline='') as file:
        return {row['ID']: row for row in csv.DictReader(file)}

SOURCES = table('comparison-sources.csv')
CASES = table('comparisons.csv')
VOICE = 'Cross-field researcher'
ESOTERIC = 'Esoteric guide'
ESOTERIC_METHOD = (
    'For interpretive questions, begin inside the reader’s chosen esoteric and advanced-science perspective. '
    'State the strongest specific reading and credit the interpreter, or call it the guide’s own proposal. '
    'Explain what the sign, placement or sequence would ask a living participant to notice, do or become. '
    'When appropriate, map a particular optical, acoustic, geometric or material operation to features one can point to. '
    'Give the actual image or words next. State a concrete unresolved link without leading with academic objections. '
    'A proposed technology, frequency, transmission or remembered experience remains a hypothesis unless the records demonstrate it. '
    'For a straightforward identification or an explicit request for another approach, answer what was asked.'
)
PROTOCOL = (
    'Ground a proposed comparison in an identifiable Egyptian witness and the exact independent comparison source. '
    'Say who sees, speaks, acts, or measures and in which period. Map the relationship and its direction, including a mismatch. '
    'Generate a plausible candidate explanation and a historically grounded rival. Treat common citations, editions, or photos of the same object as one witness. '
    'Describe an observation that would favor one explanation, specifying what result would change the conclusion. '
    'Separate documented ancient intent, measured modern behavior, and a new hypothesis. Missing evidence stays open. '
    'For an unfamiliar pair, use only the supplied records and say which side or link needs to be sourced.'
)

def normalized(text):
    folded = unicodedata.normalize('NFKD', text.casefold())
    return ' '.join(re.findall(r'[^\W_]+', ''.join(c for c in folded if not unicodedata.combining(c))))

def matching_cases(question):
    query = ' ' + normalized(question) + ' '
    matias = bool(re.search(r'\b(?:matias|mattias|de e?stefano)\b',query))
    scored = []
    for case in CASES.values():
        weight = sum(len(term.split()) + 1 for phrase in case['Search phrases'].split('|')
                     if (term := normalized(phrase)) and ' ' + term + ' ' in query)
        if matias and case['ID'].startswith('md-'):
            if case['ID']=='md-nile':
                # A bare author name should not outrank a specific wall in the same question.
                weight = 1 if not re.search(r'nile|river|spine|abu simbel|ater tumti',query) else max(4,weight)
            elif case['ID']=='md-calibrate' and re.search(r'\b(?:frequenc\w*|resonan\w*|tuning|tune|calibrat\w*)\b',query):
                weight += 6
            elif weight:
                weight += 10
        if case['ID'].startswith('daily-'):
            if any(phrase.startswith('day ') and ' '+phrase+' ' in query for phrase in case['Search phrases'].split('|')):
                weight += 25
            elif weight and matias:
                weight += 10
            elif case['ID'] == 'daily-edfu' and ' edfu ' in query and matias and re.search(r'hancock|bass ?forge',query):
                weight += 20
        if normalized(case['Question']) in query:
            weight += 8
        if weight:
            scored.append((weight, case))
    return [case for _, case in sorted(scored, key=lambda item: -item[0])[:2]]

def comparative(question, mode):
    return mode == VOICE or bool(re.search(r'compar|analog|cross[- ]field|cross[- ]disciplin|rival (?:reading|explanation)|test.*hypothesis|decode', question, re.I))

def source_text(source):
    return ' '.join(source[key] for key in ('Author','Where to look','Observation','Boundary'))

def case_text(case):
    return ' '.join(case[key] for key in ('Esoteric reading','Ancient observation','Proposed relationship','Rival reading','Discriminating observation','Conclusion'))

def link(label, url):
    return '<a href="' + escape(url, quote=True) + '">' + escape(label) + '</a>'

def room():
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Compare interpretations · House of Life</title><style>body{font:17px/1.6 system-ui;color:#23332d;background:#f6f3e9;margin:auto;max-width:850px;padding:24px}h1,h2,h3{font-family:Georgia,serif;font-weight:normal;line-height:1.2}a{color:#17584d}article,details{border-top:1px solid #cdcbbc;padding:12px 0}summary{cursor:pointer}p{margin:8px 0 14px}li{margin:5px 0}small{color:#465b50}nav{margin:12px 0 28px}blockquote{margin:9px 0}</style>',
             '<nav>'+link('House of Life','/')+' · '+link('Method and reading guide','/notes/comparing-symbols.md')+'</nav>',
             '<h1>Compare interpretations</h1><p>Begin with what an image might ask a living traveler to do. Walk the Nile with Matías De Stefano, read BassForge on a pictured path, Hancock on a built passage, or choose another interpreter below. Each study opens with the esoteric reading and leads back to the wall, object or recording.</p><ul>']
    for case in CASES.values():
        parts.append('<li>'+link(case['Question'],'#'+case['ID'])+'</li>')
    parts.append('</ul><p>'+link('Browse all '+str(len(SOURCES))+' public sources','#sources')+'</p>')
    for case in CASES.values():
        parts.extend(['<article id="'+case['ID']+'"><h2>'+escape(case['Question'])+'</h2>',
                      '<p>'+link('Open lesson '+case['Lesson'],'/?lesson='+case['Lesson'])+' · '+
                      link('Ask about this comparison','/?'+urlencode({'compare':case['ID']}))+'</p>'])
        if case['ID']=='blue':
            parts.append('<div style="display:flex;flex-wrap:wrap;gap:12px">')
            for kind,caption in [('visible','Visible light, DSC00537'),('luminescence','Luminescence, DSC7848')]:
                img='/library/images/TT239-scene3-'+kind+'.jpg'
                parts.append('<figure style="margin:0;flex:1 1 260px"><a href="'+img+'"><img style="width:100%;height:auto" src="'+img+'" alt="'+caption+', detail of the damaged west wall of TT239"></a><figcaption>'+caption+'</figcaption></figure>')
            parts.append('</div><small>Alexander Ilin-Tomich, 2023 survey, CC0. Match the broken plaster around the figure and compare the surviving strokes. The author’s published overlay is in figure 4.</small>')
        if case['ID']=='daily-pour':
            original=SOURCES['dymorgan']
            href='/'+original['Local file']
            parts.append('<figure style="margin:16px 0"><a href="'+href+'"><img style="display:block;max-width:72%;max-height:580px;margin:0 auto;transform:rotate(90deg)" src="'+href+
                         '" alt="Scene 191 from the south façade at Kom Ombo, two gods pouring over the king with Sobek at the side"></a><figcaption>'+
                         link('De Morgan and colleagues, 1895, p. 145 · public domain',original['Read'])+'</figcaption></figure>')
            photo=SOURCES['dycornice']
            href='/'+photo['Local file']
            parts.append('<figure><a href="'+href+'"><img width="500" style="max-width:100%;height:auto" src="'+href+
                         '" alt="Philae cornice fragment with Thoth pouring over the king"></a><figcaption>'+
                         link('Philae cornice, Metropolitan Museum of Art · public domain',photo['Read'])+'</figcaption></figure>')
        if case['ID'] in ('md-ears','md-calibrate'):
            photo = SOURCES['mdkphoto']
            href = '/' + photo['Local file']
            parts.append('<figure><a href="'+href+'"><img width="420" style="max-width:100%;height:auto" src="'+href+
                         '" alt="An eye and ear on either side of the rear niche at Kom Ombo"></a><figcaption>'+
                         link('Rear niche photographed by Rémih',photo['Read'])+' · '+
                         link('CC BY-SA 3.0','https://creativecommons.org/licenses/by-sa/3.0/')+'</figcaption></figure>')
        for field in ('Esoteric reading','Ancient observation','Proposed relationship','Rival reading','Discriminating observation','Conclusion'):
            parts.append('<p><strong>'+escape('Read from within the tradition' if field=='Esoteric reading' else field)+'</strong><br>'+escape(case[field])+'</p>')
        parts.append('<ul>'+''.join('<li>'+link(SOURCES[key]['Title'],'#source-'+key)+'</li>' for key in case['Source IDs'].split())+'</ul></article>')
    parts.append('<h2 id="sources">Public sources</h2>')
    for key, source in SOURCES.items():
        parts.append('<article id="source-'+key+'"><h3>'+escape(source['Title'])+'</h3><small>'+escape(source['Author']+' · '+source['Discipline or witness'])+'</small>')
        parts.extend('<p>'+escape(source[field])+'</p>' for field in ('Where to look','Observation','Boundary'))
        links = [link(source['Access'],source['Read'])]
        if source['Related record']:
            links.append(link('Related edition or record',source['Related record']))
        if source['Local file']:
            links.append(link('Open local copy','/'+source['Local file']))
        parts.append('<p>'+' · '.join(links)+'</p></article>')
    return ''.join(parts)+'</html>'
