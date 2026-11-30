"""Local source retrieval. Bibliographic leads never serve as evidence of a claim."""
import csv
import json
import re
import sqlite3
import threading
from pathlib import Path
from urllib.parse import urlsplit
from daily import DAYS, named_days, record as daily_record
from comparisons import CASES, SOURCES, VOICE, ESOTERIC, ESOTERIC_METHOD, case_text, comparative, matching_cases, source_text
ROOT = Path(__file__).resolve().parents[1]
STOP = set("a an and the what which when why where who me my i is are of in to about at and an as with that tell give does how did please do can would have this there with it into what could from some should for like read best compare this those them way show your or that say said".split())
MODES = {
    ESOTERIC: ESOTERIC_METHOD,
    VOICE: 'Explore a possible cross-disciplinary interpretation. Attribute an original hypothesis to the guide and state what evidence would change it.',
    'Archivist': 'Speak as a present-day research librarian. Compare ancient testimony, independent research, and the claims of named modern authors.',
    'Temple scribe': 'Adopt the teaching manner of an imagined temple scribe. Attend to the maker, intended reader, object, and the words accompanying an action.',
    'Keeper of the gates': 'Guide the reader through a scene like an imagined keeper of a gate. Describe what is visible, who addresses whom, and what changes. Invite close observation.',
    'Wisdom teacher': 'Use a reflective teaching voice inspired by Egyptian wisdom literature. Offer a concrete contemporary application when asked for counsel, identifying it as a present-day reading.'
}
def records(file):
    with (ROOT/'catalogues'/file).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
