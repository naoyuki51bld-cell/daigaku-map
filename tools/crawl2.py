import json,subprocess,re,html,sys
from urllib.parse import urljoin,urlparse
pat=r'入試結果|入試状況|選抜状況|入試統計|実施状況|入試データ|選抜結果|選抜の状況|志願者数|入試情報公開|統計'
def get(url):
    r=subprocess.run(['curl','-sL','--max-time','20','-A','Mozilla/5.0 (Windows NT 10.0)','-w','\n@@%{http_code} %{url_effective}',url],capture_output=True)
    s=r.stdout.decode('utf-8','ignore'); st=s.rsplit('@@',1)[-1]; return s,st.split(' ',1)[-1]
def links(s,base):
    for m in re.finditer(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>',s,re.S|re.I):
        t=re.sub(r'<[^>]+>','',m.group(2)); t=re.sub(r'\s+',' ',html.unescape(t)).strip()
        yield t,urljoin(base,html.unescape(m.group(1)))
for start in sys.argv[1:]:
    s,base=get(start); host=urlparse(base).netloc
    found=[(t,h) for t,h in links(s,base) if re.search(pat,t) and len(t)<70]
    # second level: links with 入試/学部/一般/学生募集 in text on same host
    sub=[h for t,h in links(s,base) if urlparse(h).netloc==host and re.search(r'入試|学部|学生募集|一般|選抜|受験',t) and not h.endswith('.pdf')][:25]
    for h in dict.fromkeys(sub):
        s2,b2=get(h)
        found+= [(t,x) for t,x in links(s2,b2) if re.search(pat,t) and len(t)<70]
    print('##',start)
    for t,h in list(dict.fromkeys(found))[:15]: print('   ',t,'|',h)
