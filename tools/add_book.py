#!/usr/bin/env python3
"""नई किताब जोड़ना:
  python3 tools/add_book.py --slug mahavirashtak --title "महावीराष्टक" --subtitle "सरल विवेचन" --pdf किताब.pdf [--docx किताब.docx]
ज़रूरी औज़ार: pdftoppm, pdftotext (poppler), PIL (pillow). PDF 25MB से बड़ी हो तो भी चलेगा, क्योंकि PDF पर भी 25MB की सीमा है (अगर बड़ी हो तो पहले छोटी करें)।
--docx देने पर पाठ/आवाज़ साफ़ बनती है (PDF के पाठ में कभी-कभी "के वल" जैसे खाली स्थान आते हैं)।
"""
import argparse,json,os,re,shutil,subprocess,html,bisect
ap=argparse.ArgumentParser()
ap.add_argument('--slug',required=True);ap.add_argument('--title',required=True);ap.add_argument('--subtitle',default='')
ap.add_argument('--pdf',required=True);ap.add_argument('--docx');ap.add_argument('--width',type=int,default=900)
a=ap.parse_args()
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=os.path.join(root,'books',a.slug);os.makedirs(os.path.join(d,'pages'),exist_ok=True)
shutil.copy(a.pdf,os.path.join(d,'book.pdf'))
for f in os.listdir(os.path.join(d,'pages')):os.remove(os.path.join(d,'pages',f))
subprocess.run(['pdftoppm','-jpeg','-jpegopt','quality=72','-scale-to-x',str(a.width),'-scale-to-y','-1',a.pdf,os.path.join(d,'pages','p')],check=True)
for f in os.listdir(os.path.join(d,'pages')):  # viewer 3 अंकों वाले नाम (p-001.jpg) माँगता है
    m=re.fullmatch(r'p-(\d+)\.jpg',f)
    if m and len(m.group(1))!=3:os.rename(os.path.join(d,'pages',f),os.path.join(d,'pages','p-%03d.jpg'%int(m.group(1))))
n=len(os.listdir(os.path.join(d,'pages')))
info=subprocess.run(['pdfinfo',a.pdf],capture_output=True,text=True).stdout
m=re.search(r'Page size:\s+([\d.]+) x ([\d.]+)',info);ratio=float(m.group(2))/float(m.group(1)) if m else 1.414
from PIL import Image
im=Image.open(os.path.join(d,'pages','p-001.jpg')).convert('RGB');im.thumbnail((500,700));im.save(os.path.join(d,'cover.jpg'),quality=80)
def ptext(i):
    t=subprocess.run(['pdftotext','-f',str(i),'-l',str(i),a.pdf,'-'],capture_output=True,text=True).stdout
    return [l.strip() for l in t.replace('\f','').split('\n') if l.strip() and not re.fullmatch(r'[०-९0-9]+',l.strip())]
res=[]
if a.docx:
    import zipfile
    x=zipfile.ZipFile(a.docx).read('word/document.xml').decode('utf8')
    paras=[html.unescape(''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>',p.group()))).strip() for p in re.finditer(r'<w:p[ >].*?</w:p>',x,flags=re.S)]
    paras=[p for p in paras if p]
    norm=lambda s:re.sub(r'[\s\u200b-\u200d\ufeff]','',s)
    stream='';offs=[]
    for i in range(1,n+1):
        offs.append(len(stream));stream+=norm(''.join(ptext(i)))
    out=[[] for _ in range(n)];ptr=0
    for pi,p in enumerate(paras):
        cur=None;pieces=[]
        for s in [s for s in re.split(r'(?<=[।॥?!])\s+',p) if s.strip()]:
            key=norm(s)[:16];pos=stream.find(key,ptr) if len(key)>=5 else -1
            if pos<0 or pos-ptr>3000:pg=cur or max(1,bisect.bisect_right(offs,ptr))
            else:ptr=pos+len(key);pg=bisect.bisect_right(offs,pos)
            pieces.append((pg,s));cur=pg
        for pg,s in pieces:
            L=out[pg-1]
            if L and L[-1][0]==pi:L[-1][1]+=' '+s
            else:L.append([pi,s])
    res=[[b for _,b in L] for L in out]
else:
    for i in range(1,n+1):
        paras=[];cur=[]
        for l in ptext(i):cur.append(l)
        res.append([' '.join(cur)] if cur else [])
json.dump(res,open(os.path.join(d,'pages.json'),'w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
bj=os.path.join(root,'books.json');L=json.load(open(bj,encoding='utf8')) if os.path.exists(bj) else []
L=[b for b in L if b['slug']!=a.slug]+[{"slug":a.slug,"title":a.title,"subtitle":a.subtitle,"pages":n,"ratio":round(ratio,4)}]
json.dump(L,open(bj,'w',encoding='utf8'),ensure_ascii=False,indent=1)
print('जुड़ गई:',a.slug,n,'पन्ने। अब git add -A; git commit; git push करें।')
