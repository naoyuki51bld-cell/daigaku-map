import json,subprocess,re,html,sys
from urllib.parse import urljoin
L=json.load(open('raw/univ_list.json'))
types=sys.argv[1].split(',')
res={}
for u in L:
    if u['type'] not in types: continue
    f=f"raw/hp/{u['code']}.html"
    r=subprocess.run(['curl','-sL','--max-time','25','-A','Mozilla/5.0 (Windows NT 10.0; Win64; x64)','-o',f,'-w','%{http_code} %{url_effective}',u['hp']],capture_output=True,text=True)
    try: s=open(f,'rb').read().decode('utf-8','ignore')
    except Exception: s=''
    base=r.stdout.split(' ',1)[-1]
    links=[]
    for m in re.finditer(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>',s,re.S|re.I):
        t=re.sub(r'<[^>]+>','',m.group(2)); t=re.sub(r'\s+',' ',html.unescape(t)).strip()
        if re.search(r'入試|受験生|入学案内|アドミッション|Admission',t) and len(t)<40:
            links.append((t,urljoin(base,html.unescape(m.group(1)))))
    seen=set(); L2=[]
    for t,h in links:
        if h in seen: continue
        seen.add(h); L2.append((t,h))
    res[u['code']]=dict(name=u['name'],status=r.stdout,links=L2[:12])
    print(u['code'],u['name'],r.stdout); 
    for t,h in L2[:8]: print('   ',t,'|',h)
json.dump(res,open('raw/hp_links.json','w'),ensure_ascii=False,indent=1)
