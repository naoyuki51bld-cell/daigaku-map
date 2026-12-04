"""parsed/*.json + 手作業データ → app/data/univ_data.js"""
import json, glob, re, math, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from norm import nf, nd
from travel_model import est as est_travel
from bs4 import BeautifulSoup

S = '/tmp/claude-0/s/240045604526/scratchpad'
APP = sys.argv[1] if len(sys.argv) > 1 else '/home/user/univ-map'
TOOLS = f'{S}/tools'

ORIGIN = dict(name='山梨県立都留高等学校', address='山梨県大月市大月2-11-20', lat=35.609463, lng=138.938751,
              station='JR大月駅')
PREF_ALL = ['北海道', '青森', '岩手', '宮城', '秋田', '山形', '福島', '茨城', '栃木', '群馬', '埼玉', '千葉', '東京', '神奈川', '新潟', '富山', '石川', '福井', '山梨', '長野', '岐阜', '静岡', '愛知', '三重', '滋賀', '京都', '大阪', '兵庫', '奈良', '和歌山', '鳥取', '島根', '岡山', '広島', '山口', '徳島', '香川', '愛媛', '高知', '福岡', '佐賀', '長崎', '熊本', '大分', '宮崎', '鹿児島', '沖縄']
REGIONS = [['北海道', ['北海道']], ['東北', ['青森', '岩手', '宮城', '秋田', '山形', '福島']],
           ['関東', ['茨城', '栃木', '群馬', '埼玉', '千葉', '東京', '神奈川']],
           ['中部', ['新潟', '富山', '石川', '福井', '山梨', '長野', '岐阜', '静岡', '愛知']],
           ['近畿', ['三重', '滋賀', '京都', '大阪', '兵庫', '奈良', '和歌山']],
           ['中国', ['鳥取', '島根', '岡山', '広島', '山口']], ['四国', ['徳島', '香川', '愛媛', '高知']],
           ['九州・沖縄', ['福岡', '佐賀', '長崎', '熊本', '大分', '宮崎', '鹿児島', '沖縄']]]
CHECKED = '2026-12-04'

travel = json.load(open(f'{TOOLS}/travel.json'))
blurb = json.load(open(f'{TOOLS}/blurb.json'))
adm = json.load(open(f'{TOOLS}/adm.json'))
resurl = json.load(open(f'{TOOLS}/resurl.json'))

