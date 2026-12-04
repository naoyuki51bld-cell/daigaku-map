import json,glob,subprocess,urllib.parse,time,unicodedata,os
cache_f='geo_cache.json'
cache=json.load(open(cache_f)) if os.path.exists(cache_f) else {}
def geo(addr):
    a=unicodedata.normalize('NFKC',addr).replace('番地','').replace('－','-')
    import re
    a=re.sub(r'\s*※.*$','',a)
    a=re.split(r'[／、,]',a)[0]
    a=re.sub(r'^\s*[\(（][^\)）]*[\)）]\s*','',a).strip()
    if a in cache: return cache[a]
    r=subprocess.run(['curl','-s','https://msearch.gsi.go.jp/address-search/AddressSearch?q='+urllib.parse.quote(a)],capture_output=True,text=True)
    try: j=json.loads(r.stdout)
    except Exception: j=[]
    res=None
    if j:
        lng,lat=j[0]['geometry']['coordinates']; res=dict(lat=lat,lng=lng,matched=j[0]['properties']['title'])
    cache[a]=res; time.sleep(0.3)
    if res is None and '丁目' in a:
        return geo(a.replace('丁目',''))
    return res
if __name__=='__main__':
    import sys
    for f in sorted(glob.glob('parsed/*.json')):
        d=json.load(open(f))
        for c in d['campuses']:
            g=geo(c['address']); c['geo']=g
            print(d['name'],c['name'],c['address'],'->',g)
        json.dump(d,open(f,'w'),ensure_ascii=False,indent=1)
    json.dump(cache,open(cache_f,'w'),ensure_ascii=False,indent=1)
    print('TSURU HS',geo('山梨県都留市上谷5-7-1'))
