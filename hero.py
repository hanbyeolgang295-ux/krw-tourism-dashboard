"""상단 히어로: 실제 데이터로 그리는 '서울행 항로' 모션 + 환율 티커 + 카운트업 KPI (외부 라이브러리 없음)."""
import json

GEO = {  # (경도, 위도) — 미주는 태평양 건너 오른쪽에 오도록 +360
    "중국": (116.4, 39.9), "일본": (139.7, 35.7), "대만": (121.5, 25.0), "홍콩": (114.2, 22.3),
    "몽골": (106.9, 47.9), "베트남": (105.8, 21.0), "태국": (100.5, 13.7), "필리핀": (121.0, 14.6),
    "말레이시아": (101.7, 3.1), "싱가포르": (103.8, 1.3), "인도네시아": (106.8, -6.2),
    "오스트레일리아": (151.2, -33.9), "미국": (-118.2 + 360, 34.0), "캐나다": (-123.1 + 360, 49.3),
    "영국": (-0.1, 51.5), "프랑스": (2.3, 48.9), "독일": (13.4, 52.5), "러시아(연방)": (37.6, 55.8),
}


def hero_html(flows, ticker, kpis, colors, period_label):
    """flows: [(국가, 최근12개월 관광객)], ticker: [(통화, 값, YoY%)], kpis: [(라벨, 숫자, 앞글자, 접미사, 소수자리, 보조, 톤)]"""
    pts = [{"n": n, "v": int(v), "x": GEO[n][0], "y": GEO[n][1], "c": colors.get(n, "#9fb3c8")}
           for n, v in flows if n in GEO]
    tick = "".join(
        f'<span class="tk"><b>{c}</b> {v:,.2f} <i class="{"up" if y > 0 else "dn"}">{"▲" if y > 0 else "▼"} {abs(y):.1f}%</i></span>'
        for c, v, y in ticker)
    kp = "".join(
        f'<div class="k" style="animation-delay:{0.15 * i + 0.3:.2f}s"><div class="kl">{lab}</div>'
        f'<div class="kv {tone}">{pre}<span class="cu" data-to="{val}" data-dec="{dec}">0</span>{suf}</div>'
        f'<div class="ks">{sub}</div></div>'
        for i, (lab, val, pre, suf, dec, sub, tone) in enumerate(kpis))
    return f"""
<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:Pretendard,'Malgun Gothic',sans-serif;background:transparent;color:#fff}}
.hero{{position:relative;height:330px;border-radius:22px;overflow:hidden;
  background:linear-gradient(125deg,#071a33,#0d2f5c 45%,#13447f);}}
.hero:before{{content:"";position:absolute;inset:-40%;background:
  radial-gradient(40% 35% at 70% 40%,rgba(37,125,224,.35),transparent 70%),
  radial-gradient(30% 30% at 25% 70%,rgba(0,184,148,.18),transparent 70%);
  animation:aur 18s ease-in-out infinite alternate}}
@keyframes aur{{to{{transform:translate(6%,-4%) rotate(8deg)}}}}
canvas{{position:absolute;inset:0;width:100%;height:100%}}
.copy{{position:absolute;left:34px;top:30px;max-width:520px;z-index:2;text-shadow:0 2px 12px rgba(7,26,51,.6)}}
.ey{{font-size:12.5px;letter-spacing:.14em;color:#9cc3f5;font-weight:700}}
h1{{font-size:36px;font-weight:800;letter-spacing:-.03em;margin:8px 0 10px;line-height:1.2}}
h1 em{{font-style:normal;background:linear-gradient(90deg,#8fd0ff,#7cf0cf);-webkit-background-clip:text;color:transparent}}
p{{font-size:15px;line-height:1.65;color:#d5e3f5}}
p b{{color:#fff}}
.legend{{position:absolute;right:22px;top:16px;font-size:11.5px;color:#a9bfd9;z-index:2}}
.tape{{position:absolute;left:0;right:0;bottom:0;height:38px;background:rgba(3,12,26,.55);
  border-top:1px solid rgba(255,255,255,.08);overflow:hidden;z-index:2}}
.tw{{display:flex;gap:34px;white-space:nowrap;position:absolute;top:10px;animation:mq 40s linear infinite;font-size:13px;color:#c8d6e8}}
.tw b{{color:#fff;font-weight:700}} .tw i{{font-style:normal;font-weight:700;margin-left:4px}}
.up{{color:#5fe0a8}} .dn{{color:#ff8a8a}}
@keyframes mq{{from{{transform:translateX(0)}}to{{transform:translateX(-50%)}}}}
.kr{{display:grid;grid-template-columns:repeat({len(kpis)},1fr);gap:12px;margin-top:14px}}
.k{{background:#fff;border:1px solid #E6E9EE;border-radius:16px;padding:14px 16px;color:#111827;
  position:relative;opacity:0;transform:translateY(10px);animation:up .6s cubic-bezier(.2,.7,.2,1) forwards}}
.k:after{{content:"";position:absolute;left:0;right:0;top:34px;border-top:1.5px dashed #E6E9EE}}
.kl{{font-size:12px;color:#6B7280;font-weight:700;height:24px}}
.kv{{font-size:25px;font-weight:800;letter-spacing:-.02em;margin-top:8px}}
.kv.up{{color:#0f7a3d}} .kv.dn{{color:#c2342b}}
.ks{{font-size:12px;color:#6B7280;margin-top:2px}}
@keyframes up{{to{{opacity:1;transform:none}}}}
</style></head><body>
<div class="hero">
  <canvas id="c"></canvas>
  <div class="copy">
    <div class="ey">KRW × TOURISM · 외국인 관광객 마케팅 담당자를 위한 대시보드</div>
    <h1>원화가 싸지면,<br><em>외국인이 더 올까?</em></h1>
    <p>"원화 약세 = 관광객 증가"라는 통념을 25개국·142개월 공식 통계로 검증했습니다.<br>
    단순 비교의 '효과'는 착시였고, 환율은 <b>'일본 대신 한국을 고를지'</b>에 작동하는 <b>경향</b>만 보였습니다(코로나 전).</p>
  </div>
  <div class="legend">선 굵기 = {period_label} 관광객 수 · 실제 데이터</div>
  <div class="tape"><div class="tw">{tick}{tick}</div></div>
</div>
<div class="kr">{kp}</div>
<script>
const P={json.dumps(pts, ensure_ascii=False)};
const cv=document.getElementById('c'),cx=cv.getContext('2d');let W,H,dpr=window.devicePixelRatio||1;
const SEOUL={{x:127.0,y:37.5}};
function size(){{W=cv.clientWidth;H=cv.clientHeight;cv.width=W*dpr;cv.height=H*dpr;cx.setTransform(dpr,0,0,dpr,0,0)}}
size();
// 서울 중심 방사형 배치: 방향은 실제 방위, 거리는 제곱근으로 압축(가까운 아시아 국가가 겹치지 않게)
function rel(p){{let dx=p.x-SEOUL.x;dx=((dx+540)%360)-180;dx*=Math.cos((p.y+SEOUL.y)/2*Math.PI/180);
  const dy=p.y-SEOUL.y;return {{a:Math.atan2(dy,dx),d:Math.hypot(dx,dy)}}}}
const DMAX=Math.max(...P.map(p=>rel(p).d));
let S;
function pr(p){{const q=rel(p),R=Math.min(H*0.40,W*0.17),r=R*(0.28+0.72*Math.sqrt(q.d/DMAX));
  return {{x:S.x+Math.cos(q.a)*r*2.0,y:S.y-Math.sin(q.a)*r}}}}
const vmax=Math.max(...P.map(p=>p.v));
const LBL=[...P].sort((a,b)=>b.v-a.v).slice(0,8).map(p=>p.n);
S={{x:W*0.73,y:H*0.45}};
const arcs=P.map((p,i)=>{{const a=pr(p);const mx=(a.x+S.x)/2,my=(a.y+S.y)/2-Math.hypot(a.x-S.x,a.y-S.y)*0.28;
  return {{...p,a,m:{{x:mx,y:my}},w:0.6+Math.sqrt(p.v/vmax)*4.2,t:Math.random(),sp:0.0016+Math.random()*0.0018,d:i*0.06}}}});
// 배경 별/격자 점
const dots=[...Array(140)].map(()=>({{x:Math.random(),y:Math.random(),r:Math.random()*1.2+0.2,a:Math.random()}}));
function bz(a,m,b,t){{const u=1-t;return {{x:u*u*a.x+2*u*t*m.x+t*t*b.x,y:u*u*a.y+2*u*t*m.y+t*t*b.y}}}}
let T=0;
function draw(){{T+=1;cx.clearRect(0,0,W,H);
  dots.forEach(d=>{{d.a+=0.01;cx.fillStyle=`rgba(160,200,255,${{0.15+0.15*Math.sin(d.a)}})`;cx.beginPath();cx.arc(d.x*W,d.y*H,d.r,0,7);cx.fill()}});
  const grow=Math.min(1,T/90);
  arcs.forEach(r=>{{const g=Math.max(0,Math.min(1,grow*1.6-r.d));
    cx.strokeStyle=r.c+'55';cx.lineWidth=r.w;cx.lineCap='round';cx.beginPath();
    for(let k=0;k<=40*g;k++){{const q=bz(r.a,r.m,S,k/40);k?cx.lineTo(q.x,q.y):cx.moveTo(q.x,q.y)}}cx.stroke();
    cx.fillStyle=r.c;cx.beginPath();cx.arc(r.a.x,r.a.y,2.2+r.w*0.5,0,7);cx.fill();
    if(LBL.includes(r.n)){{cx.fillStyle='rgba(220,232,248,.9)';cx.font='600 11px Pretendard,sans-serif';cx.fillText(r.n,r.a.x+6,r.a.y+4)}}
    if(g>=1){{r.t+=r.sp;if(r.t>1)r.t=0;
      for(let j=0;j<10;j++){{const tt=r.t-j*0.012;if(tt<0)continue;const q=bz(r.a,r.m,S,tt);
        cx.fillStyle=`rgba(255,255,255,${{0.9-j*0.09}})`;cx.beginPath();cx.arc(q.x,q.y,Math.max(0.6,2.4-j*0.2),0,7);cx.fill()}}}}
  }});
  const pulse=(T%90)/90;cx.strokeStyle=`rgba(124,240,207,${{1-pulse}})`;cx.lineWidth=2;cx.beginPath();cx.arc(S.x,S.y,6+pulse*22,0,7);cx.stroke();
  cx.fillStyle='#7cf0cf';cx.beginPath();cx.arc(S.x,S.y,5,0,7);cx.fill();
  cx.fillStyle='#fff';cx.font='800 13px Pretendard,sans-serif';cx.fillText('SEOUL',S.x+10,S.y-8);
  requestAnimationFrame(draw)}}
draw();
// KPI 카운트업
document.querySelectorAll('.cu').forEach((el,i)=>{{const to=parseFloat(el.dataset.to),dec=+el.dataset.dec;
  if(isNaN(to)){{el.textContent='–';return}}
  const t0=performance.now()+300+i*150,dur=1100;
  function f(now){{const p=Math.min(1,Math.max(0,(now-t0)/dur)),e=1-Math.pow(1-p,3),v=to*e;
    el.textContent=v.toLocaleString('ko-KR',{{minimumFractionDigits:dec,maximumFractionDigits:dec}});
    if(p<1)requestAnimationFrame(f)}}requestAnimationFrame(f)}});
</script></body></html>"""