FIELDS = [
    ('文学・人文', r'日本文|地域文化|文化創造|京都文化|^文化$|食文化|仏教|神道|^神$|禅|^宗$|宗教|哲|^史$|文化史|地理|文芸|表現文化|人間文化|総合文化|文化構想|児童文化|人文|文学|国文|英文|日本文化|歴史|哲学|言語文化|国語国文|文化情報|^文$'),
    ('外国語・国際', r'ランゲージ|世界教養|異文化|韓国|外国語|国際|グローバル|英語|英米|ヨーロ|中国|ドイツ|フランス|スペイン|ポルトガル|ロシア|アジア|アメリカ|アフリカ|比較文化|日本語'),
    ('法学・政治', r'公共|公益|政経|知的財産|現代法|^法|法律|(?<!療)法学|経法|政治|政策'),
    ('経済・経営・商', r'政経|不動産|事業|サービス創造|キャリア創造|ライフプランニング|総合管理|ビジネス|アントレプレナー|経済|経営|^商|国際商|マネジメント|金融|流通|地域経営'),
    ('社会学・心理・福祉', r'障害科学|シティライフ|地域づくり|人間科学|人間関係|メディア|マスコミ|コミュニケーション|危機管理|ウェルビーイング|モチベーション|地域創生|地域創造|社会|福祉|観光|心理|共生|コミュニティ|ツーリズム|人間生活|人間発達'),
    ('教育・保育', r'障害科学|児童|教育|教員|学校|保育|幼児|こども|子ども|子ども学|初等|義務|養護|教科|小学|中学|特別支援|人間形成'),
    ('理学', r'恐竜|地質|自然科学|^自然$|バイオ|生命医科|生命機能|^理$|理学$|理－|数学|数理|物理|化学|生物|地球|天文|生命理|生命科学|創造理学|^理Ａ|^理Ｂ'),
    ('工学', r'生産システム|半導体|スマート創成|医工|工学|工$|工－|機械|電気|電子|建築|土木|材料|マテリアル|ロボット|エネルギー|航空|繊維|メカトロ|都市基盤|システム工|^工|技術'),
    ('情報・データサイエンス', r'デジタル|情報|データ|コンピュータ|ＩＣＴ|知能|ＤＳ'),
    ('農学・獣医・水産', r'畜産|園芸|植物|農|獣医|生物生産|森林|海洋生物|食品生産|水産|食料|資源生物|生物資源|山岳|生産環境|応用生命|応用生物|ワイン'),
    ('医学', r'^医$|^医（|^医学|^医Ａ|^医Ｂ|医\(|理科三類'),
    ('歯学', r'生命歯|^歯'),
    ('薬学', r'薬'),
    ('看護', r'看護'),
    ('医療技術・リハビリ', r'視機能|視覚|産業衛生|鍼灸|柔道整復|整復|言語聴覚|救急|歯科衛生|視能|臨床工|理学療法|作業療法|検査|放射線|リハ|口腔|健康総合'),
    ('栄養・食・生活', r'食創造|化粧|美容|食科学|フード|服飾|ファッション|ビューティ|栄養|食物|食品|食健康|生活|家政|家庭|地域食'),
    ('芸術・デザイン', r'マンガ|創作表現|造形|写真|アニメ|映画|油絵|グラフィック|コンテンツ|クリエイティブ|メディア表現|芸術|美術|音楽|デザイン|日本画|油画|彫刻|工芸|声楽|器楽|作曲|映像|舞踊|インダストリアルアート|楽理|指揮|邦楽|陶磁|先端芸術'),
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


def loose(s):
    s = re.sub(r'\s', '', s or '')
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r'(学科|課程|専攻|コース|学系|科|学)$', '', s)
    return s


def bmeth(m):
    mm = re.match(r'^［共テ］(.+)$', m)
    if mm:
        return mm.group(1) if re.search(r'共テ|共通テ', mm.group(1)) else mm.group(1) + '－共テ'
    return m


def mcat_of(m):
    return '共テ' if re.search(r'共テ|共通テ', m) else '一般'


def clean_b(v):
    v = (v or '').strip()
    return '' if v in ('-', '－', '') else v


def hs_range(vals):
    nums = [float(v) for v in vals if re.fullmatch(r'\d+(\.\d+)?', v or '')]
    bf = any(v == 'BF' for v in vals)
    if not nums and not bf:
        return None
    return dict(min=min(nums) if nums else None, max=max(nums) if nums else None, bf=bf)


def rate_range(vals):
    nums = [int(v.rstrip('％%')) for v in vals if re.fullmatch(r'\d+[％%]', v or '')]
    return [min(nums), max(nums)] if nums else None


