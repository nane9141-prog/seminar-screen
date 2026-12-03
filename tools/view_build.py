# 세미나 자료 뷰어(공개 저장소용) 빌드 — 비밀번호로 암호화한 사본을 만든다.
#
#   SV_PW='비밀번호' python3 tools/view_build.py <출력 폴더>
#
# 출력 폴더 구성 (공개 저장소에는 이것만 올린다)
#   index.html  비밀번호 입력 → 자료 목록
#   vsw.js      복호화 서비스 워커 (/v/… 요청을 받아 enc/ 의 암호문을 풀어 돌려줌)
#   404.html    /v/… 주소로 바로 들어오면 목록(로그인)으로 돌려보냄
#   salt.json   PBKDF2 솔트 · 반복 횟수 (비밀 아님)
#   enc/        AES-256-GCM 암호문 (파일 이름은 매 빌드 무작위)
#   p/          암호화하지 않는 큰 미디어(mp4 등). 영상 내용은 공개 홍보물 수준이라 그대로 둠
#
# 비밀번호는 저장소 어디에도 기록하지 않는다. 바꾸려면 새 비밀번호로 다시 빌드해 올리면 된다.
import os, sys, json, secrets, hashlib, shutil, mimetypes, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SRC, '..', 'seminar-view'))
PW = os.environ.get('SV_PW')
if not PW:
    sys.exit('SV_PW 환경변수로 비밀번호를 넘겨 주세요.')
ITER = 310000

SKIP_DIRS = {'.git', 'run', 'tools', 'scripts', '_pdf', 'node_modules', '.github'}
SKIP_FILES = {'sw.js', 'CNAME', '.gitignore', '.nojekyll'}
SKIP_EXT = {'.py', '.bat', '.md', '.zip', '.psd', '.ai', '.pptx', '.xlsx'}
PLAIN_EXT = {'.mp4', '.webm', '.mov', '.m4v', '.mp3', '.wav', '.m4a', '.ogg'}

# 목록에 보일 자료 (경로, 제목, 설명)
LIST = [
    ('발표자료', [
        ('deck/index.html', '전자주총 실무 관리', '16:9 발표자료 · IR큐더스'),
        ('session1.html', '세션 1', '전자주주총회 제도 도입 및 진행 관련 주요 실무 쟁점'),
        ('session2.html', '세션 2', '상법 개정과 전자주총이 몰고 올 기업 경영의 지각변동'),
        ('session4.html', '세션 4', '전자주주총회 도입 · 운영 방안 및 통합 솔루션 소개'),
        ('session4.html?a=16x9', '세션 4 · 16:9', '빔프로젝터 비율'),
        ('session0.html', '한국주주총회연구소 소개', '연구소장 소개 + 소개 발표'),
    ]),
    ('현장 스크린', [
        ('index.html', '메인 스크린', '21:8 · 시나리오 송출'),
        ('control.html', '운영 입력', '메인 스크린 조작'),
        ('mc.html', '사회자 대본', ''),
        ('led.html', '양쪽 LED', '4:3 · 메인 연동'),
        ('led.html?a=16x9', '빔프로젝터', '16:9 · 메인 연동'),
        ('lobby/index.html', '로비 스크린', '16:9 롤링'),
    ]),
]

MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
        '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml',
        '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif',
        '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf',
        '.txt': 'text/plain; charset=utf-8', '.csv': 'text/csv; charset=utf-8', '.glb': 'model/gltf-binary',
        '.gltf': 'model/gltf+json', '.wasm': 'application/wasm', '.pdf': 'application/pdf'}


def mime(p):
    e = os.path.splitext(p)[1].lower()
    return MIME.get(e) or mimetypes.guess_type(p)[0] or 'application/octet-stream'


def main():
    if os.path.isdir(OUT):
        for n in os.listdir(OUT):  # 이전 빌드 결과만 지움 (.git 은 남김)
            if n == '.git':
                continue
            q = os.path.join(OUT, n)
            shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
    os.makedirs(os.path.join(OUT, 'enc'), exist_ok=True)
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac('sha256', PW.encode(), salt, ITER, 32)
    aes = AESGCM(key)

    def enc(data):
        iv = secrets.token_bytes(12)
        return iv + aes.encrypt(iv, data, None)

    files, n_enc, n_plain, sz = {}, 0, 0, 0
    for root, dirs, fs in os.walk(SRC):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith('.'))
        for f in sorted(fs):
            if f in SKIP_FILES or f.startswith('.') or os.path.splitext(f)[1].lower() in SKIP_EXT:
                continue
            ap = os.path.join(root, f)
            rel = os.path.relpath(ap, SRC).replace(os.sep, '/')
            ext = os.path.splitext(f)[1].lower()
            if ext in PLAIN_EXT:
                dst = os.path.join(OUT, 'p', rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(ap, dst)
                files[rel] = {'p': rel, 't': mime(rel)}
                n_plain += 1
            else:
                fid = secrets.token_hex(10)
                data = open(ap, 'rb').read()
                open(os.path.join(OUT, 'enc', fid + '.bin'), 'wb').write(enc(data))
                files[rel] = {'e': fid, 't': mime(rel)}
                n_enc += 1
                sz += len(data)

    lst = [{'g': g, 'items': [{'u': u, 'h': h, 's': s} for (u, h, s) in it if u.split('?')[0] in files]} for g, it in LIST]
    man = {'v': 1, 'files': files, 'list': lst}
    open(os.path.join(OUT, 'enc', 'm.bin'), 'wb').write(enc(json.dumps(man, ensure_ascii=False).encode()))
    json.dump({'salt': salt.hex(), 'iter': ITER}, open(os.path.join(OUT, 'salt.json'), 'w'))

    here = os.path.dirname(os.path.abspath(__file__))
    for n in ('index.html', 'vsw.js', '404.html'):
        shutil.copy2(os.path.join(here, 'view', n), os.path.join(OUT, n))
    logo = os.path.join(SRC, 'assets', 'irk-wordmark-white.svg')
    if os.path.exists(logo):
        shutil.copy2(os.path.join(SRC, 'assets', 'irk-white.svg'), os.path.join(OUT, 'logo.svg'))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    print(f'암호화 {n_enc}개 ({sz/1e6:.1f}MB) · 공개 미디어 {n_plain}개 → {OUT}')


if __name__ == '__main__':
    main()
