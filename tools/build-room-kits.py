"""Rebuild the printable landscape installation kits from the verified archive. Requires reportlab and Pillow."""
import json,csv,sys,os,math
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import inch
from reportlab.lib.utils import simpleSplit,ImageReader
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter,landscape
from PIL import Image
R=Path(__file__).resolve().parents[1];rooms=json.loads((R/'app/rooms.json').read_text())
S={x['ID']:x for x in csv.DictReader(open(R/'catalogues/comparison-sources.csv'))}
P={x['Plate']:x['Record'] for x in csv.DictReader(open(R/'catalogues/photographs.csv'))}
O=R/'library/room-kits';O.mkdir(exist_ok=True)
W,H=landscape(letter);ink=HexColor('#172d28');grey=HexColor('#4b5752')
def words(c,s,y,width=700,size=12,line=17,font='Helvetica',x=46):
 for v in simpleSplit(s,font,size,width):
  c.setFont(font,size);c.drawString(x,y,v);y-=line
 return y-7
def header(c,title,subtitle):
 c.setFillColor(ink);c.setFont('Times-Roman',28);c.drawString(46,H-57,title);return words(c,subtitle,H-82)
def floor(c,key,x,y,w,h):
 c.setStrokeColor(ink);c.setLineWidth(2);c.rect(x,y,w,h);c.setFont('Helvetica',9)
 points={'dendera':[(.5,.92,'P')],'mendes':[(.24,.2,'A')],'address':[(.50,.92,'M1'),(.80,.92,'M2')],'kom':[(0.1,.25,'A'),(.5,.93,'B/C')],'qv':[(.45,.08,'A'),(.09,.12,'B'),(.06,.66,'C')],'solar':[(.5,.93,'A/B')]}[key]
 for xx,yy,tag in points:
  ax=x+xx*w;ay=y+yy*h;c.setFillColor(ink);c.circle(ax,ay,9,fill=1);c.setFillColor(HexColor('#ffffff'));c.setFont('Helvetica-Bold',8);c.drawCentredString(ax,ay-3,tag)
 c.setFillColor(ink);c.setFont('Helvetica',9);c.drawCentredString(x+w*(.24 if key=='mendes' else .65 if key=='address' else .5),y+h*(.62 if key=='mendes' else .46),'viewing mark')
 c.setDash(3,3);c.circle(x+w*(.24 if key=='mendes' else .65 if key=='address' else .5),y+h*(.74 if key=='mendes' else .58),5);c.setDash()
def copyright_link(c,station):
 if station.get('photo'):return P[station['photo']]
 if station.get('source'):return S[station['source']]['Read']
 return station.get('url','')
selected=sys.argv[1:] or rooms
for key in selected:
 r=rooms[key]
 c=Canvas(str(O/r['pack']),pagesize=(W,H),pageCompression=1)
 c.setTitle(r['name']+' | House of Life installation plates')
 y=header(c,r['name'],r['aim']);y=words(c,'Set up the room',y-9,size=17,font='Times-Bold')
 floor(c,key,46,y-163,210,140)
 yy=words(c,r['layout'],y-19,440,x=292);yy=words(c,r['materials'],yy-5,440,x=292)
 y=min(y-189,yy-12)
 y=words(c,'Hang the plates',y,size=17,font='Times-Bold')
 for st in r['stations']:y=words(c,st['key']+'   '+st['mount'],y,700,size=11,line=15)
 y=words(c,'Print one-sided in landscape on Letter or A4 using “fit”. Fold the caption strip behind the sheet during a trial. Use matched page sizes. The drawing is a relative floor plan; distances and eye height are modern installation choices.',y-3,700,size=10,line=13)
 c.showPage()
 for st in r['stations']:
  if st.get('control'):
   c.setFillColor(HexColor('#e2dfd6'));c.rect(35,73,W-70,H-105,stroke=0,fill=1)
  else:
   im=Image.open(R/'library/images'/st['image'])
   if st.get('rotation'):im=im.transpose(Image.Transpose.ROTATE_270)
   scale=min((W-64)/im.width,(H-86)/im.height);ww,hh=im.width*scale,im.height*scale
   import io
   encoded=io.BytesIO();im.convert('RGB').save(encoded,format='JPEG',quality=94);encoded.seek(0)
   if r.get('routing') and st['key'] in ['E','H']:ww=hh=280
   c.drawImage(ImageReader(encoded),(W-ww)/2,65+(H-86-hh)/2,width=ww,height=hh)
  c.setStrokeColor(grey);c.setDash(2,3);c.line(35,59,W-35,59);c.setDash()
  c.setFillColor(ink);c.setFont('Helvetica-Bold',11);c.drawString(38,42,st['key']+'   '+st['name']);words(c,st.get('caption','Plain comparison field. Use in place of B.'),27,700,8,10,x=38)
  u=copyright_link(c,st)
  if u:c.linkURL(u,(36,25,W-36,53),relative=0)
  import re
  m=re.search(r'CC BY-SA ([0-9.]+[0-9])',st.get('caption',''))
  if m:
   license_url='https://creativecommons.org/licenses/by-sa/'+m[1]+'/'
   c.setFont('Helvetica',7);c.drawString(38,8,license_url);c.linkURL(license_url,(37,5,265,18),relative=0)
  c.showPage()
 y=header(c,'Guide to the installation','Modern working reconstruction. Keep this page outside the room until you have recorded a first observation.')
 for label,k in [('Historical anchor','basis'),('Proposed address','address'),('Mechanism to test','mechanism'),('A competing explanation','alternative')]:
  y=words(c,label,y-5,size=14,font='Times-Bold');y=words(c,r[k],y,700,size=11,line=15)
 y=words(c,'Source records',y,size=14,font='Times-Bold')
 for k in r['sources']:
  source=S[k];c.setFillColor(ink);c.setFont('Helvetica',9);c.drawString(46,y,source['Title']);c.linkURL(source['Read'],(46,y-3,W-46,y+8));y-=13
 assert y>20,(key,y)
 c.showPage()
 y=header(c,'Walk the intact arrangement','A guided passage composed for this installation. Use the original arrangement before comparing variations.')
 for step in r['passage']:
  y=words(c,step['plate']+'   '+step['name'],y-5,size=16,font='Times-Bold')
  y=words(c,step['cue'],y,700,size=12,line=16)
 assert y>25,(key,y)
 c.showPage();c.save()
