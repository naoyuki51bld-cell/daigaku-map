"""Kei-Net の保存HTMLを大学ごとのJSONへ変換する。
usage: python3 parse.py CODE [CODE...]   (all: 全て)
"""
import json, re, sys, os
from bs4 import BeautifulSoup, Tag

R = '/tmp/claude-0/s/240045604526/scratchpad/raw'
OUT = '/tmp/claude-0/s/240045604526/scratchpad/parsed'
os.makedirs(OUT, exist_ok=True)


def T(x):
    if x is None:
        return ''
    s = x.get_text(' ', strip=True) if isinstance(x, Tag) else str(x)
    s = s.replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def soup(code, page):
    f = f'{R}/k/{code}_{page}.html'
    if not os.path.exists(f):
        return None
    b = BeautifulSoup(open(f, encoding='utf-8').read(), 'lxml')
    return b.find('main') or b


def num(s):
    s = (s or '').replace(',', '').strip()
    m = re.match(r'^-?\d+(\.\d+)?$', s)
    if not m:
        return None
    return float(s) if '.' in s else int(s)


# ---------------------------------------------------------------- outline
def parse_campus(code):
    m = soup(code, 'outline_campus')
    txt = '|'.join(t for t in m.stripped_strings)
    txt = txt.split('|閉じる|')[0]
    camps = []
    # split by "|n|" index markers
    parts = re.split(r'\|(\d+)\|', '|' + txt.split('まとめました。|', 1)[1] if 'まとめました。|' in txt else txt)
    for i in range(1, len(parts), 2):
        body = parts[i + 1].split('|')
        name = body[0]
        fac = ''
        k = 1
        if len(body) > 1 and body[1].startswith('['):
            fac = body[1].strip('[]')
            k = 2
        addr = ''
        access = []
        if '所在地' in body:
            j = body.index('所在地')
            addr = body[j + 1]
        if 'アクセス' in body:
            j = body.index('アクセス')
            access = [x for x in body[j + 1:] if x and x not in ('MAP', '閉じる')]
        camps.append(dict(name=name, facultyLabel=fac, address=addr, access=access))
    return camps


def parse_department(code):
    m = soup(code, 'outline_department')
    facs = []
    tbl = None
    for t in m.find_all('table'):
        if '学科（入学定員）' in T(t) or '学科(入学定員)' in T(t):
            tbl = t
            break
    if tbl:
        for tr in tbl.find_all('tr'):
            c = tr.find_all(['th', 'td'])
            if len(c) < 2 or T(c[0]) == '学部':
                continue
            deps = []
            raw = T(c[1])
            for d in re.split(r'\s*、\s*', raw):
                mm = re.match(r'^(.*?)\s*\((\d+)\)\s*$', d.strip())
                if mm:
                    deps.append(dict(name=mm.group(1).strip(), capacity=int(mm.group(2))))
                elif d.strip():
                    deps.append(dict(name=d.strip(), capacity=None))
            facs.append(dict(name=T(c[0]), departments=deps))
    # 概要・特色
    desc = {}
    whole = '\n'.join(m.stripped_strings)
    if '概要・特色' in whole:
        seg = whole.split('概要・特色')[-1]
        seg = seg.split('入試お問い合わせ先')[0]
        lines = [l for l in seg.split('\n') if l.strip()]
        cur = None
        for l in lines:
            if l.startswith('（*以下は'):
                continue
            if re.match(r'^.{1,25}(学部|学群|学域|学類|課程|学環)$', l) and not l.startswith('■'):
                cur = l
                desc[cur] = []
            elif cur:
                desc[cur].append(l)
        desc = {k: '\n'.join(v) for k, v in desc.items()}
    return facs, desc


