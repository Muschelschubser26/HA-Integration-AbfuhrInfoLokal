"""Build synchronized, linked manuals from the shipped translations and source."""
from pathlib import Path
import json,sys,html,math
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,white
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from build import ROOT,metadata,manual_fingerprint,MANUALS,doc_json,write_doc_json
from datetime import date as Date
from hashlib import sha256
from manual_content import CHAPTERS

NAMES={'de':'AbfuhrInfoLokal-Bedienungsanleitung-DE.pdf','en':'AbfuhrInfoLokal-User-Manual-EN.pdf'}
NAV={'de':'Zum Inhaltsverzeichnis','en':'Back to table of contents'}
W,H=595.28,841.89;M=48;COL=W-2*M;NAVY=HexColor('#15384B');TEAL=HexColor('#087C88');GRAY=HexColor('#465562')
STYLE=ParagraphStyle('body',fontName='Helvetica',fontSize=11.2,leading=16.5,textColor=NAVY,spaceAfter=12)
SMALL=ParagraphStyle('reference',parent=STYLE,fontSize=9.6,leading=13.2)

def text(c,y,s,style=STYLE):
    p=Paragraph(html.escape(s),style);_,h=p.wrap(COL,1000);p.drawOn(c,M,y-h);return y-h-12

def generate(lang):
    i=lang=='en';tag,stage,rev=metadata();version,_,revision=rev.split('-');release=doc_json(ROOT,'manual_release.json');assert release['revision']==rev;updated=Date.fromisoformat(release['updated']);date=updated.strftime('%d.%m.%Y') if not i else updated.strftime('%d %B %Y').lstrip('0')
    chapters=[(key,en if i else de,intro[i], [pair[i] for pair in steps], note[i],figure,target) for key,de,en,intro,steps,note,figure,target in CHAPTERS]
    # Cover, introduction, then two TOC pages; other sections start at page 5.
    others=chapters[1:];toc_rows=26;toc_pages=math.ceil(len(chapters)/toc_rows);first=3+toc_pages
    pages={'intro':2,**{x[0]:first+n for n,x in enumerate(others)}}
    c=canvas.Canvas(str(ROOT/NAMES[lang]),pagesize=(W,H),invariant=1,pageCompression=1)
    c.setTitle(('AbfuhrInfoLokal User Manual' if i else 'AbfuhrInfoLokal Bedienungsanleitung')+' | '+rev);c.setAuthor('AbfuhrInfoLokal');c.setSubject(rev+' | '+lang.upper())
    def header(p,key,title,outline=True):
        c.bookmarkPage(key)
        if outline:c.addOutlineEntry(title,key,level=0)
        c.setFillColor(NAVY);c.setFont('Helvetica-Bold',10);c.drawString(M,H-30,'ABFUHRINFOLOKAL  /  '+('USER MANUAL' if i else 'BEDIENUNGSANLEITUNG'))
        c.setStrokeColor(TEAL);c.setLineWidth(1.5);c.line(M,H-39,W-M,H-39)
        c.setFillColor(TEAL);c.setFont('Helvetica-Bold',22);c.drawString(M,H-79,title)
        c.setStrokeColor(HexColor('#DCE4E8'));c.line(M,47,W-M,47)
        c.setFont('Helvetica',9);c.setFillColor(TEAL);c.drawString(M,30,NAV[lang]);c.linkRect('', 'toc',(M,24,M+160,42),relative=0,thickness=0)
        c.setFillColor(GRAY);c.drawCentredString(W/2,30,rev);c.drawRightString(W-M,30,str(p))
        return H-107
    def cross(y,label,target):
        c.setFillColor(TEAL);c.setFont('Helvetica-Bold',10);c.drawString(M,y,label);c.linkRect('',target,(M,y-3,M+c.stringWidth(label,'Helvetica-Bold',10),y+11),relative=0,thickness=0);return y-19
    c.bookmarkPage('cover');c.addOutlineEntry('Cover' if i else 'Titelseite','cover',level=0)
    c.setFillColor(NAVY);c.rect(0,H-15,W,15,fill=1,stroke=0)
    c.drawImage(str(ROOT/'assets/abfuhrinfolokal-icon.png'),(W-170)/2,H-265,170,170,mask='auto')
    c.setFillColor(NAVY);c.setFont('Helvetica-Bold',34);c.drawCentredString(W/2,H-318,'AbfuhrInfoLokal')
    c.setFont('Helvetica',23);c.drawCentredString(W/2,H-360,'User Manual' if i else 'Bedienungsanleitung')
    c.setStrokeColor(TEAL);c.setLineWidth(2);c.line(M,H-391,W-M,H-391)
    c.setFont('Helvetica-Bold',14);c.drawCentredString(W/2,H-435,f'Version {version}  |  {revision}  |  {stage}')
    c.setFont('Helvetica',12);c.drawCentredString(W/2,H-463,('Updated: ' if i else 'Aktualisiert: ')+date)
    c.setFillColor(GRAY);c.setFont('Helvetica',12);c.drawCentredString(W/2,95,'Home Assistant  /  '+('English' if i else 'Deutsch'));c.showPage()
    def normal(p,chapter):
        key,title,intro,steps,note,figure,target=chapter;y=header(p,key,title)
        y=text(c,y,intro)
        if steps:
            y=text(c,y,'Step by step' if i else 'So gehst Du vor:',ParagraphStyle('subhead',parent=STYLE,fontName='Helvetica-Bold',textColor=TEAL))
            for n,step in enumerate(steps,1):
                c.setFillColor(TEAL);c.setFont('Helvetica-Bold',11.2);c.drawString(M,y-12,str(n)+'.')
                para=Paragraph(html.escape(step),STYLE);_,h=para.wrap(COL-26,1000);para.drawOn(c,M+26,y-h);y-=h+8
        if figure:
            image=ROOT/'assets'/f'manual-card-{figure}-{lang}.png'
            ir=ImageReader(str(image));iw,ih=ir.getSize();ratio=min(COL/iw,(y-205)/ih);w,h=iw*ratio,ih*ratio;c.drawImage(ir,M+(COL-w)/2,y-h,w,h);y-=h+12
        y-=8;c.setStrokeColor(HexColor('#DCE4E8'));c.line(M,y,W-M,y);y-=12
        y=text(c,y,'Good to know' if i else 'Gut zu wissen',ParagraphStyle('note',parent=STYLE,fontName='Helvetica-Bold',textColor=TEAL))
        y=text(c,y,note,SMALL)
        target_title=next(ch[1] for ch in chapters if ch[0]==target)
        y=cross(y-5,('See also: ' if i else 'Siehe auch: ')+target_title,target)
        if y<65:raise RuntimeError(f'Page overflow {lang} {key} {y}')
        c.showPage()
    normal(2,chapters[0])
    entries=[chapters[0]]+others
    for n in range(toc_pages):
        key='toc' if n==0 else f'toc{n+1}';y=header(3+n,key,('Table of contents' if i else 'Inhaltsverzeichnis')+(f' ({n+1}/{toc_pages})' if toc_pages>1 else ''))
        for anchor,title,*_ in entries[n*toc_rows:(n+1)*toc_rows]:
            c.setFillColor(NAVY);c.setFont('Helvetica',11);c.drawString(M,y,title);c.setFillColor(TEAL);c.drawRightString(W-M,y,str(pages[anchor]));c.linkRect('',anchor,(M,y-5,W-M,y+13),relative=0,thickness=0);y-=25
        c.showPage()
    for j,ch in enumerate(others,first):normal(j,ch)
    c.save()
    return pages

if __name__=='__main__':
    de=generate('de');en=generate('en');assert de==en
    manifest={'revision':metadata()[2],'source_sha256':manual_fingerprint(ROOT),'pdf_sha256':{name:sha256((ROOT/name).read_bytes()).hexdigest() for name in MANUALS}}
    write_doc_json(ROOT,'manual_manifest.json',manifest);print(f'Manuals: {len(de)} linked sections per language')
