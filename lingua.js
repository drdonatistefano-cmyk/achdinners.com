/* La lingua di achdinners.com (9/12/2026, Stefano: «deve esserci il tasto in inglese … dappertutto»; 15:50 «sì inglese» anche
   in Chi siamo, Privacy, Collaborano e nelle pagine per Google).

   Un solo programma per tutto il sito:
   - la guida (pagina principale) lo porta dentro la pagina (scripts/scorri_dinners.py) con i nomi dei file in ACH_LINGUA_FILE;
   - le altre pagine lo ricevono al momento della pubblicazione (scripts/radice.py aggiunge <script src="/lingua.js">) e
     leggono i nomi dei file da /en.json, scritto anch'esso da radice.py.
   La lingua: scelta salvata, oppure ?lang=, altrimenti quella del browser (senza l'italiano tra le lingue del browser si apre
   in inglese, come la guida di prima dal 14/11); i motori di ricerca vedono l'italiano. L'inglese usa il motore della guida
   (en.<impronta>.js: dizionario e note tradotte) più il dizionario di achdinners.com (scripts/scorri_en.json, tradotto a mano,
   pubblicato come en.guida.<impronta>.json). Pulsante IT/EN: verso l'inglese traduce subito, verso l'italiano ricarica.
   Prove: scripts/prova_scorri_inglese.py (la guida) e scripts/prova_lingua_pagine.py (le altre pagine). */