def make_index():
    db=sqlite3.connect(':memory:',check_same_thread=False)
    db.row_factory=sqlite3.Row
    db.execute('CREATE VIRTUAL TABLE docs USING fts5(title, body, kind, url UNINDEXED, local UNINDEXED, extra UNINDEXED, tier UNINDEXED, tokenize="porter unicode61")')
    def put(title,body,kind,url,local='',extra='',tier='evidence'):
        db.execute('INSERT INTO docs VALUES(?,?,?,?,?,?,?)',(title,body,kind,url,local,extra,tier))
    for day in DAYS.values():
        r=daily_record(day)
        put(r['title'],r['body'],r['kind'],r['url'],extra=r['extra'],tier='daily')
    for key, source in SOURCES.items():
        put(source['Title'], source_text(source), source['Discipline or witness'], source['Read'],
            source['Local file'], source['Related record'], tier='comparison-source')
    for case in CASES.values():
        first = SOURCES[case['Source IDs'].split()[0]]
        put(case['Question'], case_text(case), 'Worked interpretation by the guide', first['Read'],
            extra=' | '.join(SOURCES[key]['Read'] for key in case['Source IDs'].split()[1:]), tier='comparison')
    for r in records('evidence.csv'):
        put(r['Title'],r['Research note'],r['Source type'],r['Source'],r['Local file'],r['Additional sources'])
    for r in records('scenes.csv'):
        url=r['Image or primary record'];plate=urlsplit(url).query.removeprefix('photo=')
        image='library/images/'+plate+'.jpg'
        put(r['Artwork or inscription']+' · '+r['Monument'],' '.join(r[k] for k in ('Research question','Wall or locator','Period','Egyptian content','Why use this artwork / whose interpretation','Evidence limit')),'Ranked scene',url,image if (ROOT/image).is_file() else '',r['Additional reading'])
    for r in records('amduat-hours.csv'):
        put('Amduat · hour '+r['Hour']+' · '+r['Reading focus'], 'Budge, Book of Am-Tuat. Chapter begins at OCR line '+r['Opening line in local OCR']+' and PDF page '+r['Opening PDF page']+'.','Amduat hour locator',r['Facsimile'],r['Local scan'],tier='locator')
    for r in records('book-of-dead-numbers.csv'):
        urls=r['Linked UCL study pages'].split(' | ') if r['Linked UCL study pages'] else []
        put('Book of the Dead · spell '+r['Number'],r['Numbering group']+'. Discovery topics: '+r['Discovery tags from entry wording']+'. A number refers to a modern catalogue entry.', 'Spell index locator',urls[0] if urls else r['UCL index'],extra=' | '.join(urls[1:]+[r['UCL index']]) if urls else '',tier='locator')
    for r in records('unas-wall-index.csv'):
        put('Unas · '+r['Printed heading']+' · '+r['Panel'], 'Pyramid Texts in the pyramid of Unas at Saqqara. '+r['Entry type']+'. The linked panel gives the translation and paired hieroglyphs.', 'Wall and utterance locator',r['Translation locator'],extra=r['Hieroglyphic panel'],tier='locator')
    for r in records('tt33-scenes.csv'):
        put('TT33 · Book of Caverns scene '+r['Scene']+' ('+r['Printed numeral']+')',r['Editorial note']+' PDF diagram labels on pages '+(r['PDF pages with diagram label'] or 'unavailable')+'. Daniel A. Werning, tomb of Petamenophis.', 'Excavation edition locator',r['Edition locator'],'library/plates/TT33-Book-of-Caverns-BSA66.pdf',r['DataCite scene DOI'],tier='locator')
    for r in records('video-chapters.csv'):
        put(r['Creator chapter label']+' · '+r['Video title'],r['Channel']+' chapter at '+r['Time in creator description']+'. Label and time are from the upload description.', 'Creator chapter locator',r['Timestamped video'],tier='locator')
    for r in records('public-reading-room.csv'):
        put(r['Book']+' · '+r['Author'],r['Approach']+'. '+r['Access']+'. '+r['Where to begin']+' See lesson '+r['Lesson']+'.',
            'Public full text · reading guide',r['Read'],extra=r['Read alongside'],tier='reading')
    video_titles={r['Video ID']:r['Title'] for r in records('video-review-coverage.csv')}
    for r in records('video-source-index.csv'):
        put(r['Title'],r['Channel']+'. '+r['Recording review']+' Description topics: '+(r['Description topic matches'] or 'none of the selected terms')+'. Published '+r['Publication date']+'.', 'Channel bibliography',r['Video'],tier='lead')
    for r in records('caption-search-locators.csv'):
        title=video_titles.get(r['Video ID'],r['Video ID'])
        put(title+' · '+r['Term matched in caption'], r['Collection']+'. '+r['Search family']+'. This term occurs in the caption at '+r['Seconds']+' seconds. Replay the surrounding passage to establish what the speaker means.', 'Timed caption locator', r['Replay'], tier='locator')
    for cue in records('recording-citation-cues.csv'):
        put(cue['Cue']+' · '+cue['Title'],cue['Kind']+' in the caption window '+cue['Caption window start']+'–'+cue['Window end']+'. '+cue['Use'],
            'Source name in a caption window',cue['Play window'],tier='locator')
    for r in records('description-destinations.csv'):
        title=r['Independent catalogue title'] or r['Page title or product locator'] or r['Printed outbound URL']
        put(title,r['What the link establishes']+' Cited in '+r['Number of citing uploads']+' upload descriptions. '+r['Retrieval status']+'.','Link in a video description',r['Catalogue or DOI'] or r['Printed outbound URL'],extra=' | '.join(r['Source uploads'].split(' | ')[:3]),tier='lead')
    for r in records('full-texts.csv'):
        p=r['Local file'];lines=(ROOT/p).read_text(errors='replace').splitlines()
        for start in range(0,len(lines),42):
            body=' '.join(' '.join(lines[start:start+48]).split())
            if len(body)<90:continue
            put(r['Title']+' · lines '+str(start+1)+'–'+str(min(start+48,len(lines))),body,('Historical edition, OCR' if r.get('Local facsimile') else 'Historical text edition'),r['Facsimile'],p,r.get('Local facsimile',''),tier='text')
    for r in records('plate-editions.csv'):
        path=Path(r['Local file'])
        cache=ROOT/'.cache/pages'/(path.stem+'.jsonl')
        if not cache.is_file():continue
        for line in cache.read_text().splitlines():
            item=json.loads(line); words=item['text'].split()
            if len(words)<20:continue
            for i in range(0,len(words),200):
                put(r['Title']+' · PDF page '+str(item['page']),' '.join(words[i:i+245]),'Published edition, text layer',r['PDF']+'#page='+str(item['page']),str(path),r['Publisher record'],tier='text')
    for r in records('photographs.csv'):
        put(r['Plate']+' · Nefertari, QV66, Valley of the Queens',r['Caption'],'Archival photograph',r['Record'],r['Local file'],tier='plate')
    for filename,title,link,details in [
        ('karnak-pages.csv','Publisher page title','Project page',''),('berkeley-coffins.csv','Collection and accession','Project record','Page heading'),
        ('author-works.csv','Title','URL','Contributor'),('hancock-supernatural-reading.csv','Work','Hancock reading list','Contributors as displayed'),
        ('tt33-photo-register.csv','Registered title','DataCite record','Subtitle or locator'),('taylor-site-index.csv','Page','URL','Keyword matches in page or image labels'),('publisher-pages.csv','Title or page label','URL','Site or account'),
        ('bassforge-publications.csv','Official product listing','URL','Type as listed'),('hancock-books.csv','Official listing','Source',''),
        ('paper-discovery.csv','Title','Record','Authors')]:
        if not (ROOT/'catalogues'/filename).exists():continue
        for r in records(filename):
            put(r[title],filename.split('.')[0]+' '+r.get(details,'')+'. Catalogue metadata only. Contents have not been verified from this record.', 'Bibliographic lead',r[link],tier='lead')
    db.commit()
    return db