# ---------------------------------------------------------------- exam subject grid
def grid(table):
    rows = table.find_all('tr')
    G = []
    span = {}
    for r, tr in enumerate(rows):
        row = []
        c = 0
        cells = tr.find_all(['th', 'td'], recursive=False)
        it = iter(cells)
        while True:
            while (r, c) in span:
                row.append(span[(r, c)])
                c += 1
            try:
                cell = next(it)
            except StopIteration:
                break
            rs = int(cell.get('rowspan', 1) or 1)
            cs = int(cell.get('colspan', 1) or 1)
            info = dict(tag=cell.name, text=T(cell), mark=bool(cell.find('span', class_='ff-msp-gothic')),
                        id=id(cell), cls=' '.join(cell.get('class', [])))
            for dr in range(rs):
                for dc in range(cs):
                    if dr == 0:
                        if dc == 0:
                            row.append(info)
                        else:
                            row.append(info)
                    else:
                        span[(r + dr, c + dc)] = info
            c += cs
        while (r, c) in span:
            row.append(span[(r, c)])
            c += 1
        G.append(row)
    return G


def parse_score_table(table):
    """Return dict(total, items[{group, pts, subjects[[name,mark,pts]], count, range, note}], other, remarks)"""
    G = grid(table)
    res = dict(total=None, eng=None, items=[], other='', remarks='')
    groups = {}
    order = []
    for row in G:
        if not row:
            continue
        heads = []
        seen = set()
        for x in row:
            if x['tag'] == 'th' and x['id'] not in seen:
                heads.append(x)
                seen.add(x['id'])
        tds = []
        seen = set()
        for x in row:
            if x['tag'] == 'td' and x['id'] not in seen:
                tds.append(x)
                seen.add(x['id'])
        if not heads:
            continue
        h0 = heads[0]['text']
        if h0 == '満点':
            res['total'] = num(tds[0]['text']) if tds else None
            continue
        if h0 == '英語資格・検定試験':
            v = ' '.join(t['text'] for t in tds if t['text'])
            res['eng'] = v or None
            continue
        if h0 == '備考':
            res['remarks'] = ' '.join(t['text'] for t in tds)
            continue
        if h0 == 'その他' and len(heads) == 1:
            res['other'] = ' '.join(t['text'] for t in tds if t['text'])
            continue
        grp = heads[0]
        gkey = grp['id']
        if gkey not in groups:
            groups[gkey] = dict(group=grp['text'], pts=None, subjects=[], count=None, range='', note='')
            order.append(gkey)
        g = groups[gkey]
        name = ' '.join(h['text'] for h in heads[1:] if h['text']) or grp['text']
        markcell = next((t for t in tds if t['mark']), None)
        mark = markcell['text'] if markcell else ''
        rest = [t for t in tds if t is not markcell]
        # group pts: a td whose rowspan covers whole group -> appears in every row of group; detect by id shared w/ group
        if name.endswith('科目数') or heads[-1]['text'] == '科目数':
            g['count'] = rest[0]['text'] if rest else ''
            continue
        if '範囲' in heads[-1]['text']:
            v = rest[0]['text'] if rest else ''
            if v:
                g['range'] = (g['range'] + ' ' + heads[-1]['text'] + ':' + v).strip()
            continue
        if heads[-1]['text'] == 'その他' and len(heads) > 1:
            v = ' '.join(t['text'] for t in tds if t['text'] and t['text'] != g['pts'] and not (t is tds[-1] and len(tds) > 1))
            if v:
                g['note'] = v
            continue
        ipts = None
        if rest:
            # last td is group points if it's the rowspan one (same object across group rows)
            last = rest[-1]
            if g['pts'] is None and last['text']:
                g['pts'] = last['text']
            if len(rest) >= 2:
                ipts = rest[0]['text'] or None
        if mark:
            g['subjects'].append([name, mark, ipts])
    for k in order:
        g = groups[k]
        if g['subjects'] or g['note']:
            res['items'].append(g)
    return res


def kv_table(table):
    out = {}
    for tr in table.find_all('tr'):
        c = tr.find_all(['th', 'td'])
        for i in range(0, len(c) - 1, 2):
            if c[i].name == 'th':
                out[T(c[i])] = T(c[i + 1])
    return out


