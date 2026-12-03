import json,subprocess,re,html,sys
from urllib.parse import urljoin
A=json.load(open('tools/adm.json'))
out={}
pat=r'入試結果|入試状況|選抜状況|入試統計|実施状況|入試データ|選抜結果|入学者選抜の状況|志願者数|入試情報公開|過去の入試'
for code,url in A.items():
    if len(sys.argv)>1 and code not in sys.argv[1:]: continue
    r=subprocess.run(['curl','-sL','--max-time','25','-A','Mozilla/5.0 (Windows NT 10.0)','-w','\n@@%{http_code} %{url_effective}',url],capture_output=True)
    s=r.stdout.decode('utf-8','ignore'); st=s.rsplit('@@',1)[-1]; base=st.split(' ',1)[-1]
    c=[]
    for m in re.finditer(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>',s,re.S|re.I):
        t=re.sub(r'<[^>]+>','',m.group(2)); t=re.sub(r'\s+',' ',html.unescape(t)).strip()
        if re.search(pat,t) and len(t)<60: c.append((t,urljoin(base,html.unescape(m.group(1)))))
    c=list(dict.fromkeys(c))
    out[code]=dict(status=st,cands=c)
    print(code,st); [print('   ',t,'|',h) for t,h in c[:8]]
json.dump(out,open('raw/res_links.json','w'),ensure_ascii=False,indent=1)