DB=make_index()
LOCK=threading.Lock()
def terms(q):
    return list(dict.fromkeys(x for x in re.findall(r"[\w]+",q.lower()) if x not in STOP and len(x)>1))[:30]
def search(q,limit=8,tier=None):
    words=terms(q)
    if not words:return []
    expr=' OR '.join('"'+w+'"' for w in words)
    sql='SELECT rowid AS id, *, bm25(docs,4,1,0.1) AS score FROM docs WHERE docs MATCH ?'
    args=[expr]
    if tier:sql+=' AND tier=?';args.append(tier)
    sql+=' ORDER BY score LIMIT ?';args.append(limit)
    with LOCK:return [dict(r) for r in DB.execute(sql,args)]
def comparison_records(case, keys=None):
    result = []
    sources = [SOURCES[key] for key in (case['Source IDs'].split() if keys is None else keys)]
    with LOCK:
        for source in sources:
            row = DB.execute("SELECT rowid AS id,* FROM docs WHERE tier='comparison-source' AND title=? AND url=?",
                             (source['Title'],source['Read'])).fetchone()
            if row:
                result.append(dict(row))
    return result

def chamber_group_keys(question):
    """Return the Giza groups named by number in the current question, in reading order."""
    lists = re.findall(r'\bgroups?\s+(\d{1,2}\b(?:\s*(?:,\s*(?:and\s+)?|and\s+|&\s*|versus\s+|vs\.?\s+)\d{1,2}\b)*)',
                       question, re.I)
    numbers = (int(n) for value in lists for n in re.findall(r'\d+',value))
    return list(dict.fromkeys(f'mdg{n:02}' for n in numbers if 1 <= n <= 15))

