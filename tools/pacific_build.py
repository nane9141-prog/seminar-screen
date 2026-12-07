# 태평양 세미나 발표자료(IR큐더스) 웹 장표 만들기
#
#   python3 tools/pacific_build.py   →  deck/pacific.html
#
# 원본: 자료/261207_태평양 세미나 발표자료(IR큐더스).pptx
#   1p      deck 표지와 같은 디자인, 제목만 교체
#   2~24p   deck 22~45p 장표 그대로 (27p KOSMOS Club, 40p 특허 제외 · 33p는 원본대로 두 번)
#   25p     중간 표지
#   26~57p  주요 Q&A — 문구는 pptx 그대로 (tools/pacific_qa.json, pptx에서 추출)
# deck/index.html 을 바탕으로 만들기 때문에 deck 장표를 고친 뒤 이 스크립트를 다시 돌리면 함께 반영된다.
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'deck', 'index.html'), encoding='utf-8').read()
QA = json.load(open(os.path.join(ROOT, 'tools', 'pacific_qa.json'), encoding='utf-8'))
K_ORDER = ['K17k', 'K17', 'K18a', 'K18c', 'K18b', 'K21', 'K21b', 'K22s', 'K23', 'K23b', 'K24a', 'K24a',
           'K24b', 'K24c', 'K25', 'K25b', 'K26', 'K28b', 'K27', 'K28a', 'K28c', 'K28d', 'K29']
e = lambda s: html.escape(s, quote=False)

# ── 장표 묶음 분리 ─────────────────────────────────────
head, rest = src.split('<div id="stage">', 1)
body, tail = rest.split('<div class="pg" id="pg"></div>', 1)
kline = {m.group(1): m.group(0) for m in re.finditer(r'<section class="s k" data-k="(\w+)"[^>]*></section>', body)}
s01 = re.search(r'<!-- 1 표지 -->\s*<section class="s" id="S01".*?</section>', body, re.S).group(0)
pre = body.split('<!-- 1 표지 -->')[0]  # #kn iframe

s01 = re.sub(r'<div class="wrap">.*?</div>',
             '<div class="wrap">\n    <p class="sb pre">전자주주총회 관리기관</p>\n    <h1>IR큐더스</h1>\n  </div>', s01, flags=re.S)

# ── Q&A ───────────────────────────────────────────────
def lab(t, cont=()):
    """'라벨 : 내용' → 라벨 굵게, 내용은 한 덩어리(이어지는 줄은 내용 시작점에 맞춤). 라벨이 없으면 전체를 굵게"""
    t = t.strip()
    m = re.match(r'^(.+?)\s:\s?(.*)$', t)
    if m and len(m.group(1)) <= 26:
        v = '<br>'.join([e(m.group(2))] + [e(x) for x in cont])
        return f'<b>{e(m.group(1))}</b><i>:</i><span class="v">{v}</span>', True
    return f'<b>{e(t)}</b>', False

def details(items):
    out, cur = [], None  # cur: 현재 li 의 [main, subs]
    groups = []
    for it in items:
        t = it['t'].replace('\r', '')
        if not t.strip():
            continue
        lines = t.split('\x0b')
        if it['bu'] == 'c':
            cur = {'m': lines[0], 's': [x for x in lines[1:] if x.strip()], 'g': None}
            out.append(cur)
        elif t.startswith(' ') and cur is not None:
            # 들여쓴 줄: 앞 항목의 하위 줄(또는 이어지는 줄)
            for x in lines:
                if x.strip():
                    cur['s'].append(x)
        else:
            # 글머리 없는 첫 줄 = 묶음 제목(① 사전 대응 등)
            cur = {'m': lines[0], 's': [x for x in lines[1:] if x.strip()], 'g': 1}
            out.append(cur)
    h = []
    for c in out:
        if c['g']:
            ss = ''.join(f'<span class="{"c" if len(x)-len(x.lstrip(" ")) >= 5 and not re.match(r"^\s*(\(\d+\)|①|②|③)", x) else ""}">{e(x.strip())}</span>' for x in c['s'])
            h.append(f'<li class="gh">{e(c["m"].strip())}' + (f'<div class="sub">{ss}</div>' if ss else '') + '</li>')
            continue
        # 라벨 항목: 번호 없는 들여쓴 줄은 내용에 이어 붙임(시작점 맞춤), (1)(2)… 는 아래 목록
        cont = [x.strip() for x in c['s'] if not re.match(r'^\s*(\(\d+\)|:)', x)]
        subs = [x.strip() for x in c['s'] if re.match(r'^\s*(\(\d+\)|:)', x)]
        main, labeled = lab(c['m'], cont if re.match(r'^.+?\s:\s?', c['m'].strip()) else ())
        if not labeled:
            subs = [x.strip() for x in c['s']]
        sub = ('<div class="sub">' + ''.join(f'<span>{e(x)}</span>' for x in subs) + '</div>') if subs else ''
        h.append(f'<li><p class="{"lb" if labeled else ""}">{main}</p>{sub}</li>')
    # 묶음 제목이 있으면(56p) 그 아래 들여쓴 (1)(2)(3) 을 각각 한 줄씩
    return '<ul class="dl' + (' grp' if any(c['g'] for c in out) else '') + '">' + ''.join(h) + '</ul>'

