import re
def nf(s):
    s=re.sub(r'（[^）]*）|\([^)]*\)','',s or '').strip()
    s=re.sub(r'\s*(新|改|名)$','',s)
    s=re.sub(r'(学部|学域|学環|学群|学院)$','',s)
    s=re.sub(r'科学$','科',s)
    return s
def nd(s):
    s=re.sub(r'\s*(新|改|名)$','',(s or '').strip())
    s=re.sub(r'(学科|課程|専攻|コース|学系|系)$','',s)
    return s.replace(' ','')