(function(){
"use strict";
if(window.achLingua)return;
var d=document.documentElement,L=null;
try{L=localStorage.getItem("lang")}catch(e){}
var q=location.search.match(/[?&]lang=(it|en)\b/);if(q){L=q[1];try{localStorage.setItem("lang",L)}catch(e){}}
if(L!=="it"&&L!=="en"&&(navigator.webdriver||/bot|crawl|spider|slurp|lighthouse|headless|preview/i.test(navigator.userAgent||"")))L="it";
if(L!=="it"&&L!=="en"){var ls=navigator.languages&&navigator.languages.length?navigator.languages:[navigator.language||"it"];L="en";
  for(var i=0;i<ls.length;i++)if(/^it\b/i.test(ls[i]||"")){L="it";break}}
window.ACH_LANG=L;

var st=document.createElement("style");
st.textContent="html.en-wait body{opacity:0}"+
  ".ach-lingua{display:inline-flex;align-items:center;gap:5px;font:700 12.5px/1 system-ui,-apple-system,sans-serif;letter-spacing:.04em;"+
  "color:inherit;background:transparent;border:1.5px solid currentColor;border-radius:999px;padding:5px 10px;cursor:pointer;opacity:.85}"+
  ".ach-lingua:hover{opacity:1}.ach-guide .ach-lingua,header .ach-lingua{align-self:center;flex:none;margin:6px 0 0}.ach-lingua.galleggia{position:fixed;top:10px;right:10px;z-index:50;background:#fff;color:#1f1d1a;"+
  "box-shadow:0 2px 8px rgba(0,0,0,.18);border-color:#c9c4bb}";
(document.head||d).appendChild(st);

function fine(){d.classList.remove("en-wait")}
/* 15/12/2026 (Stefano «finisci l'inglese»): un download caduto (rete debole, telefono che torna dallo standby) si riprova dopo
   2, 5, 15 e 30 s; prima la pagina restava in italiano fino a ricaricarla. testo=1: il contenuto come testo, se no JSON */
function prendi(u,testo,n){n=n||0;return fetch(u).then(function(r){if(!r.ok)throw r.status;return testo?r.text():r.json()})
  .catch(function(){if(n>=4)return testo?"":null;return new Promise(function(ok){setTimeout(ok,[2e3,5e3,15e3,3e4][n])}).then(function(){return prendi(u,testo,n+1)})})}
function file(){
  if(window.ACH_LINGUA_FILE)return Promise.resolve(window.ACH_LINGUA_FILE);
  return prendi("/en.json").then(function(j){
    return j&&j.js?{js:"/"+j.js,note:"/"+j.note,guida:"/"+j.guida}:null})}
function carica(){d.lang="en";if(window.ACH_EN)return;d.classList.add("en-wait");setTimeout(fine,1200);
  file().then(function(F){if(!F)return fine();
    window.ACH_EN_MAN={note:F.note};
    /* dizionario e motore insieme: il dizionario entra nel motore prima della sua prima traduzione (ACH_EN_PRIMA, aggancio di
       guida_trasparente/traduci/en_motore.js dal 9/12/2026; in un motore più vecchio l'aggancio si mette qui) */
    var diz=prendi(F.guida),cod=prendi(F.js,1);
    /* il dizionario si aspetta al massimo 3 s: se arriva dopo (riprove) entra lo stesso e la pagina si ritraduce */
    var presto=Promise.race([diz,new Promise(function(ok){setTimeout(function(){ok(null)},3000)})]);
    diz.then(function(J){var E=window.ACH_EN;if(J&&E&&!E.__piu){piu(E,J);E.giro(document.body)}});
    Promise.all([presto,cod]).then(function(x){var J=x[0],c=x[1];if(!c)return fine();
      window.ACH_EN_PRIMA=function(E){piu(E,J)};
      if(c.indexOf("ACH_EN_PRIMA")<0)c=c.replace("W.ENL=s=>tr(s);","W.ENL=s=>tr(s);if(W.ACH_EN_PRIMA)try{W.ACH_EN_PRIMA(W.ACH_EN)}catch(e){}");
      var s=document.createElement("script");s.src=URL.createObjectURL(new Blob([c],{type:"text/javascript"}));
      s.onload=function(){var E=window.ACH_EN;if(E){piu(E,J);E.giro(document.body)}fine()};
      s.onerror=fine;document.head.appendChild(s)}).catch(fine)}).catch(fine)}

/* il dizionario di achdinners.com: frasi esatte in E.D; frasi con numeri e nomi da PAT, lette dal motore come se fossero nel
   dizionario (un oggetto «prototipo» di D: il motore cerca D[frase] e, se manca, chiede qui). Nella traduzione «$1» rimette la
   parte com'è (nomi), «§1» la traduce, «#1» è un numero scritto all'inglese (16.953 → 16,953); una traduzione che comincia con
   «=>» è una piccola funzione (m = le parti, T = traduci, N = numero). Un testo di più frasi si traduce frase per frase. */
function piu(E,J){if(!J||E.__piu)return;E.__piu=1;
  var D=J.D||{};for(var k in D)E.D[k]=D[k];
  var N=function(v){return String(v==null?"":v).replace(/(\d)\.(?=\d{3}\b)/g,"$1,")},T=function(v){return v?E.tr(v):""};
  var P=(J.PAT||[]).map(function(x){var f=x[1];if(f.slice(0,2)==="=>"){try{f=new Function("m","T","N","return "+f.slice(2))}catch(e){f=""}}return[new RegExp(x[0]),f]});
  function cerca(c){var fr=c.split(/(?<=[.!?])\s+(?=[A-ZÀ-Ý«])/);
    if(fr.length>1){var t=fr.map(T);for(var j=0;j<fr.length;j++)if(t[j]!==fr[j])return t.join(" ");return undefined}
    for(var i=0;i<P.length;i++){var m=c.match(P[i][0]);if(m){var f=P[i][1];
      return typeof f==="function"?f(m,T,N):f.replace(/([$§#])(\d)/g,function(_,w,n){var v=m[+n]||"";return w==="§"?T(v):w==="#"?N(v):v})}}
    return undefined}
  var sopra=Object.getPrototypeOf(E.D);
  /* ogni frase si cerca una volta sola (9/12/2026: in inglese l'elenco aggiunge 60 carte alla volta, con nomi che si ripetono) */
  var MEMO=new Map();
  try{Object.setPrototypeOf(E.D,new Proxy(sopra||{},{get:function(t,c){if(typeof c!=="string"||c in Object.prototype||c.length<2)return t[c];
    if(MEMO.has(c))return MEMO.get(c);var r=cerca(c);if(MEMO.size>20000)MEMO.clear();MEMO.set(c,r);return r}}))}catch(e){}}

/* il pulsante: nella guida c'è già (#langbtn, con .lc e .lt); nelle altre pagine si mette accanto alle altre guide, se no in alto a destra */
function bottone(){var b=document.getElementById("langbtn"),en=window.ACH_LANG==="en";
  if(!b){if(!document.body)return;b=document.createElement("button");b.id="langbtn";b.type="button";b.className="ach-lingua";b.setAttribute("data-noen","");
    b.onclick=function(){window.achLingua()};
    /* in quest'ordine (10/12/2026: dentro le linguette di Ristoranti/Pizzerie/Metodo le schiacciava e i numeri si accavallavano) */
    var dove=document.querySelector("nav.guide")||document.querySelector("header nav")||document.querySelector("header");
    if(dove)dove.appendChild(b);else{b.classList.add("galleggia");document.body.appendChild(b)}}
  var lc=b.querySelector(".lc"),lt=b.querySelector(".lt");
  if(lc){lc.textContent=en?"IT":"EN";if(lt)lt.textContent=en?"Italiano":"English"}else b.textContent=en?"IT · Italiano":"EN · English";
  b.setAttribute("aria-label",en?"IT, versione italiana":"EN, English version");b.title=en?"Versione italiana":"English version"}
window.achLinguaBottone=bottone;
window.achLingua=function(){var n=window.ACH_LANG==="en"?"it":"en";try{localStorage.setItem("lang",n)}catch(e){}
  var u=location.href.replace(/([?&])lang=(it|en)&?/,"$1").replace(/[?&](#|$)/,"$1");
  if(n==="it"){if(u!==location.href)location.replace(u);else location.reload();return}
  if(u!==location.href)history.replaceState(history.state,"",u);window.ACH_LANG="en";bottone();carica()};
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",bottone);else bottone();
if(L==="en")carica();
})();