def table(rows):
    th = ''.join(f'<th>{e(x)}</th>' for x in rows[0])
    tb = ''.join('<tr>' + ''.join(f'<td>{e(x).replace(chr(10), "<br>")}</td>' for x in r) + '</tr>' for r in rows[1:])
    return f'<table class="t qt"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table>'

def qa(d):
    q = d['q'].split('\n')
    q1, q2 = q[0].strip(), [x.strip() for x in q[1:] if x.strip()]
    if d.get('q2'):
        q2.append(d['q2'].strip())
    a = '<br>'.join(e(p['t'].strip()).replace('\x0b', '<br>') for p in d['a'] if p['t'].strip())
    lead = f'<p class="al">{e(d["lead"].strip()).replace(chr(10), "<br>")}</p>' if d.get('lead') else ''
    det = details(d['det']) if d.get('det') else ''
    tbl = table(d['table']) if d.get('table') else ''
    note = f'<p class="nt">{e(d["note"].strip())}</p>' if d.get('note') else ''
    tag = d['eb'].split(':', 1)[1].strip() if ':' in d['eb'] else d['eb']
    return (f'<section class="s qa" data-t="{e(tag)}">\n'
            f'  <p class="eb"><span>Q&amp;A</span>{e(tag)}</p>\n'
            f'  <h2><i>Q.</i>{e(q1)}</h2>' + (f'<p class="q2">{e(" ".join(q2))}</p>' if q2 else '') + '\n'
            f'  <div class="ab"><div class="in"><div class="ah"><i>A.</i><p>{a}</p></div>{lead}{det}{tbl}{note}</div></div>\n'
            '</section>')

cover2 = ('<section class="s cv" id="P25" data-t="주요 Q&amp;A">\n'
          '  <p class="pre">그 동안 IR큐더스가 받았던</p><h1>주요 Q&amp;A</h1><div class="ln"></div>\n</section>')

secs = [s01] + [kline[k] for k in K_ORDER] + [cover2] + [qa(d) for d in QA]
assert len(secs) == 57, len(secs)

