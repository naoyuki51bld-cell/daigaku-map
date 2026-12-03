"""parsed/*.json + 手作業データ → app/data/univ_data.js"""
import json, glob, re, math, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from norm import nf, nd

S = '/tmp/claude-0/s/240045604526/scratchpad'
APP = sys.argv[1] if len(sys.argv) > 1 else '/home/user/univ-map'
TOOLS = f'{S}/tools'

ORIGIN = dict(name='山梨県立都留高等学校', address='山梨県大月市大月2-11-20', lat=35.609463, lng=138.938751,
              station='JR大月駅')
CHECKED = '2026-12-03'

travel = json.load(open(f'{TOOLS}/travel.json'))
blurb = json.load(open(f'{TOOLS}/blurb.json'))
adm = json.load(open(f'{TOOLS}/adm.json'))
resurl = json.load(open(f'{TOOLS}/resurl.json'))

FIELDS = [
    ('文学・人文', r'人文|文学|国文|英文|日本文化|歴史|哲学|言語文化|国語国文|文化情報|^文$'),
    ('外国語・国際', r'外国語|国際|グローバル|英語|英米|ヨーロ|中国|ドイツ|フランス|スペイン|ポルトガル|ロシア|アジア|アメリカ|アフリカ|比較文化|日本語'),
    ('法学・政治', r'^法|法律|(?<!療)法学|経法|政治|政策'),
    ('経済・経営・商', r'経済|経営|^商|国際商|マネジメント|金融|流通|地域経営'),
    ('社会学・心理・福祉', r'社会|福祉|観光|心理|共生|コミュニティ|ツーリズム|人間生活|人間発達'),
    ('教育・保育', r'教育|教員|学校|保育|幼児|こども|子ども|子ども学|初等|義務|養護|教科|小学|中学|特別支援|人間形成'),
    ('理学', r'^理$|理学$|理－|数学|数理|物理|化学|生物|地球|天文|生命理|生命科学|創造理学|^理Ａ|^理Ｂ'),
    ('工学', r'工学|工$|工－|機械|電気|電子|建築|土木|材料|マテリアル|ロボット|エネルギー|航空|繊維|メカトロ|都市基盤|システム工|^工|技術'),
    ('情報・データサイエンス', r'情報|データ|コンピュータ|ＩＣＴ|知能|ＤＳ'),
    ('農学・獣医・水産', r'農|獣医|生物生産|森林|海洋生物|食品生産|水産|食料|資源生物|生物資源|山岳|生産環境|応用生命|応用生物|ワイン'),
    ('医学', r'^医$|^医（|^医学|^医Ａ|^医Ｂ|医\(|理科三類'),
    ('歯学', r'^歯'),
    ('薬学', r'薬'),
    ('看護', r'看護'),
    ('医療技術・リハビリ', r'理学療法|作業療法|検査|放射線|リハ|口腔|健康総合'),
    ('栄養・食・生活', r'栄養|食物|食品|食健康|生活|家政|家庭|地域食'),
    ('芸術・デザイン', r'芸術|美術|音楽|デザイン|日本画|油画|彫刻|工芸|声楽|器楽|作曲|映像|舞踊|インダストリアルアート|楽理|指揮|邦楽|陶磁|先端芸術'),
    ('体育・スポーツ', r'体育|スポーツ|野外教育|身体'),
    ('環境', r'環境'),
    ('海洋', r'海洋|海事'),
    ('総合・教養・学際', r'教養|総合|学際|共創|サステナブル|創造|融合|文科|理科[一二]類|先鋭'),
]
FIELD_NAMES = [f[0] for f in FIELDS]


E, S_, J, K, L_, B, H, I, N, A, G = '工学', '理学', '文学・人文', '経済・経営・商', '法学・政治', '外国語・国際', '社会学・心理・福祉', '情報・データサイエンス', '農学・獣医・水産', '芸術・デザイン', '総合・教養・学際'
FACMAP = {
    '工': [E], '理': [S_], '理工': [S_, E], '農': [N], '教育': ['教育・保育'], '経済': [K], '経営': [K], '商': [K],
    '国際商': [K, B], '法': [L_], '経法': [L_, K], '文': [J], '人文': [J], '薬': ['薬学'], '歯': ['歯学'],
    '情報': [I], '情報理工': [I, E], '情報科': [I], '外国語': [B], '美術': [A], '音楽': [A], '芸術工': [A, E],
    '繊維': [E], '物質理工': [S_, E], '生命理工': [S_, E], '環境・社会理工': [E], '都市科': [E, H],
    'システムデザイン': [E], '海洋工': [E, '海洋'], '海洋生命科': [N, '海洋'], '海洋資源環境': ['海洋', '環境'],
    '国際関係': [B], '国際政策': [L_, B], '国際社会': [B], '国際日本': [B, J], '国際教養': [B, G],
    'データサイエンス': [I], 'ソーシャル・データサイエンス': [I], '食品栄養科': ['栄養・食・生活'], 'デザイン': [A],
    '文化政策': [J, L_], '教養': [G], '人間福祉': [H], '社会福祉': [H], '地域経営': [K], '共創情報科': [I],
    'グローバルマネジメント': [K, B], '看護': ['看護'], '社会': [H], '経営情報': [K, I], '経済経営': [K],
    '共創工': [E], '生活科': ['栄養・食・生活'], '都市環境': ['環境'], '日本文化': [J], '言語文化': [J, B],
    '教育福祉': ['教育・保育', H], '文教育': [], '生命環境': [], '生産環境経営': [N], 'グローバル共創科': [G],
    'サステナブル社会協創': [G], '文科一類': [L_, G], '文科二類': [K, G], '文科三類': [J, G],
    '理科一類': [S_, E, G], '理科二類': [S_, N, '薬学', G], '理科三類': ['医学', G],
}