def history(code):
    try:
        s = BeautifulSoup(open(f'{S}/raw/k/{code}_top.html', encoding='utf-8').read(), 'lxml')
    except Exception:
        return ''
    t = (s.find('main') or s.body).get_text('\n', strip=True).split('\n')
    if '沿革' in t:
        i = len(t) - 1 - t[::-1].index('沿革')
        if i + 2 < len(t) and re.match(r'\d{4}年', t[i + 1]):
            return t[i + 1][:4]
    return ''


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
                if re.fullmatch(r'[０-９\d・～〜、]+年(次|生)?(以降)?', name) or not name:
                    for f in facs:
                        if (f['key'], note or name) not in facnotes:
                            facnotes.append((f['key'], (note + ' ' + name).strip()))
                    continue
                k = nf(name)
                tgt = next((f for f in facs if f['key'] == k), None) or \
                    next((f for f in facs if k and f['key'].startswith(k)), None) or \
                    next((f for f in facs if k and k in f['key']), None)
                facnotes.append((tgt['key'] if tgt else k, note))
        t = travel.get(f"{code}|{c['name']}")
        dist = hav(ORIGIN['lat'], ORIGIN['lng'], g['lat'], g['lng']) if g else None
        estd = False
        outside = not re.match(r'^(' + '|'.join(PREF_ALL) + ')', re.sub(r'^\s*[（(][^）)]*[）)]\s*', '', (g or {}).get('matched') or c['address'] or ''))
        if outside:
            t = None
        elif not t and g:
            m_, hub, dk, route = est_travel(g['lat'], g['lng'])
            if hub == '大月' or dk < 1.5:
                t = [m_, f"{route}（駅から約{max(1, round(dk))}km）" if hub != '大月' else f"大月駅から約{max(1, round(dk))}km"]
            else:
                t = [m_, f"{route} → 大学（直線で約{round(dk)}km）"]
            estd = True
        camps.append(dict(id=cid, name=c['name'] if c['name'] != 'キャンパス' else 'キャンパス', label=lab,
                          address=c['address'], access=c['access'], lat=g.get('lat'), lng=g.get('lng'),
                          distKm=round(dist, 1) if dist else None, travelMin=t[0] if t else None,
                          route=t[1] if t else '', est=estd, outside=outside, fac=facnotes))
        for k, _ in facnotes:
            claimed.add(k)
    # unlabeled campuses get remaining (or all if single)
    for c in camps:
        if not c['label']:
            rest = [f['key'] for f in facs if f['key'] not in claimed] if len(camps) > 1 else [f['key'] for f in facs]
            c['fac'] = [(k, '') for k in rest]
    for c in camps:
        dd = {}
        for k, note in c['fac']:
            if k in dd:
                if note and note not in dd[k]:
                    dd[k] = (dd[k] + '／' + note).strip('／')
            else:
                dd[k] = note
        c['fac'] = [[k, v] for k, v in dd.items()]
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
        mb = re.match(r'^［([^］]+)］(.*)$', r['label'])
        if mb:
            rest, br = mb.group(2), mb.group(1)
            if '／' in rest:
                dep, mm = rest.rsplit('／', 1)
                meth = mm + '－共テ' if br == '共テ' and not re.search(r'共テ|共通テ', mm) else mm
            else:
                dep, meth = rest, br
        else:
            dep, meth = r['label'].rsplit('／', 1) if '／' in r['label'] else (r['label'], '')
        if not meth and re.fullmatch(r'(前期|中期|後期|一般)[^／]*', dep):
            dep, meth = '', dep
        gres.append(dict(key=nf(r['faculty']), fac=r['faculty'], dep=dep, method=meth, app=r['applicants'],
                         exam=r['examinees'], pass_=r['passed'], ratio=r['ratio'], extra=r['extra']))
    # attach ratio to general entries
    def depeq(a, b):
        return loose(a) == loose(b) or (not a and (not b or nd(b) in ('', '学科')))
    for g in gen:
        for r in gres:
            if r['key'] == g['key'] and r['method'] == g['method'] and depeq(r['dep'], g['dep']):
                g['res'] = dict(app=r['app'], exam=r['exam'], pass_=r['pass_'], ratio=r['ratio'])
                break
        else:
            cat = mcat_of(g['method'])
            for r in gres:
                if r['key'] == g['key'] and r['method'] == cat and depeq(r['dep'], g['dep']):
                    g['res'] = dict(app=r['app'], exam=r['exam'], pass_=r['pass_'], ratio=r['ratio'], agg=cat)
                    break
    # 入試日程（私立は Kei-Net の入試日程ページ。国公立は掲載前のため空）
    sc = d.get('schedule') or {}
    sched = []
    for it in sc.get('items', []):
        deps = [x.strip() for x in re.split(r'[、，,]', it['deps']) if x.strip()]
        sched.append(dict(it, key=nf(it['fac']), depList=deps))
    def sched_match(m, g):
        core = re.sub(r'^［[^］]+］', '', m)
        if m.startswith('［一般］') or not m.startswith('［'):
            if core == g['method']:
                return True
        if m.startswith('［共テ］'):
            if bmeth(m) == g['method'] or (core == g['method'] and re.search(r'共テ|共通テ', g['method'])):
                return True
            if g['method'] in ('共通テスト', '共テ', '共通テスト利用'):
                return True
        return False
    def sched_prefix(m, g):
        core = re.sub(r'^［[^］]+］', '', m)
        kt = m.startswith('［共テ］')
        gm = g['method']
        gkt = bool(re.search(r'共テ|共通テ', gm))
        base = re.sub(r'－?共テ$', '', gm)
        if kt != gkt:
            return False
        if gm == '一般' and not kt:
            return True
        return bool(base) and core.startswith(base)
    for g in gen:
        hits = []
        cands = [it for it in sched if it['key'] == g['key'] and sched_match(it['method'], g)] or \
            [it for it in sched if it['key'] == g['key'] and sched_prefix(it['method'], g)]
        for it in cands:
            if False:
                continue
            if not it['depList'] or not g['dep'] or any(loose(x) == loose(g['dep']) for x in it['depList']):
                hits.append(dict(method=it['method'], deadline=it['deadline'], exam=it['exam'],
                                 announce=it['announce'], procedure=it['procedure']))
        if hits:
            uniqh = []
            for h in hits:
                if h not in uniqh:
                    uniqh.append(h)
            g['sched'] = uniqh[:6]
    # 河合塾ボーダー（方式別）を一般選抜の各行に付ける
    bd = d.get('border') or {}
    for blk in bd.get('method', []):
        k = nf(blk['fac'])
        for row in blk['rows']:
            m = bmeth(row.get('日程') or row.get('入試方式') or '')
            for g in gen:
                if g['key'] == k and g['method'] == m and loose(g['dep']) == loose(row.get('学科・専攻等', '')) and 'border' not in g:
                    g['border'] = dict(rate=clean_b(row.get('ボーダー得点率')), hs=clean_b(row.get('ボーダー偏差値')))
    # 学部別ボーダー偏差値
    fac_hs = {}
    for blk in bd.get('dept', []):
        k = nf(blk['fac'])
        rows = [dict(dep=r.get('学科・専攻等', ''), hs=clean_b(r.get('ボーダー偏差値'))) for r in blk['rows']]
        fac_hs.setdefault(k, dict(fac=blk['fac'], rows=[]))['rows'] += rows
    # 方式別の行（学部ごと）も保存
    fac_hm = {}
    for blk in bd.get('method', []):
        k = nf(blk['fac'])
        for r in blk['rows']:
            fac_hm.setdefault(k, []).append(dict(dep=r.get('学科・専攻等', ''), method=r.get('日程') or r.get('入試方式') or '',
                                                 rate=clean_b(r.get('ボーダー得点率')), hs=clean_b(r.get('ボーダー偏差値'))))
    for f in facs:
        h = fac_hs.pop(f['key'], None)
        f['hs'] = h['rows'] if h else []
        f['hsm'] = fac_hm.pop(f['key'], [])
        f['hsRange'] = hs_range([r['hs'] for r in f['hs']] + [r['hs'] for r in f['hsm']])
        f['rateRange'] = rate_range([r['rate'] for r in f['hsm']])
    extra_hs = [dict(fac=v['fac'], rows=v['rows']) for v in fac_hs.values()]
    # 学費（初年度納入金）
    ex = d.get('expense') or {}
    extra_fee = []
    for f in facs:
        f['fees'] = []
    for it in ex.get('items', []):
        k = nf(re.split(r'[（(]', it['fac'])[0])
        lab = it['fac'][len(re.split(r'[（(]', it['fac'])[0]):].strip('（）()')
        tots = []
        for kk, vv in it['raw'].items():
            mm = re.match(r'^上記合計額(?:（(.*)）)?$', kk)
            nn = re.sub(r'[^0-9]', '', vv or '')
            if mm and nn:
                tots.append([mm.group(1) or '', int(nn)])
        item = dict(label=lab, total=it['total'], totals=tots, entry=it['entry'], tuition=it['tuition'],
                    raw={kk: vv for kk, vv in it['raw'].items() if vv}, note=it['note'])
        if re.match(r'^全学', it['fac']):
            for f in facs:
                f['fees'].append(dict(item, label=lab or '全学部共通'))
            continue
        parts = split_label(it['fac']) if '、' in it['fac'] else [(re.split(r'[（(]', it['fac'])[0], lab)]
        done = False
        for name, note in parts:
            kk = nf(name)
            tgt = next((f for f in facs if f['key'] == kk), None) or \
                next((f for f in facs if kk and (f['key'].startswith(kk) or kk.startswith(f['key']))), None) or \
                next((f for f in facs if kk and len(kk) >= 2 and (kk in f['key'] or f['key'] in kk)), None)
            if tgt:
                tgt['fees'].append(dict(item, label=(note or '').strip('（）()') if len(parts) > 1 else lab))
                done = True
        if not done:
            item['fac'] = it['fac']
            extra_fee.append(item)
    for f in facs:
        tots = [t[1] for x in f['fees'] for t in x['totals']] or [x['total'] for x in f['fees'] if x['total']]
        f['feeRange'] = [min(tots), max(tots)] if tots else None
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
    mc = set()
    for g in gen:
        if d['type'] == '私立':
            mc.add('共テ利用' if mcat_of(g['method']) == '共テ' else '私立一般')
        else:
            for x in ('前期', '中期', '後期'):
                if x in g['method']:
                    mc.add(x)
    for r in rec:
        mc.add('総合型' if r['kind'] == '総合型選抜' else '学校推薦型')
    for r in rres:
        mc.add('総合型' if r['kind'] == '総合型選抜' else '学校推薦型')
    # 学部の正式名
    full = {}
    for g in gen + rec:
        if g['key'] and g['key'] not in full:
            full[g['key']] = g['fac'].replace('（昼間）学部', '学部（昼間）').replace('（夜間主）学部', '学部（夜間主）')
    for f in facs:
        f['full'] = full.get(f['key']) or (f['name'] if re.search(r'(学部|学域|学環|学群|学院|）)$', f['name']) else re.sub(r'\s*(新|改|名)$', '', f['name']) + '学部')
    bl = blurb.get(code, '')
    auto = False
    if not bl:
        auto = True
        y = history(code)
        names = [re.sub(r'\s*(新|改|名)$', '', f['full']) for f in facs]
        bl = (f"{y}年開学。" if y else '') + (f"{'・'.join(names)}の{len(names)}学部" if len(names) <= 6 else f"{'・'.join(names[:6])}など{len(names)}学部") + \
             f"（入学定員 計{sum((dep['capacity'] or 0) for f in facs for dep in f['departments']):,}人）。" if names else ''
    # campus fields
    for c in camps:
        fs = []
        for k, _ in c['fac']:
            for f in facs:
                if f['key'] == k:
                    fs += [x for x in f['fields'] if x not in fs]
        c['fields'] = fs
    return dict(code=code, name=d['name'], type=d['type'], pref=d['pref'], hp=d['hp'],
                admissionUrl=adm.get(code), resultUrl=resurl.get(code), blurb=bl, blurbAuto=auto,
                mcat=sorted(mc), borderYear=(bd.get('year') or ''), borderSummary=(bd.get('summary') or ''),
                feeYear=(ex.get('year') or ''), extraHs=extra_hs, extraFee=extra_fee,
                subjectYear=d['subjectYear'], resultYear=gy, recResultYear=ry[0] if ry else None,
                keinet=dict(top=kei(code), dept=kei(code, 'outline/department'), campus=kei(code, 'outline/campus'),
                            subject=kei(code, 'general/exam_subject'), result=kei(code, 'general/exam_result'),
                            rec=kei(code, 'recommend/exam_rec'), ao=kei(code, 'recommend/exam_ao'),
                            recResult=kei(code, 'recommend/exam_result'), border=kei(code, 'general/border_rate'),
                            expense=kei(code, 'outline/expense'), schedule=kei(code, 'general/schedule')),
                campuses=camps, faculties=facs, general=gen, generalResults=gres, recommend=rec, recResults=rres,
                methods=kinds, schedule=sched, venues=sc.get('venues', []), scheduleNote=sc.get('note', ''))