def dept_context(node):
    """walk up accordions to find faculty / department names"""
    fac = dep = ''
    for dd in node.find_parents('dd'):
        dt = dd.find_previous_sibling('dt')
        if not dt:
            continue
        cls = dt.get('class', [])
        if 'sub_area' in cls and not dep:
            dep = T(dt)
        elif 'dep_area' in cls and not fac:
            fac = T(dt)
    return fac, dep


def parse_subject(code):
    m = soup(code, 'general_exam_subject')
    out = []
    year = ''
    lab = m.find(string=re.compile(r'※\d{4}年度入試'))
    if lab:
        year = lab.strip().lstrip('※')
    for dt in m.select('dl.kn-d-list.-decoration > dt.title'):
        title = T(dt)
        mm = re.match(r'^(.*?)（募集人員：(.*?)）$', title)
        method, cap = (mm.group(1), mm.group(2)) if mm else (title, '')
        dd = dt.find_next_sibling('dd')
        fac, dep = dept_context(dt)
        rec = dict(faculty=fac, department=dep, method=method, capacity=cap, tests=[])
        for tab in dd.select('div.tabcontent'):
            name = T(tab.find('p', class_='kn-ttl'))
            tbls = tab.find_all('table', recursive=True)
            info = kv_table(tbls[0]) if tbls else {}
            score = parse_score_table(tbls[1]) if len(tbls) > 1 else None
            rec['tests'].append(dict(name=name, info=info, score=score))
        # some methods have notes outside tabs
        notes = [T(p) for p in dd.find_all('div', class_='kn-box')]
        if notes:
            rec['notes'] = notes
        out.append(rec)
    return year, out


# ---------------------------------------------------------------- results
def parse_general_result(code):
    m = soup(code, 'general_exam_result')
    out = []
    c1 = m.find(id='content1') or m
    for tb in c1.find_all('table'):
        cap = tb.find('caption')
        if not cap:
            continue
        label = T(cap)
        fac = ''
        dd = tb.find_parent('dd')
        if dd and dd.find_previous_sibling('dt'):
            fac = T(dd.find_previous_sibling('dt'))
        hdr = [T(th) for th in tb.select('thead th')]
        for tr in tb.select('tbody tr'):
            c = [T(td) for td in tr.find_all('td')]
            if not c:
                continue
            row = dict(zip(hdr, c))
            out.append(dict(faculty=fac, label=label, year=row.get('年度'), applicants=num(row.get('志願者')),
                            examinees=num(row.get('受験者')), passed=num(row.get('合格者')),
                            ratio=num(row.get('倍率')), extra=row.get('(追加)', '')))
    return out


def parse_rec_result(code):
    m = soup(code, 'recommend_exam_result')
    out = []
    for h2 in m.find_all('h2'):
        kind = T(h2)
        sec = h2.find_parent('section')
        for tb in sec.find_all('table'):
            cap = tb.find('caption')
            if not cap:
                continue
            fac = ''
            dd = tb.find_parent('dd')
            if dd and dd.find_previous_sibling('dt'):
                fac = T(dd.find_previous_sibling('dt'))
            yrs = [T(th) for th in tb.select('thead th')][1:]
            vals = {}
            for tr in tb.select('tbody tr'):
                k = T(tr.find('th'))
                vals[k] = [T(td) for td in tr.find_all('td')]
            if not yrs:
                continue
            i = 0
            out.append(dict(kind=kind, faculty=fac, label=T(cap), year=yrs[0].replace('年度', ''),
                            capacity=num((vals.get('募集人員') or [''])[i] if vals.get('募集人員') else ''),
                            applicants=num(vals['志願者'][i]) if vals.get('志願者') else None,
                            examinees=num(vals['受験者'][i]) if vals.get('受験者') and len(vals['受験者']) > i else None,
                            passed=num(vals['合格者'][i]) if vals.get('合格者') and len(vals['合格者']) > i else None))
    return out