def fields_of(fac, dep):
    out = []
    t_dep = nd(dep)
    t_fac = nf(fac)
    for name, rx in FIELDS:
        if re.search(rx, t_dep) or (not t_dep or t_dep == t_fac) and re.search(rx, t_fac):
            out.append(name)
    if not out:
        for name, rx in FIELDS:
            if re.search(rx, t_fac):
                out.append(name)
    # 医学部の看護/保健は「医学」にしない
    for x in FACMAP.get(t_fac, []):
        if x not in out:
            out.append(x)
    if '医学' in out and re.search(r'看護|保健|検査|療法|放射線', t_dep):
        out.remove('医学')
    if not out:
        out = ['総合・教養・学際']
    return out


def hav(a, b, c, d):
    R = 6371
    p1, p2 = math.radians(a), math.radians(c)
    dp = p2 - p1
    dl = math.radians(d - b)
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))


def split_label(label):
    """'人文社会、法、理（数学、情報科学を除く）' → [(short, note)]"""
    out, depth, cur = [], 0, ''
    for ch in label:
        if ch in '（(':
            depth += 1
        elif ch in '）)':
            depth -= 1
        if ch == '、' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    if cur:
        out.append(cur)
    res = []
    for x in out:
        x = x.strip()
        m = re.match(r'^(（[^）]*）)?([^（(]*)(.*)$', x)
        pre, name, note = m.group(1) or '', m.group(2).strip(), (m.group(3) or '').strip()
        res.append((name, (pre + note).strip()))
    return res


def kei(code, p=''):
    return f'https://search.keinet.ne.jp/{code}/{p}'.rstrip('/')