def main():
    files = sorted(glob.glob(f'{S}/parsed/*.json'))
    L = json.load(open(f'{S}/raw/univ_list.json'))
    order = {u['code']: i for i, u in enumerate(L)}
    univs = []
    for f in files:
        d = json.load(open(f))
        if d['code'] not in order:
            continue
        if not d.get('faculties') and not d.get('campuses'):
            print('skip (no data)', d['code'], d['name'])
            continue
        univs.append(build_one(d))
    univs.sort(key=lambda u: order.get(u['code'], 999))
    os.makedirs(f'{APP}/data/u', exist_ok=True)
    for old in glob.glob(f'{APP}/data/u/*.js'):
        os.remove(old)
    DET = ('general', 'generalResults', 'recommend', 'recResults', 'schedule', 'venues')
    index = []
    for u in univs:
        det = {k: u[k] for k in DET}
        det['desc'] = {f['key']: f['desc'] for f in u['faculties'] if f['desc']}
        det['hsm'] = {f['key']: f['hsm'] for f in u['faculties'] if f['hsm']}
        det['hs'] = {f['key']: f['hs'] for f in u['faculties'] if f['hs']}
        det['fees'] = {f['key']: f['fees'] for f in u['faculties'] if f['fees']}
        with open(f"{APP}/data/u/{u['code']}.js", 'w', encoding='utf-8') as w:
            w.write('(window.UNIV_DETAIL=window.UNIV_DETAIL||{})["%s"]=' % u['code'])
            json.dump(det, w, ensure_ascii=False, separators=(',', ':'))
            w.write(';\n')
        x = {k: v for k, v in u.items() if k not in DET}
        x['faculties'] = [{k: v for k, v in f.items() if k not in ('desc', 'hsm', 'hs', 'fees')} for f in u['faculties']]
        for c in x['campuses']:
            c.pop('label', None)
        x['nGeneral'] = len(u['general'])
        x['nRec'] = len(u['recommend']) + len(u['recResults'])
        index.append(x)
    data = dict(origin=ORIGIN, checked=CHECKED, fields=FIELD_NAMES,
                prefs=PREF_ALL, regions=REGIONS, univs=index)
    for old in ('univ_data.js',):
        if os.path.exists(f'{APP}/data/{old}'):
            os.remove(f'{APP}/data/{old}')
    with open(f'{APP}/data/univ_index.js', 'w', encoding='utf-8') as w:
        w.write('// 自動生成ファイル（tools/build.py）。直接編集しないでください。\n')
        w.write('window.UNIV_DATA = ')
        json.dump(data, w, ensure_ascii=False, separators=(',', ':'))
        w.write(';\n')
    print('univs', len(univs), 'campuses', sum(len(u['campuses']) for u in univs),
          'index size', os.path.getsize(f'{APP}/data/univ_index.js'))
    print('outside', [(u['name'], c['name']) for u in univs for c in u['campuses'] if c['outside']])
    miss = [(u['name'], c['name']) for u in univs for c in u['campuses'] if not c['outside'] and (c['travelMin'] is None or c['lat'] is None)]
    print('missing travel/geo', len(miss), miss[:30])
    nocamp = [(u['name'], f['name']) for u in univs for f in u['faculties'] if not f['campuses']]
    print('faculty without campus', len(nocamp), nocamp[:30])
    print('faculty without hs', sum(1 for u in univs for f in u['faculties'] if not f['hsRange']),
          'without fee', sum(1 for u in univs for f in u['faculties'] if not f['feeRange']),
          'extraHs', [(u['name'], [e['fac'] for e in u['extraHs']]) for u in univs if u['extraHs']][:20],
          'extraFee', [(u['name'], [e['fac'] for e in u['extraFee']]) for u in univs if u['extraFee']][:20])
    gen = [g for u in univs for g in u['general']]
    print('schedule items', sum(len(u['schedule']) for u in univs), 'univs with schedule', sum(1 for u in univs if u['schedule']),
          'general with sched', sum(1 for g in gen if 'sched' in g))
    print('general', len(gen), 'with res', sum(1 for g in gen if 'res' in g), 'with border', sum(1 for g in gen if 'border' in g))


if __name__ == '__main__':
    main()