def parse_rec(code, page, kind):
    m = soup(code, page)
    out = []
    if m is None:
        return out
    for dt in m.select('dl.kn-d-list.-decoration > dt.title'):
        title = T(dt)
        dd = dt.find_next_sibling('dd')
        fac, dep = dept_context(dt)
        mm = re.match(r'^(.*)（(\d+|若干名?|[^（）]*)）$', title)
        name, cap = (mm.group(1), mm.group(2)) if mm else (title, '')
        # inner sub-blocks (e.g. 国語教育系)
        subs = dd.select('dl.kn-d-list > dt.title')
        blocks = []
        if subs:
            for sdt in subs:
                blocks.append((T(sdt), sdt.find_next_sibling('dd')))
        else:
            blocks.append(('', dd))
        for sub, body in blocks:
            if body is None:
                continue
            r = dict(kind=kind, faculty=fac, department=dep, name=name, sub=sub, capacity=cap)
            req = {}
            for td in body.find_all('td', attrs={'data-label': True}):
                v = T(td)
                if v:
                    req[td['data-label']] = v
            r['requirements'] = req
            r['notes'] = [T(b) for b in body.find_all('div', class_='kn-box') if T(b)]
            sched = []
            stages = []
            docs = ''
            for tb in body.find_all('table'):
                cls = tb.get('class', [])
                head = T(tb.find('thead')) if tb.find('thead') else ''
                if 'table-schedule-sp' in cls:
                    continue
                if 'table-schedule-pc' in cls:
                    for tr in tb.find_all('tr')[2:]:
                        c = [T(x) for x in tr.find_all(['th', 'td'])]
                        if len(c) >= 5:
                            sched.append(dict(stage=c[0], deadline=c[1], exam=c[2], announce=c[3], procedure=c[4]))
                    continue
                if head.startswith('出願書類'):
                    docs = T(tb.find('tbody'))
                    continue
                if 'kn-tbl' in cls and '-transform' in cls:
                    st = dict(title=head, subjects='', remarks='')
                    trs = tb.select('tbody tr')
                    for i, tr in enumerate(trs):
                        th = tr.find('th')
                        if th and T(th) == '試験科目':
                            st['subjects'] = T(tr.find('td'))
                        if th and T(th) == '備考' and i + 1 < len(trs):
                            st['remarks'] = T(trs[i + 1])
                    stages.append(st)
            r['docs'] = docs
            r['schedule'] = sched
            r['stages'] = stages
            out.append(r)
    return out


# ---------------------------------------------------------------- border / expense
def parse_border(code):
    m = soup(code, 'general_border_rate')
    out = dict(method=[], dept=[], summary='', year='')
    if m is None:
        return out
    p = m.find('p', class_='kn-txt')
    if p:
        out['summary'] = T(p)
    lab = m.find(string=re.compile(r'※\d{4}年度入試'))
    if lab:
        out['year'] = lab.strip().lstrip('※')
    for cid, key in (('content1', 'method'), ('content2', 'dept')):
        c = m.find(id=cid)
        if not c:
            continue
        for dt in c.select('dl.kn-accordion > dt.trigger'):
            fac = T(dt.find('p', class_='kn-txt'))
            sup = [T(x) for x in dt.select('p.accordion-supplement')]
            dd = dt.find_next_sibling('dd')
            rows = []
            if dd:
                hdr = [T(th) for th in dd.select('thead th')]
                for tr in dd.select('tbody tr'):
                    cells = [T(td) for td in tr.find_all('td')]
                    if cells:
                        rows.append(dict(zip(hdr, cells)))
            out[key].append(dict(fac=fac, sup=sup, rows=rows))
    return out


