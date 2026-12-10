"""Esporta i locali della guida col loro punto: [nome, comune, pv, lat, lon, segnalato, pizzeria, chiave] (10/12/2026).
Lo usa scripts/punti_fuori_comune.py. uso: python3 scripts/esporta_punti_dinners.py USCITA.json (dalla cartella di achdinners.com)"""
import asyncio,subprocess,sys,time,json
from playwright.async_api import async_playwright
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8892","-d",str(__import__("pathlib").Path(__file__).resolve().parents[1])],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1.5)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch();pg=await b.new_page()
            async def h(route):
                r=await route.fetch();t=await r.text();t=t.replace("let ULT=[];","let ULT=[];window.__L=function(){return L};",1)
                await route.fulfill(response=r,body=t,headers={**r.headers,"content-type":"text/html; charset=utf-8"})
            await pg.route("**/scorri/",h)
            await pg.goto("http://localhost:8892/scorri/#vicino=44.5,11.3,3,x",wait_until="networkidle");await pg.wait_for_timeout(8000)
            v=await pg.evaluate("()=>__L().filter(x=>x.la!=null).map(x=>[x.n,x.c,x.p,x.la,x.lo,x.s>0?1:0,x.pz?1:0,x.k])")
            json.dump(v,open(sys.argv[1],"w"),ensure_ascii=False);print("locali con punto",len(v))
            await b.close()
    finally: srv.terminate()
asyncio.run(main())
