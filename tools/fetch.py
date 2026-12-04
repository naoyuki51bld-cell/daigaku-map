import json,subprocess,os,sys,time
R='/tmp/claude-0/s/240045604526/scratchpad/raw'
L=json.load(open(f'{R}/univ_list.json'))
if os.environ.get('REV'): L=L[::-1]
types=sys.argv[1].split(',')
pages=['','outline/campus','outline/department','general/exam_subject','general/exam_result','recommend/exam_rec','recommend/exam_ao','recommend/exam_result','general/border_rate','outline/expense','general/schedule']
os.makedirs(f'{R}/k',exist_ok=True)
for u in L:
    if u['type'] not in types: continue
    for p in pages:
        f=f"{R}/k/{u['code']}_{(p or 'top').replace('/','_')}.html"
        if os.path.exists(f) and os.path.getsize(f)>20000: continue
        for a in range(4):
            r=subprocess.run(['curl','-s','-A','Mozilla/5.0','-o',f,'-w','%{http_code}',f"https://search.keinet.ne.jp/{u['code']}/{p}"],capture_output=True,text=True)
            if r.stdout=='200': break
            time.sleep(3*(a+1))
        time.sleep(0.5)
    print(u['code'],u['name'],flush=True)
