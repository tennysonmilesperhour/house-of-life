"""Read the openly licensed AED-TEI edition by witness and by sentence."""
import csv
from contextlib import closing
import functools
import html
import os
import re
import sqlite3
import tempfile
import threading
import zipfile
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / 'library/corpus/AED-TEI-v1.zip'
INDEX = ROOT / '.cache/aed-tei-reader-v1.sqlite3'
BASE = 'https://github.com/simondschweitzer/aed-tei/blob/v1.0/files/'
T = '{http://www.tei-c.org/ns/1.0}'
X = '{http://www.w3.org/XML/1998/namespace}'
LOCK = threading.Lock()
ENGLISH = {'cow': ['kuh', 'himmelskuh'], 'sky': ['himmel'], 'dream': ['traum'], 'star': ['stern'], 'stars': ['sterne', 'gestirne'],
           'gate': ['tor', 'pforte'], 'gates': ['tore', 'pforten'], 'falcon': ['falke'], 'book': ['buch'],
           'knows': ['kennt', 'weiß'], 'knowing': ['kennt', 'wissen'], 'recite': ['rezitieren', 'rezitiert', 'sprechen'],
           'temple': ['tempel'], 'coffin': ['sarg'], 'draw': ['zeichnen', 'zeichnen lassen'], 'image': ['bild'], 'living': ['lebenden', 'lebende'],
           'ritual': ['ritual', 'rituals'], 'sun': ['sonne'], 'heaven': ['himmel'], 'dreams': ['träume'], 'scribe': ['schreiber']}
COW = 'WHEOIX5P5ZAVVFU4BGO6OWASV4'
def parse_source(raw):
    try:
        return ET.fromstring(raw)
    except ET.ParseError:
        # Some contributor names in this release contain unescaped ampersands.
        escaped = re.sub(rb'&(?!amp;|lt;|gt;|quot;|apos;|#[0-9]+;|#x[0-9a-fA-F]+;)', b'&amp;', raw)
        return ET.fromstring(escaped)

def field(node, path):
    el = node.find(path)
    return ' '.join(''.join(el.itertext()).split()) if el is not None else ''
def xmlname(witness, suffix=''):
    return witness + suffix + '.xml'
@functools.lru_cache(maxsize=1)
def inventory():
    with zipfile.ZipFile(BOOK) as archive:
        return {Path(n).name:n for n in archive.namelist() if '/files/' in n and n.endswith('.xml')}
def index():
    if INDEX.exists():return
    with LOCK:
        if INDEX.exists():return
        INDEX.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=INDEX.parent, delete=False) as fp:path=Path(fp.name)
        try:
            with closing(sqlite3.connect(path)) as db, db, zipfile.ZipFile(BOOK) as book:
                db.execute('CREATE VIRTUAL TABLE passages USING fts5(witness UNINDEXED, anchor UNINDEXED, title, body)')
                db.execute('CREATE TABLE witnesses (id TEXT PRIMARY KEY,title TEXT,object TEXT,editor TEXT)')
                files=inventory()
                for name, member in sorted(files.items()):
                    if not re.fullmatch(r'[A-Z2-7]{26}\.xml',name):continue
                    witness=name[:-4]
                    translated=files.get(xmlname(witness,'_st'))
                    root=parse_source(book.read(translated or member))
                    title=field(root,'.//'+T+'titleStmt/'+T+'title')
                    obj=field(root,'.//'+T+'msIdentifier/'+T+'msName')
                    editor=field(root,'.//'+T+'principal/'+T+'persName')
                    db.execute('INSERT INTO witnesses VALUES(?,?,?,?)',(witness,title,obj,editor))
                    if translated:
                        rows=((witness,node.get('corresp','').removeprefix('src:'),title+' '+obj,' '.join(''.join(node.itertext()).split()))
                              for node in root.findall('.//'+T+'body//'+T+'s') if node.get('corresp'))
                        db.executemany('INSERT INTO passages VALUES(?,?,?,?)',rows)
            os.replace(path, INDEX)
        finally:path.unlink(missing_ok=True)