def build_one(d):
    code = d['code']
    facs = []
    for f in d['faculties']:
        short = nf(f['name'])
        deps = []
        for dep in f['departments']:
            deps.append(dict(name=dep['name'], capacity=dep['capacity'], fields=fields_of(f['name'], dep['name'])))
        allf = []
        for dep in deps:
            for x in dep['fields']:
                if x not in allf:
                    allf.append(x)
        if not allf:
            allf = fields_of(f['name'], '')
        desc = ''
        for k, v in d['facultyDesc'].items():
            if nf(k) == short or nf(k).startswith(short) or short.startswith(nf(k)):
                desc = v
                break
        facs.append(dict(name=f['name'], key=short, departments=deps, fields=allf, desc=desc, campuses=[]))
    # campuses
    camps = []
    claimed = set()
    for i, c in enumerate(d['campuses']):
        cid = f'{code}-{i}'
        g = c.get('geo') or {}
        lab = c['facultyLabel']
        facnotes = []
        if lab:
            for name, note in split_label(lab):
                if name.startswith('全学部'):
                    for f in facs:
                        facnotes.append((f['key'], note))
                    continue
                k = nf(name)
                for f in facs:
                    if f['key'] == k or f['key'].startswith(k) or (k and k in f['key']):
                        facnotes.append((f['key'], note))
                        break
                else:
                    facnotes.append((k, note))
        t = travel.get(f"{code}|{c['name']}")
        dist = hav(ORIGIN['lat'], ORIGIN['lng'], g['lat'], g['lng']) if g else None
        camps.append(dict(id=cid, name=c['name'] if c['name'] != 'キャンパス' else 'キャンパス', label=lab,
                          address=c['address'], access=c['access'], lat=g.get('lat'), lng=g.get('lng'),
                          distKm=round(dist, 1) if dist else None, travelMin=t[0] if t else None,
                          route=t[1] if t else '', fac=facnotes))
        for k, _ in facnotes:
            claimed.add(k)
    # unlabeled campuses get remaining (or all if single)
    for c in camps:
        if not c['label']:
            rest = [f['key'] for f in facs if f['key'] not in claimed] if len(camps) > 1 else [f['key'] for f in facs]
            c['fac'] = [(k, '') for k in rest]
    for c in camps:
        for k, note in c['fac']:
            for f in facs:
                if f['key'] == k:
                    f['campuses'].append(c['id'])
    # general (2027 subjects)
    gen = []
    for g in d['general']:
        gen.append(dict(fac=g['faculty'], key=nf(g['faculty']), dep=g['department'], method=g['method'],
                        cap=g['capacity'], tests=g['tests'], notes=g.get('notes', []),
                        fields=fields_of(g['faculty'], g['department'])))
    # results: latest year only
    yrs = [r['year'] for r in d['generalResults'] if r['year']]
    gy = max(yrs) if yrs else None
    gres = []
    for r in d['generalResults']:
        if r['year'] != gy:
            continue
        dep, meth = r['label'].rsplit('／', 1) if '／' in r['label'] else (r['label'], '')
        if not meth and re.fullmatch(r'(前期|中期|後期|一般)[^／]*', dep):
            dep, meth = '', dep
        gres.append(dict(key=nf(r['faculty']), fac=r['faculty'], dep=dep, method=meth, app=r['applicants'],
                         exam=r['examinees'], pass_=r['passed'], ratio=r['ratio'], extra=r['extra']))
    # attach ratio to general entries
    for g in gen:
        for r in gres:
            if r['key'] == g['key'] and r['method'] == g['method'] and (nd(r['dep']) == nd(g['dep']) or (not r['dep'] and (not g['dep'] or nd(g['dep']) in ('', '学科')))):
                g['res'] = dict(app=r['app'], exam=r['exam'], pass_=r['pass_'], ratio=r['ratio'])
                break
    ry = [r['year'] for r in d['recResults'] if r['year']]
    rres = []
    for r in d['recResults']:
        rres.append(dict(kind=r['kind'], key=nf(r['faculty']), fac=r['faculty'], label=r['label'], cap=r['capacity'],
                         app=r['applicants'], exam=r['examinees'], pass_=r['passed'],
                         ratio=round(r['examinees'] / r['passed'], 1) if r['examinees'] and r['passed'] else None))
    rec = []
    for r in d['recommend']:
        rec.append(dict(kind=r['kind'], fac=r['faculty'], key=nf(r['faculty']), dep=r['department'], name=r['name'],
                        sub=r['sub'], cap=r['capacity'], req=r['requirements'], notes=r['notes'], docs=r['docs'],
                        schedule=r['schedule'], stages=r['stages'], fields=fields_of(r['faculty'], r['department'])))
    kinds = sorted({g['method'] for g in gen})
    # campus fields
    for c in camps:
        fs = []
        for k, _ in c['fac']:
            for f in facs:
                if f['key'] == k:
                    fs += [x for x in f['fields'] if x not in fs]
        c['fields'] = fs
    return dict(code=code, name=d['name'], type=d['type'], pref=d['pref'], hp=d['hp'],
                admissionUrl=adm.get(code), resultUrl=resurl.get(code), blurb=blurb.get(code, ''),
                subjectYear=d['subjectYear'], resultYear=gy, recResultYear=ry[0] if ry else None,
                keinet=dict(top=kei(code), dept=kei(code, 'outline/department'), campus=kei(code, 'outline/campus'),
                            subject=kei(code, 'general/exam_subject'), result=kei(code, 'general/exam_result'),
                            rec=kei(code, 'recommend/exam_rec'), ao=kei(code, 'recommend/exam_ao'),
                            recResult=kei(code, 'recommend/exam_result')),
                campuses=camps, faculties=facs, general=gen, generalResults=gres, recommend=rec, recResults=rres,
                methods=kinds)


def main():
    files = sorted(glob.glob(f'{S}/parsed/*.json'))
    L = json.load(open(f'{S}/raw/univ_list.json'))
    order = {u['code']: i for i, u in enumerate(L)}
    univs = []
    for f in files:
        d = json.load(open(f))
        univs.append(build_one(d))
    univs.sort(key=lambda u: order.get(u['code'], 999))
    data = dict(origin=ORIGIN, checked=CHECKED, fields=FIELD_NAMES,
                prefs=['山梨', '長野', '静岡', '愛知', '東京', '埼玉', '神奈川'], univs=univs)
    os.makedirs(f'{APP}/data', exist_ok=True)
    with open(f'{APP}/data/univ_data.js', 'w', encoding='utf-8') as w:
        w.write('// 自動生成ファイル（tools/build.py）。直接編集しないでください。\n')
        w.write('window.UNIV_DATA = ')
        json.dump(data, w, ensure_ascii=False, separators=(',', ':'))
        w.write(';\n')
    print('univs', len(univs), 'campuses', sum(len(u['campuses']) for u in univs),
          'size', os.path.getsize(f'{APP}/data/univ_data.js'))
    miss = [(u['name'], c['name']) for u in univs for c in u['campuses'] if c['travelMin'] is None or c['lat'] is None]
    print('missing travel/geo', miss)
    nofield = [(u['name'], f['name']) for u in univs for f in u['faculties'] if not f['fields']]
    print('faculty without fields', nofield)
    nocamp = [(u['name'], f['name']) for u in univs for f in u['faculties'] if not f['campuses']]
    print('faculty without campus', nocamp)


if __name__ == '__main__':
    main()