CSS = '''
/* ── 태평양 세미나 추가 ── */
#S01 .sb.pre{margin:0 0 22px;font-size:40px}
#P25 .pre{font-size:34px;color:var(--mut);font-weight:500;margin-bottom:22px}
#P25 h1{font-size:112px}
.qa{display:flex;flex-direction:column;padding:80px 104px 92px}
.qa .eb{display:flex;align-items:center;gap:14px;margin-bottom:18px}
.qa .eb span{display:inline-flex;align-items:center;height:30px;padding:0 13px;border-radius:15px;background:var(--card2);color:var(--blue);font-size:17px;font-weight:700;letter-spacing:.04em}
.qa h2{display:flex;gap:18px;font-size:48px;line-height:1.25;letter-spacing:-.03em}
.qa h2 i,.qa .ah i{font-style:normal;color:var(--blue);font-weight:800;flex:none}
.qa .q2{margin:12px 0 0 66px;font-size:25px;line-height:1.5;color:var(--sub);font-weight:500}
.qa .ab{flex:1;min-height:0;margin-top:34px;background:var(--card);border-radius:24px;padding:46px 56px;overflow:hidden;display:flex;flex-direction:column}
.qa .in{--z:1;font-size:calc(27px*var(--z))}
.qa .ah{display:flex;gap:18px;align-items:flex-start}
.qa .ah i{font-size:1.5em;line-height:1.1;margin-top:-.04em}
.qa .ah p{font-size:1.25em;font-weight:700;line-height:1.48;color:var(--ink);letter-spacing:-.02em}
.qa .al{margin:.7em 0 0 calc(1.5em*1.18 + 18px);font-size:1em;line-height:1.55;color:var(--sub);font-weight:450}
.qa .dl,.qa .qt,.qa .nt{margin-left:calc(1.5em*1.18 + 18px)}
.qa .dl{list-style:none;margin-top:1.35em;padding-top:1.25em;border-top:1px solid var(--line2);display:flex;flex-direction:column;gap:.62em}
.qa .dl li{position:relative;padding-left:1.05em;font-size:1em;line-height:1.5;color:var(--sub)}
.qa .dl li:before{content:"";position:absolute;left:0;top:.66em;width:.3em;height:.3em;border-radius:50%;background:var(--blue)}
.qa .dl li b{color:var(--ink);font-weight:650}
.qa .dl li p i{font-style:normal;color:var(--mut);margin:0 .4em 0 .3em;flex:none}\n.qa .dl li p.lb{display:flex}\n.qa .dl li p.lb b{flex:none}\n.qa .dl li p .v{flex:1;min-width:0}
.qa .dl .sub{display:flex;flex-direction:column;gap:.18em;margin-top:.28em;font-size:.94em;color:var(--sub)}
.qa .dl .sub span.c{padding-left:1.9em}
.qa .dl.grp{gap:1em}
.qa .dl li.gh{padding-left:0;color:var(--ink);font-weight:700}
.qa .dl li.gh:before{display:none}
.qa .dl li.gh .sub{font-weight:450;color:var(--sub);gap:.3em;margin-top:.4em}
.qa .qt{margin-top:1.3em;width:auto;font-size:.86em;background:#fff;border-radius:12px;overflow:hidden}
.qa .qt th{background:#fff;color:var(--ink);font-size:1em;padding:.62em 1em;border-bottom:2px solid var(--ink)}
.qa .qt td{padding:.58em 1em;line-height:1.45;color:var(--sub);vertical-align:top}
.qa .qt td:first-child{color:var(--ink);font-weight:650;white-space:nowrap;width:1%}
.qa .qt tr:last-child td{border-bottom:0}
.qa .nt{margin-top:1.1em;font-size:.8em;color:var(--mut)}
.qa .nt:before{content:"※ "}
'''

FITJS = '''<script>/* Q&A 답변 상자: 넘치면 글자 크기를 조금씩 줄여 맞춤 */
(()=>{const f=()=>document.querySelectorAll('.qa .ab').forEach(b=>{const n=b.querySelector('.in');let z=1;n.style.setProperty('--z',z);
 while(n.scrollHeight>b.clientHeight-92&&z>.62){z-=.02;n.style.setProperty('--z',z.toFixed(2));}});
 if(document.fonts)document.fonts.ready.then(f);addEventListener('load',f);})();</script>
'''

head = head.replace('<title>전자주총 실무 관리 · IR큐더스</title>', '<title>전자주주총회 관리기관 IR큐더스</title>')
head = head.replace('</style>', CSS + '</style>', 1)
# 이 장표에 없는 요소를 다루는 스크립트가 멈추지 않게
tail = tail.replace("const tb=(id,h,rows,k)=>{document.getElementById(id).innerHTML=",
                    "const tb=(id,h,rows,k)=>{const el=document.getElementById(id);if(!el)return;el.innerHTML=")
tail = tail.replace("document.getElementById('c10').innerHTML=s;", "{const el=document.getElementById('c10');if(el)el.innerHTML=s;}")
tail = tail.replace('src="thumb/${', 'src="thumb_p/${')
tail = tail.replace('</body>', FITJS + '</body>')
assert 'if(!el)return' in tail and 'thumb_p/' in tail

out = head + '<div id="stage">' + pre + '\n\n'.join(secs) + '\n<div class="pg" id="pg"></div>' + tail
open(os.path.join(ROOT, 'deck', 'pacific.html'), 'w', encoding='utf-8').write(out)
print('deck/pacific.html', len(secs), 'pages')
