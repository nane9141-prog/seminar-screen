# 자료 목록(document-view)의 "PDF 다운로드"용 PDF 만들기
#
#   python3 -m http.server 8766   (seminar-screen 폴더에서, 따로 켜 둠)
#   python3 tools/pdf_build.py [이름 ...]     →  pdf/<이름>.pdf
#
# 각 장의 "마지막 단계" 화면을 찍어 한 장씩 PDF로 묶는다(이미지 PDF).
# 화면에서 다음(→)을 누르며, 장 번호가 바뀌기 직전 화면을 그 장의 최종 모습으로 쓴다.
import os, sys, io, glob, time
import img2pdf
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'http://localhost:8766/'
HIDE = '#prog,.prog,#num,#ov,#ovb,#sgb,#hint,.hint{display:none!important}*{cursor:none!important}'

# 이름: (주소, 보기 크기, 배율, 장 번호 읽기(js), 다음(js), 한 단계 뒤 기다림(초))
JOBS = {
    'deck':      ('deck/index.html', (1920, 1080), 1, 'DECK.i', 'DECK.next()', 2.6),
    'pacific':   ('deck/pacific.html', (1920, 1080), 1, 'DECK.i', 'DECK.next()', 2.6),
    'session2':  ('session2.html', (1920, 1080), 1, 'S2.i', 'S2.next()', 1.2),
    'session4':  ('session4.html', (2100, 800), 1.25, 'S4.i', 'S4.next()', 2.8),
    'session4-16x9': ('session4.html?a=16x9', (1920, 1080), 1, 'S4.i', 'S4.next()', 2.8),
    'session0':  ('session0.html', (2100, 800), 1.25, None, 'S0.nav(1)', 3.0),
}


def rich(png):
    """화면에 담긴 내용의 양(밝기 표준편차) — 장이 끝나며 흐려지는 단계를 피하는 데 씀"""
    from PIL import ImageStat
    im = Image.open(io.BytesIO(png)).convert('L').resize((480, 270))
    return ImageStat.Stat(im).stddev[0]


def settle(pg, tries=8):
    """움직임이 멈출 때까지 기다렸다가 찍음(장 안의 시간차 연출이 끝난 화면)"""
    from PIL import ImageChops, ImageStat
    sm = lambda b: Image.open(io.BytesIO(b)).convert('L').resize((320, 180))
    a = pg.screenshot(type='png')
    for _ in range(tries):
        pg.wait_for_timeout(700)
        b = pg.screenshot(type='png')
        if ImageStat.Stat(ImageChops.difference(sm(a), sm(b))).mean[0] < 1.5:
            return b
        a = b
    return a


def best(shots):
    """그 장의 단계별 화면 중 마지막 단계를 쓰되, 마지막이 흐려진 화면이면 가장 내용이 많은 단계를 씀"""
    r = [rich(x) for x in shots]
    return shots[-1] if r[-1] >= .6 * max(r) else shots[r.index(max(r))]


def jpg(png):
    im = Image.open(io.BytesIO(png)).convert('RGB')
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=82, optimize=False, progressive=True)
    return b.getvalue()


def save(name, pages):
    out = os.path.join(ROOT, 'pdf', name + '.pdf')
    open(out, 'wb').write(img2pdf.convert(pages))
    print(f'{name}: {len(pages)}장 · {os.path.getsize(out)/1e6:.1f}MB')


def session1():
    fs = sorted(glob.glob(os.path.join(ROOT, 'assets', 's1', '[0-9][0-9].webp')))
    pages = []
    for f in fs:
        im = Image.open(f).convert('RGB').resize((1920, 1080), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, 'JPEG', quality=84, progressive=True); pages.append(b.getvalue())
    save('session1', pages)


def s0key(pg):
    # 소개 시퀀스(0) → 발표 장(1, 그 안의 장 번호)
    cur = pg.evaluate('S0.cur')
    if cur != 1:
        return f'0:{cur}'
    fd = next(f for f in pg.frames if 'kism.html' in f.url)
    return f'1:{fd.evaluate("S2.i")}'


def run(name):
    if name == 'session1':
        return session1()
    path, (w, h), dsf, key, nx, wait = JOBS[name]
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dsf)
        pg.goto(URL + path, wait_until='load')
        pg.add_style_tag(content=HIDE)
        pg.wait_for_timeout(2500)
        k = (lambda: s0key(pg)) if key is None else (lambda: pg.evaluate(key))
        pages, steps, cur, same = [], [], k(), 0
        t0 = time.time()
        while time.time() - t0 < 4000:
            pre = pg.screenshot(type='png')
            shot = settle(pg)
            if k() != cur:          # 장이 스스로 넘어감(예: 세션4 표지 → 다음 장 자동 전환)
                pages.append(jpg(best(steps + [pre]))); cur = k(); steps = []; same = 0
            steps.append(shot)
            pg.evaluate(nx)
            pg.wait_for_timeout(int(wait * 1000))
            nk = k()
            if nk != cur:
                pages.append(jpg(best(steps))); cur = nk; same = 0; steps = []
            else:
                same += 1
                if same >= 12:      # 마지막 장에서 더 넘어가지 않음
                    steps.append(settle(pg)); pages.append(jpg(best(steps)))
                    break
        br.close()
    save(name, pages)


if __name__ == '__main__':
    names = sys.argv[1:] or ['session1'] + list(JOBS)
    for n in names:
        run(n)