def h(s):return html.escape(str(s),quote=True)
def a(label,url):return '<a href="'+h(url)+'">'+h(label)+'</a>'
def page(query,witness):
    if not BOOK.is_file():
        return '<!doctype html><meta charset=utf-8><p>The Egyptian edition is missing from this copy. The portable repository includes it.</p>'
    index()
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Egyptian text reader · House of Life</title><style>body{font:17px/1.55 system-ui,sans-serif;max-width:820px;margin:3rem auto;padding:0 1rem 4rem;background:#f6f3e9;color:#212c27}h1,h2{font-family:Georgia,serif;line-height:1.15}a{color:#1e514b}input,button{padding:.6rem;font:inherit}input{max-width:60%}small{color:#455a50}li{margin:.8rem 0}article{border-top:1px solid #c8c5b7;padding:1rem 0}article:target{background:#f5e4aa}p{margin:.4rem 0}</style><nav>'+a('House of Life','/')+' · '+a('Egyptian text reader','/corpus')+'</nav><h1>Egyptian text reader</h1><form action="/corpus"><label for="q">Search a title, object or translated phrase</label><br><input id="q" name="q" value="'+h(query)+'" placeholder="Himmelskuh, Osiris, dream …"><button>Search</button></form>']
    with closing(sqlite3.connect(INDEX)) as db:
        if witness:
            record=db.execute('SELECT title,object,editor FROM witnesses WHERE id=?',(witness,)).fetchone()
            if record:
                title,obj,editor=record
                out.extend(['<h2>'+h(title)+'</h2><p>'+h(obj)+'</p><p>'+h(editor)+' · '+a('Original transcription',BASE+xmlname(witness))+' · '+a('Source record','https://thesaurus-linguae-aegyptiae.de/text/'+witness)+'</p>'])
                with zipfile.ZipFile(BOOK) as book:
                    raw=book.read(inventory()[xmlname(witness)])
                translated=dict(db.execute('SELECT anchor,body FROM passages WHERE witness=? ORDER BY rowid',(witness,)))
                try:
                    root=parse_source(raw)
                except ET.ParseError:
                    root=None
                    out.append('<p>The published transcription contains malformed markup. The translations below come from the separately encoded edition. The original transcription link preserves the source.</p>')
                entries=[]
                line=''
                if root is not None:
                    for node in root.findall('.//'+T+'body//'+T+'s'):
                        key=node.get(X+'id','')
                        lines=[n.get('n','') for n in node.iter(T+'lb')]
                        location='–'.join(dict.fromkeys(v for v in [line,*lines] if v))
                        if lines:line=lines[-1]
                        words=' '.join(''.join(w.itertext()).strip() for w in node.iter(T+'w'))
                        entries.append((key,location,words))
                else:
                    entries=[(key,'','') for key in translated]
                for key,location,words in entries:
                    consult=a('Ask the guide about this passage','/?witness='+quote(witness)+'&sentence='+quote(key)) if key in translated else ''
                    out.append('<article id="'+h(key)+'"><small>'+a('Passage '+(location or '•'),'#'+quote(key))+'</small><p lang="egy">'+h(words)+'</p><p>'+h(translated.get(key,'No sentence translation in this edition.'))+'</p>'+consult+'</article>')
            else:out.append('<p>No witness with that identifier in this edition.</p>')
        elif query:
            words=re.findall(r'[^\W_]+',query,flags=re.UNICODE)[:8]
            like='%'+query.replace('^','^^').replace('%','^%').replace('_','^_')+'%'
            hits=db.execute("SELECT id,title,object FROM witnesses WHERE title LIKE ? ESCAPE '^' OR object LIKE ? ESCAPE '^' OR id=? ORDER BY title LIMIT 60",(like,like,query)).fetchall()
            expr=' AND '.join('('+' OR '.join('"'+s+'"' for s in dict.fromkeys([w,*ENGLISH.get(w.lower(),[])]))+')' for w in words)
            rows=db.execute('SELECT witness,anchor,title,body FROM passages WHERE passages MATCH ? ORDER BY bm25(passages,0,0,0.15,1) LIMIT 50',(expr,)).fetchall() if expr else []
            out.extend(['<h2>Witnesses</h2><p>Up to 60 matching titles and objects.</p><ul>',*['<li>'+a(t or i,'/corpus?text='+i)+' · '+h(o)+'</li>' for i,t,o in hits],'</ul><h2>Passages</h2><p>Up to 50 matches. Most translations are German. Common English search words also look for German equivalents.</p>',*['<article>'+a(t,'/corpus?text='+i+'#'+quote(k))+'<p>'+h(v)+'</p></article>' for i,k,t,v in rows]])
            if not (hits or rows):out.append('<p>No match. Try one German word, a name, or an edition identifier.</p>')
        else:
            count=db.execute('SELECT count(*) FROM witnesses').fetchone()[0]; sent=db.execute('SELECT count(*) FROM passages').fetchone()[0]
            out.append('<p>Browse '+f'{count:,} texts and {sent:,} translated sentence records'+'. Begin with '+a('Seti I’s Book of the Heavenly Cow','/corpus?text='+COW+'#tlaIBUBdz0i8Cy90EtNjeOJDxorTX0')+' or explore '+a('Osiris','/corpus?q=Osiris')+'. A find in a second copy can carry different wording.</p>')
    out.append('<footer><hr>Source: Simon D. Schweitzer and the credited editors, '+a('AED-TEI v1.0','https://doi.org/10.5281/zenodo.3580939')+', based on the January 2018 TLA data. '+a('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/')+'. This display joins the source transcription and translation and flattens editorial markup. Consult the original XML for damaged and supplied signs.</footer></html>')
    return ''.join(out)

@functools.lru_cache(maxsize=1)
def curated_readings():
    with (ROOT/'catalogues/egyptian-passages.csv').open(encoding='utf-8', newline='') as source:
        return {(row['Text ID'],row['Sentence ID']):row for row in csv.DictReader(source)}

def passage_record(witness, sentence):
    """Return this editor's sentence and object, with a link to the source edition."""
    if not BOOK.is_file():
        return None
    index()
    with closing(sqlite3.connect(INDEX)) as db:
        hit=db.execute('SELECT w.title,w.object,w.editor,p.body FROM witnesses w JOIN passages p ON p.witness=w.id WHERE w.id=? AND p.anchor=? LIMIT 1',(witness,sentence)).fetchone()
    if hit is None:return None
    title,obj,editor,body=hit
    selected=curated_readings().get((witness,sentence),{})
    gloss=selected.get('Guide’s English reading','')
    return {'id':0,'title':selected.get('Reading',title)+' · '+obj, 'kind':'Egyptian text · editor’s translation',
            'body':f'{editor}. {obj}. {title}. The selected edition sentence reads: {body} The guide’s editorial English reading follows. {gloss}' if gloss else f'{editor}. {obj}. {title}. The selected edition sentence reads: {body}.',
            'url':selected.get('Edition line',BASE+xmlname(witness,'_st')),'local':'','extra':'https://doi.org/10.5281/zenodo.3580939','tier':'corpus'}
