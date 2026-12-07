# 페이지 모아보기 썸네일 생성: python3 deck/thumbs.py [시작 끝]  (로컬 서버 http://localhost:8766 필요)
import asyncio,sys,io,os
from playwright.async_api import async_playwright
from PIL import Image
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'thumb_p')
async def m(a,b):
  async with async_playwright() as p:
    br=await p.chromium.launch();pg=await br.new_page(viewport={'width':1920,'height':1080})
    await pg.goto('http://localhost:8766/deck/pacific.html');await pg.wait_for_timeout(2500)
    await pg.evaluate("document.body.classList.add('fs')")
    n=await pg.evaluate("DECK.n")
    for i in range(a-1,min(b,n)):
      await pg.evaluate(f"DECK.show({i})")
      k=await pg.evaluate("document.querySelectorAll('.s')[DECK.i].classList.contains('k')")
      await pg.wait_for_timeout(5000 if k else 2600)
      im=Image.open(io.BytesIO(await pg.screenshot())).convert('RGB').resize((640,360),Image.LANCZOS)
      im.save(f'{OUT}/{i+1:02d}.webp',quality=82)
    await br.close()
a,b=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (1,99)
asyncio.run(m(a,b))