def context(q,mode,history):
    query=q
    if history and (len(terms(q))<=4 or (mode in (VOICE,ESOTERIC) and not matching_cases(q) and re.search(r'\b(observation|interpretation|evidence|change|rival|prediction)\b',q,re.I)) or re.search(r'\b(that|those|them|it|this|previous|second one)\b',q,re.I)):
        query+=' '+history[-1]['q']
    if mode=='Wisdom teacher' and not re.search('Nefertari|gate|resonan|BassForge',query,re.I):query+=' Ptahhotep'
    queries=[(query,'evidence',3),(query,'text',2),(query,'plate',1)]
    if re.search(r'\b(book[s]?|reading|read|full text|free|public access)\b',q,re.I):
        queries.insert(0,(query,'reading',3))
    if re.search(r'\b(book[s]?|papers?|videos?|wrote|watch|read|article[s]?|bibliography|published)\b',q,re.I):
        queries.append((query,'lead',2))
    # Keep exact identifiers together so a room number or an utterance cannot match a different record.
    panel = re.search(r'\b(?:utterance|PT)\s*(\d+)\b',q,re.I)
    cavern = re.search(r'\bscene\s+(\d+)\b',q,re.I) if re.search(r'tt\s*33|caverns|petamenophis',q,re.I) else None
    result=[]
    if panel or cavern:
        label = ('Unas · Utterance '+panel[1]) if panel else ('TT33 · Book of Caverns scene '+cavern[1]+' (')
        with LOCK:
            candidates=DB.execute("SELECT rowid AS id,* FROM docs WHERE tier='locator' AND title LIKE ?",(label+'%',)).fetchall()
        result.extend(dict(r) for r in candidates if not panel or re.match(re.escape(label)+r'(?!\d)', r['title'],re.I))
    spell = re.search(r'\b(?:BD|spell)\s*(\d+)\b',q,re.I)
    if spell and not (panel or cavern):
        with LOCK:
            row=DB.execute("SELECT rowid AS id,* FROM docs WHERE tier='locator' AND title=?",('Book of the Dead · spell '+spell[1],)).fetchone()
        spell_row=dict(row) if row else None
    else:
        spell_row=None
    if re.search(r'chapter|timestamp|minute|where.*video',q,re.I):queries.insert(0,(query,'locator',2))
    # Preserve both sides of a comparison even if one has more matching terms.
    anchors={'bassforge':'BassForge on burial-wall navigation and downloads','dendera':'Sound measurements at Dendera',
             'ptahhotep':'Ptahhotep on listening, learning and humility','naydl':'Jeremy Naydler',
             'mccarthy':'Josephine McCarthy','hancock':'Graham Hancock and Santha Faiia',
             'letters to the dead':'Consulting ancestors through letters','clay taylor':'Clay Taylor and the optical analogy'}
    chosen=[title for name,title in anchors.items() if name in query.lower()]
    passage_topics=[
        (r'26[.,]9\s*(?:hz|hertz)|(?:turczan|cymatics).*?(?:ibm|microscop)', 'Engle assigns 26.9 Hz to the visual symmetry'),
        (r'(?:double|two)\s+maats?|(?:hancock|maat).*?(?:judg[em]*ent|scales|weighing)', 'The hall of Maat · correcting the slide location'),
        (r'roxq?u?te|roqxute|(?:isis.*?seti|seti.*?isis)', 'Isis offers life to Seti at Abydos'),
        (r'(?:cathode|dendera.*?(?:tube|serpent|bulb|crypt)|serpent.*?dendera)', 'Engle likens a Dendera motif to a cathode-ray tube'),
        (r'ostrich|winding waterway', 'The ostrich at the Winding Waterway'),
        (r'nedjmet|(?:bassforge|engle|rogan|optical|sphere).*?(?:papyrus|sheet|optical|illustration)|papyrus.*?(?:bassforge|engle|rogan|optical)', 'Nedjmet and BassForge'),
        (r'osir(?:ei|i)on.*?(?:sound|acoustic|frequen|hertz|pitch|resonan)|(?:sound|acoustic|frequen|hertz|pitch|resonan).*?osir(?:ei|i)on', 'BassForge Osireion acoustic ranges'),
        (r'hancock.*?(?:great pyramid|kv34|thutmose)|(?:great pyramid|kv34|thutmose).*?hancock', 'Hancock names Thutmose III'),
        (r'\bmendes\b', 'Mendes naos · proposed information download'),
        (r'(?:farr|wiedemann).*?(?:ka\b|hatshepsut|crown|plate|obelisk)', 'Farr, Wiedemann and Hatshepsut'),
    ]
    chosen[:0]=[title for pattern,title in passage_topics if re.search(pattern,query,re.I)]
    if 'ptahhotep' in query.lower() and re.search('disagre|conflict|argu|listen|speak',query,re.I):
        chosen.insert(0,'Ptahhotep on conflict, speech and a council')
    with LOCK:
        for title in chosen:
            row=DB.execute("SELECT *,rowid AS id FROM docs WHERE tier='evidence' AND title LIKE ? LIMIT 1",(title+'%',)).fetchone()
            if row:result.append(dict(row))
    for query,tier,count in queries:
        matches=search(query,12,tier)
        if tier=='text' and re.search('BassForge|Hancock|Engle|cymatic|hertz',q,re.I):continue
        if tier=='plate' and not re.search('QV66|Nefertari|Thoth|portal|image|photo|plate|bird|spell',query,re.I):continue
        for r in matches:
            if any(x['title']==r['title'] for x in result):continue
            result.append(r);count-=1
            if count==0:break
    if spell_row:
        result.insert(min(2,len(result)),spell_row)
    if not result:result=search(query,3,'lead')
    cases = matching_cases(query)
    daily = [daily_record(row) for row in named_days(query)]
    if daily or cases and cases[0]['ID'].startswith('daily-'):
        if cases and cases[0]['ID'].startswith('daily-'):
            daily.extend(comparison_records(cases[0]))
        unique = {}
        for item in daily+result:
            unique.setdefault(item['url'],item)
        return list(unique.values())[:10]
    if mode == ESOTERIC:
        # Give an explicitly requested speaker a place even when comparing several authors.
        primary = []
        for pattern, source in [(r'\b(?:bassforge|bass forge|base forge|engle)\b','bassforge'),
                                (r'\bhancock\b','hancock')]:
            if re.search(pattern,query,re.I):
                primary.extend(comparison_records(CASES['waypoint'],[source]))
        if not cases and not (chosen or panel or spell or cavern) and re.search(r'\b(waypoints?|astral|downloads?)\b',query,re.I):
            cases = [CASES['waypoint']]
        for case in cases:
            keys = list(dict.fromkeys((case['Esoteric sources']+' '+case['Source IDs']).split()))
            primary.extend(comparison_records(case,keys[:3] if len(cases)>1 else keys[:5]))
        # The chamber groups supplied different accounts of the same room.
        if re.search(r'king.s chamber|pyramid|giza|mat[ií]as|stefano|chamber groups?',query,re.I):
            keys = chamber_group_keys(q)
            if keys:
                primary = comparison_records(CASES['md-chamber'],keys)+primary
        if primary:
            # Keep exact wall and spell locators, and preserve other relevant ancient records.
            locators = [r for r in result if r['tier']=='locator'][:2] if panel or spell or cavern else []
            ordered = locators + primary + result
            return list({r['id']:r for r in ordered}.values())[:8]
    # A named witness such as TT239 should be findable even when the reader asks in the ordinary guide voice.
    if cases and (comparative(q,mode) or not chosen and not (cavern or panel or spell)):
        paired = []
        for case in cases:
            records_ = comparison_records(case)
            if len(cases)>1:
                # A mixed question needs the best evidence for each named subject, e.g. the instrument and its experiment.
                ranked_urls = {r['url']:i for i,r in enumerate(search(query,40,'comparison-source'))}
                records_.sort(key=lambda r:ranked_urls.get(r['url'],100))
            pair = records_[:3] if len(cases)>1 else records_[:5]
            paired.extend(r for r in pair if r['id'] not in {x['id'] for x in paired})
        if chosen and mode != VOICE:
            paired = result[:2] + paired
        result = paired + [r for r in result if r['id'] not in {x['id'] for x in paired}]
    elif comparative(q,mode):
        matches = search(query,3,'comparison-source')
        # Preserve archival records for the Egyptian object and retrieve comparative work as well.
        result = result[:2] + matches + [r for r in result[2:] if r['id'] not in {x['id'] for x in matches}]
    return result[:7]

def focused_context(record,q,mode,history):
    """A selected object's provenance must never be inferred from another monument."""
    if record['tier']!='plate':
        return [record]+[r for r in context(q,mode,history) if r['id']!=record['id']][:5]
    body=record['body']
    spell=re.search(r'(?:Spell|Chapter)\s+(\d+)',body,re.I)
    key='Nefertari '+(spell.group() if spell else body[:120])
    selected=[record]
    for r in search(key,16,'evidence'):
        if 'nefertari' not in (r['title']+r['body']).lower():continue
        if spell:
            mentioned=re.findall(r'(?:Book of the Dead|Spell|Chapter)\s+(\d+)',r['title']+' '+r['body'],re.I)
            if not mentioned or mentioned[0]!=spell[1]:continue
        if r['title'] not in [v['title'] for v in selected]:selected.append(r)
        if len(selected)>=3:break
    for name in ('BassForge','Hancock','McCarthy','Naydler','Dendera','Unas','Ptahhotep'):
        if name.lower() in q.lower():
            match=context(name,mode,[])
            for r in match[:1]:
                if r['id'] not in [v['id'] for v in selected]:selected.append(r)
    return selected

