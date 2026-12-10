"""Esporta da Places i luoghi col punto che usa la sua mappa (10/12/2026, Stefano 15:46 «correggi tutto in tutti i siti»).
Apre la guida di Places costruita (cartella di achplaces dopo sorgenti/scorri/costruisci.py), aspetta i punti precisi e
scrive un JSON [nome, comune, lat, lon, preciso, slug comune, id, punto nei dati]. Lo usa scripts/luoghi_vicini.py.
uso: python3 scripts/esporta_punti_places.py CARTELLA_achplaces USCITA.json"""
import asyncio,subprocess,sys,time,json
from playwright.async_api import async_playwright
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8891","-d",sys.argv[1]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1.5)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch();pg=await b.new_page()
            async def h(route):
                r=await route.fetch();t=await r.text()
                t=t.replace("function lista(){","window.__T={cur:function(){return CUR},ptM:function(p){return ptM(p)},coord:function(){return !!COORD}};function lista(){",1)
                await route.fulfill(response=r,body=t,headers={**r.headers,"content-type":"text/html; charset=utf-8"})
            await pg.route("**/scorri/",h)
            await pg.goto("http://localhost:8891/scorri/#vicino=44.5,11.3,3,x",wait_until="networkidle");await pg.wait_for_timeout(8000)
            r=await pg.evaluate("()=>({c:__T.coord(),l:__T.cur().map(p=>{const q=__T.ptM(p);return [p.name,p.com,q?q[0]:null,q?q[1]:null,q?!!q[2]:false,p.comSlug,p.id,p.lat!=null]})})")
            print("coord",r["c"],"luoghi",len(r["l"]),"precisi",sum(1 for x in r["l"] if x[4]))
            json.dump(r["l"],open(sys.argv[2],"w"),ensure_ascii=False)
            await b.close()
    finally: srv.terminate()
asyncio.run(main())