def parse_expense(code):
    m = soup(code, 'outline_expense')
    out = dict(year='', items=[])
    if m is None:
        return out
    lab = m.find(string=re.compile(r'※\d{4}年度入学者用'))
    if lab:
        out['year'] = lab.strip().lstrip('※')
    for dt in m.select('dl.kn-accordion > dt.trigger'):
        dd = dt.find_next_sibling('dd')
        if not dd or not dd.find('table'):
            continue
        kv = {}
        note = ''
        for tr in dd.find_all('tr'):
            th, td = tr.find('th'), tr.find('td')
            if th and td:
                kv[T(th)] = T(td)
            elif td and '備考' in T(td):
                note = T(td).replace('【備考】', '').strip()
        def yen(v):
            v = (v or '').replace(',', '').replace('円', '').strip()
            return int(v) if v.isdigit() else None
        out['items'].append(dict(fac=T(dt), entry=yen(kv.get('入学金')), tuition=yen(kv.get('授業料（1年分）')),
                                 facility=yen(kv.get('設備/実習/諸会費等')), total=yen(kv.get('上記合計額')),
                                 raw=kv, note=note))
    return out


def parse_top(code):
    m = soup(code, 'top')
    return None


def parse_schedule(code):
    m = soup(code, 'general_schedule')
    out = dict(note='', items=[], venues=[])
    if m is None:
        return out
    txt = m.get_text('\n', strip=True)
    if '新年度の情報は' in txt:
        mm = re.search(r'※新年度の情報は[^\n]*', txt)
        out['note'] = mm.group(0) if mm else ''
    for tb in m.find_all('table'):
        rows = {}
        for tr in tb.find_all('tr'):
            th, td = tr.find('th'), tr.find('td')
            if th and td:
                rows[th.get_text(strip=True)] = re.sub(r'\s+', ' ', td.get_text(' ', strip=True)).strip()
        if '出願締切日' in rows:
            dt = tb.find_previous('dt')
            pt = tb.find_previous('p', class_='kn-ttl')
            out['items'].append(dict(fac=dt.get_text(strip=True) if dt else '', deps=pt.get_text(strip=True) if pt else '',
                                     method=rows.get('日程・方式', ''), deadline=rows.get('出願締切日', ''),
                                     exam=rows.get('入試日', ''), announce=rows.get('合格発表日', ''),
                                     procedure=rows.get('手続締切日', '')))
        elif '試験会場' in rows:
            pt = tb.find_previous(lambda t: t.name in ('h3', 'h4', 'p') and 'kn-ttl' in (t.get('class') or []))
            vt = tb.find(lambda t: t.name == 'th' and t.get_text(strip=True) == '試験会場')
            if vt:
                rows['試験会場'] = ' ／ '.join(x.strip() for x in vt.find_next('td').get_text('\n').split('\n') if x.strip())
            out['venues'].append(dict(label=pt.get_text(strip=True) if pt else '', fac=rows.get('学部(学科)', ''),
                                      exam=rows.get('入試日', ''), venue=rows.get('試験会場', '')))
    return out


def run(u):
    code = u['code']
    camps = parse_campus(code)
    facs, desc = parse_department(code)
    year, gen = parse_subject(code)
    d = dict(u)
    d.update(campuses=camps, faculties=facs, facultyDesc=desc, subjectYear=year, general=gen,
             generalResults=parse_general_result(code), recResults=parse_rec_result(code),
             recommend=parse_rec(code, 'recommend_exam_rec', '学校推薦型選抜') +
             parse_rec(code, 'recommend_exam_ao', '総合型選抜'),
             border=parse_border(code), expense=parse_expense(code), schedule=parse_schedule(code))
    json.dump(d, open(f'{OUT}/{code}.json', 'w'), ensure_ascii=False, indent=1)
    return d


if __name__ == '__main__':
    L = json.load(open(f'{R}/univ_list.json'))
    want = sys.argv[1:]
    for u in L:
        if want == ['all'] and u['type'] != '私立' or u['code'] in want or (want == ['private'] and u['type'] == '私立'):
            try:
                d = run(u)
                print(u['code'], u['name'], 'camp', len(d['campuses']), 'fac', len(d['faculties']), 'gen', len(d['general']),
                      'gres', len(d['generalResults']), 'rec', len(d['recommend']), 'rres', len(d['recResults']))
            except Exception as e:
                import traceback
                traceback.print_exc()
                print('ERR', u['code'], u['name'], e)
