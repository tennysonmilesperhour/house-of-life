"""Local source retrieval. Bibliographic leads never serve as evidence of a claim."""
import csv
import json
import re
import sqlite3
import threading
from pathlib import Path
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parents[1]
STOP = set("a an and the what which when why where who me my i is are of in to about at and an as with that tell give does how did please do can would have this there with it into what could from some should for like read best compare this those them way show your or that say said".split())
MODES = {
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
    for r in records('evidence.csv'):
        put(r['Title'],r['Research note'],r['Source type'],r['Source'],r['Local file'],r['Additional sources'])
    for r in records('scenes.csv'):
        url=r['Image or primary record'];plate=urlsplit(url).query.removeprefix('photo=')
        image='library/images/'+plate+'.jpg'
        put(r['Artwork or inscription']+' · '+r['Monument'],' '.join(r[k] for k in ('Research question','Wall or locator','Period','Egyptian content','Why use this artwork / whose interpretation','Evidence limit')),'Ranked scene',url,image if (ROOT/image).is_file() else '',r['Additional reading'])
    for r in records('full-texts.csv'):
        p=r['Local file'];lines=(ROOT/p).read_text(errors='replace').splitlines()
        for start in range(0,len(lines),42):
            body=' '.join(' '.join(lines[start:start+48]).split())
            if len(body)<90:continue
            put(r['Title']+' · lines '+str(start+1)+'–'+str(min(start+48,len(lines))),body,'Historical edition, OCR',r['Facsimile'],p,tier='text')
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
        ('author-works.csv','Title','URL','Contributor'),('hancock-videos.csv','Title','URL','Channel tab'),
        ('bassforge-videos.csv','Title','URL','Title-based discovery tag'),('publisher-pages.csv','Title or page label','URL','Site or account'),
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
def context(q,mode,history):
    query=q
    if history and (len(terms(q))<=4 or re.search(r'\b(that|those|them|it|this|previous|second one)\b',q,re.I)):
        query+=' '+history[-1]['q']
    if mode=='Wisdom teacher' and not re.search('Nefertari|gate|resonan|BassForge',query,re.I):query+=' Ptahhotep'
    queries=[(query,'evidence',3),(query,'text',2),(query,'plate',1)]
    if re.search(r'\b(book[s]?|papers?|videos?|wrote|watch|read|article[s]?|bibliography|published)\b',q,re.I):
        queries.append((query,'lead',2))
    result=[]
    # Preserve both sides of a comparison even if one has more matching terms.
    anchors={'bassforge':'BassForge on burial-wall navigation and downloads','dendera':'Sound measurements at Dendera',
             'ptahhotep':'Ptahhotep on listening, learning and humility','naydl':'Jeremy Naydler',
             'mccarthy':'Josephine McCarthy','hancock':'Graham Hancock and Santha Faiia',
             'letters to the dead':'Consulting ancestors through letters','clay taylor':'Clay Taylor and the optical analogy'}
    chosen=[title for name,title in anchors.items() if name in query.lower()]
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
    if not result:result=search(query,3,'lead')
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

