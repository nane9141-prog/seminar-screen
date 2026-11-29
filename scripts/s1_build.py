import pymupdf as fitz,numpy as np,sys
from PIL import Image,ImageFilter
SRC='/home/claude/s1/s1.pdf';W,H=2880,1620;Z=H/540;OX=(W-int(780*Z))//2
def render(p):pm=p.get_pixmap(matrix=fitz.Matrix(Z,Z),alpha=False);return Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
def edge(r,pw,ph):return r.x0<=1.5 or r.y0<=1.5 or r.x1>=pw-1.5 or r.y1>=ph-1.5
def white(c):return c is not None and min(c)>.97
pages=[int(x) for x in sys.argv[1:]] or range(1,39)
for n in pages:
  d=fitz.open(SRC);p=d[n-1];pw,ph=p.rect.width,p.rect.height
  full=render(p)
  bleed=[];A=pw*ph;FEW=len(p.get_text().strip())<80
  def big(r):return r.width*r.height>A*(.002 if FEW else .05)
  for dr in p.get_drawings():
    r=dr['rect']
    if edge(r,pw,ph) and dr.get('fill') is not None and not (white(dr.get('fill')) and r.width>pw*.9 and r.height>ph*.9) and (big(r) or r.y0>ph*.85):bleed.append(('d',r))
    elif edge(r,pw,ph) and dr.get('fill') is None and r.y0>ph*.85:bleed.append(('d',r))
  imgs=p.get_image_info(xrefs=True)
  for im in imgs:
    r=fitz.Rect(im['bbox'])
    if edge(r,pw,ph) and big(r):bleed.append(('i',r))
  if not FEW:
    # 본문 장: 원본을 가운데 그대로(마스크 없이) 두고, 좌우 여백은 원본 가장자리 한 줄을 그대로 늘려 채움(가장자리에 닿는 그라데이션 박스 · 띠가 끊김 없이 이어짐)
    a=np.asarray(full).copy();a[:,:3]=a[:,3:4];a[:,-3:]=a[:,-4:-3]  # 원본 가장자리 1px 테두리는 여백과 이어지도록 안쪽 색으로
    L=np.repeat(a[:,3:4],OX,1);R=np.repeat(a[:,-4:-3],W-OX-a.shape[1],1)
    C=Image.fromarray(np.concatenate([L,a,R],1))
  elif not bleed:
    C=Image.new('RGB',(W,H),'white');C.paste(full,(OX,0))
  else:
    BR=[b[1] for b in bleed]
    for b in p.get_text('blocks'):p.add_redact_annot(fitz.Rect(b[:4]))
    p.apply_redactions(images=0,graphics=0)
    for im in imgs:
      r=fitz.Rect(im['bbox'])
      if im['xref'] and not any(r==x for x in BR):
        try:p.delete_image(im['xref'])
        except Exception:pass
    n2=0
    for dr in p.get_drawings():
      r=dr['rect']
      if r.width>pw*.9 and r.height>ph*.9:continue
      if not any(abs(r.x0-x.x0)<.5 and abs(r.y0-x.y0)<.5 and abs(r.x1-x.x1)<.5 and abs(r.y1-x.y1)<.5 for x in BR):p.add_redact_annot(r+(.3,.3,-.3,-.3) if r.width>1 and r.height>1 else r);n2+=1
    if n2:p.apply_redactions(images=0,graphics=2)
    bg=render(p)
    a=np.asarray(full).astype(int);b=np.asarray(bg).astype(int)
    m=(np.abs(a-b).max(2)>10).astype(np.uint8)*255
    M=Image.fromarray(m).filter(ImageFilter.MaxFilter(3))
    C=bg.resize((W,H),Image.LANCZOS);C.paste(full,(OX,0),M)
  C.save(f'/home/claude/s1/out/{n:02d}.webp',quality=90,method=5)
  print(n,'bleed' if bleed else 'plain',len(bleed))
