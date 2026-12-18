#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 starrail_warp.py 抓到的跃迁记录渲染成单文件可视化网页。

用法:
    py warp_report.py                       # 自动取 ~/.starrail_warp 下最新的 warp_*.json
    py warp_report.py --uid <UID>           # 多账号时指定账号
    py warp_report.py --data <json> --out <html>
    py warp_report.py --open                # 生成后用默认浏览器打开

产物是一个自包含 HTML（内联 CSS/JS/数据），双击即可看，不需要联网、不需要本地服务器。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

# ------------------------------------------------------------------ 数据

def pick_data_file(explicit: str | None, uid: str | None = None) -> Path:
    """定位数据文件：显式指定 > 指定 UID > ~/.starrail_warp 下最新的 warp_*.json。"""
    if explicit:
        p = Path(explicit)
        if not p.is_file():
            raise SystemExit(f"找不到数据文件：{p}")
        return p
    root = Path.home() / ".starrail_warp"
    if uid:
        p = root / f"warp_{uid}.json"
        if not p.is_file():
            others = [f.stem[len("warp_"):] for f in sorted(root.glob("warp_*.json"))]
            raise SystemExit(
                f"没有 UID {uid} 的数据。已保存的账号：{'、'.join(others) or '无'}")
        return p
    files = sorted(root.glob("warp_*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
    if not files:
        raise SystemExit(f"{root} 下没有 warp_*.json，先跑一次 starrail_warp.py")
    if len(files) > 1:
        uids = [f.stem[len("warp_"):] for f in files]
        print(f"本地有 {len(files)} 个账号：{'、'.join(uids)}")
        print(f"默认用最近更新的 UID {files[0].stem[len('warp_'):]}，"
              f"要换账号加 --uid <UID>")
    return files[0]


def load_payload(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    # 只保留有记录的卡池，页面不需要空池
    pools = {k: v for k, v in data.items() if v}
    if not pools:
        raise SystemExit(f"{path} 里没有跃迁记录")
    uid = ""
    for recs in pools.values():
        if recs:
            uid = str(recs[0].get("uid", ""))
            break
    # 掐掉页面用不到的字段，减小体积（id/name/rank_type/time/gacha_type 足够）
    slim = {
        k: [{f: r.get(f) for f in ("id", "name", "item_type", "rank_type", "time", "gacha_type")}
            for r in v]
        for k, v in pools.items()
    }
    return {
        "uid": uid,
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source": path.name,
        "pools": slim,
    }


# ------------------------------------------------------------------ 模板

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>跃迁档案 · UID __UID__</title>
<style>
:root{
  --bg:#070a12; --panel:rgba(255,255,255,.035); --line:rgba(255,255,255,.075);
  --txt:#e9edf7; --muted:#8b96ad; --gold:#f2c46d; --violet:#a78bfa; --slate:#5b6780;
  --blue:#6ea8fe; --pink:#f472b6; --sky:#7dd3fc;
}
*{box-sizing:border-box}
html,body{margin:0}
body{
  background:var(--bg); color:var(--txt); overflow-x:hidden;
  font-family:"Segoe UI","Microsoft YaHei",system-ui,-apple-system,sans-serif;
  -webkit-font-smoothing:antialiased;
}
.bg{position:fixed;inset:0;z-index:0;pointer-events:none;
  background:
    radial-gradient(900px 520px at 12% -8%, rgba(110,168,254,.16), transparent 62%),
    radial-gradient(760px 420px at 88% -4%, rgba(244,114,182,.12), transparent 62%),
    radial-gradient(900px 600px at 50% 112%, rgba(242,196,109,.07), transparent 60%);
}
#stars{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden}
.star{position:absolute;border-radius:50%;background:#fff}

.wrap{position:relative;z-index:1;max-width:1180px;margin:0 auto;padding:0 24px 72px}
header{padding:58px 0 26px}
.eyebrow{font-size:11px;letter-spacing:.24em;color:var(--gold);opacity:.8}
h1{font-size:clamp(34px,5vw,54px);margin:12px 0 10px;letter-spacing:-.02em;font-weight:700;
  background:linear-gradient(180deg,#fff 15%,#f2c46d 135%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--muted);font-size:14px}
.sub b{color:#dfe6f5;font-weight:600}
.sub .dot{margin:0 8px;opacity:.4}

.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:16px}
.kpi{position:relative;overflow:hidden;border:1px solid var(--line);border-radius:16px;padding:18px 18px 15px;
  background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.022))}
.kpi::after{content:'';position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(140px 70px at 100% 0,rgba(242,196,109,.13),transparent 70%)}
.kpi .k{font-size:11px;letter-spacing:.12em;color:var(--muted)}
.kpi .v{font-size:34px;font-weight:650;letter-spacing:-.02em;margin:8px 0 2px;font-variant-numeric:tabular-nums}
.kpi .v small{font-size:14px;font-weight:500;color:var(--muted);margin-left:4px}
.kpi .c{font-size:12px;color:#78849b}

.card{border:1px solid var(--line);border-radius:18px;padding:20px 22px;background:var(--panel);
  backdrop-filter:blur(6px)}
.card h2{font-size:12px;font-weight:600;letter-spacing:.16em;color:var(--muted);margin:0 0 4px}
.card .hint{font-size:12px;color:#6b768c;margin:0 0 16px}
.stack{display:grid;gap:16px}
.row2{display:grid;grid-template-columns:1fr 1.15fr;gap:16px}

.chips{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.chip{border:1px solid var(--line);background:rgba(255,255,255,.03);color:#a9b3c7;
  border-radius:999px;padding:6px 13px;font-size:12px;cursor:pointer;transition:.16s}
.chip:hover{background:rgba(255,255,255,.07);color:#e9edf7}
.chip.on{background:rgba(242,196,109,.14);border-color:rgba(242,196,109,.45);color:#f2c46d}

.poolrow{display:grid;grid-template-columns:104px 1fr;gap:14px;align-items:center;padding:11px 0;
  border-top:1px solid rgba(255,255,255,.05)}
.poolrow:first-child{border-top:none;padding-top:2px}
.poolname{font-size:13px;color:#cfd8ea}
.bar{height:14px;border-radius:7px;overflow:hidden;display:flex;background:rgba(255,255,255,.045)}
.seg{height:100%}
.poolmeta{grid-column:2;font-size:11px;color:#75819a;margin-top:-8px;font-variant-numeric:tabular-nums}
.legend{display:flex;gap:16px;margin:2px 0 14px;font-size:11px;color:#8b96ad}
.legend i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:6px}

table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;font-weight:500;font-size:11px;letter-spacing:.1em;color:#6b768c;padding:0 12px 10px;
  border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:11px 12px;border-bottom:1px solid rgba(255,255,255,.04);font-variant-numeric:tabular-nums;color:#c7d0e2}
tbody tr:hover td{background:rgba(255,255,255,.025)}
tbody tr:last-child td{border-bottom:none}
.name5{color:var(--gold);font-weight:600}
.badge{display:inline-block;font-size:11px;padding:2px 8px;border-radius:6px;color:#8b96ad;
  background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.06)}
.pity{color:#dfe6f5}
.pity small{color:#6b768c}
.empty{padding:34px 0;text-align:center;color:#6b768c;font-size:13px}

svg{display:block;width:100%;height:auto}
.mk{cursor:pointer}
.tip{position:fixed;z-index:9;pointer-events:none;opacity:0;transform:translate(-50%,-130%);
  background:rgba(12,16,26,.96);border:1px solid rgba(242,196,109,.35);border-radius:10px;
  padding:8px 11px;font-size:12px;line-height:1.55;color:#e9edf7;white-space:nowrap;
  box-shadow:0 12px 30px rgba(0,0,0,.55);transition:opacity .12s}
.tip b{color:var(--gold)}
footer{margin-top:26px;color:#5f6a80;font-size:11.5px;line-height:1.9;text-align:center}

@media (max-width:900px){
  .kpis{grid-template-columns:repeat(2,1fr)}
  .row2{grid-template-columns:1fr}
  header{padding-top:40px}
  .card{padding:16px}
  table{font-size:12px}
  th,td{padding-left:8px;padding-right:8px}
}
</style>
</head>
<body>
<div class="bg"></div><div id="stars"></div>
<div class="tip" id="tip"></div>

<div class="wrap">
  <header>
    <div class="eyebrow">HONKAI: STAR RAIL · WARP ARCHIVE</div>
    <h1>跃迁档案</h1>
    <div class="sub">
      UID <b>__UID__</b><span class="dot">·</span><span id="span"></span>
      <span class="dot">·</span>生成于 __GENERATED__
    </div>
  </header>

  <section class="kpis" id="kpis"></section>

  <div class="stack">
    <section class="card">
      <h2>累计抽卡曲线</h2>
      <p class="hint">横轴为时间，纵轴为累计抽数；金色标记是五星出货点，悬停看详情</p>
      <div class="chips" id="chips"></div>
      <svg id="curve" viewBox="0 0 1000 320" role="img" aria-label="累计抽卡曲线"></svg>
    </section>

    <div class="row2">
      <section class="card">
        <h2>卡池构成</h2>
        <p class="hint">各卡池抽数，按稀有度拆分</p>
        <div class="legend">
          <span><i style="background:var(--gold)"></i>5★</span>
          <span><i style="background:var(--violet)"></i>4★</span>
          <span><i style="background:var(--slate)"></i>3★</span>
        </div>
        <div id="pools"></div>
      </section>

      <section class="card">
        <h2>月度抽卡节奏</h2>
        <p class="hint">每月抽数，颜色区分卡池</p>
        <svg id="monthly" viewBox="0 0 700 300" role="img" aria-label="月度抽卡节奏"></svg>
      </section>
    </div>

    <section class="card">
      <h2>五星战绩</h2>
      <p class="hint" id="goldline"></p>
      <div style="overflow-x:auto">
        <table>
          <thead><tr>
            <th>时间</th><th>卡池</th><th>名称</th><th>类型</th><th>该池第几金</th><th>垫了</th>
          </tr></thead>
          <tbody id="goldbody"></tbody>
        </table>
      </div>
    </section>
  </div>

  <footer>
    数据来自官方 getGachaLog 接口（__SOURCE__）· 全部在本地生成，未上传任何服务器<br>
    全部卡池平均每金 __MEAN__ 抽 · 角色池 __ROLE__ 抽（理论期望约 62.5，保底 90）
  </footer>
</div>

<script>
const DATA = __DATA__;
const POOLS = ["角色活动跃迁","光锥活动跃迁","群星跃迁（常驻）","角色联动跃迁","光锥联动跃迁","始发跃迁（新手）"];
const SHORT = {"角色活动跃迁":"角色活动","光锥活动跃迁":"光锥活动","群星跃迁（常驻）":"常驻",
               "角色联动跃迁":"角色联动","光锥联动跃迁":"光锥联动","始发跃迁（新手）":"新手"};
const COLOR = {"角色活动跃迁":"#6ea8fe","光锥活动跃迁":"#7dd3fc","群星跃迁（常驻）":"#f2c46d",
               "角色联动跃迁":"#f472b6","光锥联动跃迁":"#c084fc","始发跃迁（新手）":"#94a3b8"};
const RARITY = {"5":"#f2c46d","4":"#a78bfa","3":"#5b6780"};

const fmt = n => n.toLocaleString("zh-CN");
const esc = s => String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/"/g,"&quot;");
const ts = s => new Date(s.replace(" ","T")).getTime();
const mmdd = t => { const d = new Date(t); return String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0"); };

// ---------- 整理数据 ----------
const byPool = {};
POOLS.forEach(p => { if (DATA[p]) byPool[p] = DATA[p].slice().sort((a,b) => Number(a.id) - Number(b.id)); });

// recs 直接复用 byPool 里的同一批对象（不再拷贝），
// 这样后面在 byPool 上打的 pity / ord 标记，recs 这边也能读到
const recs = [];
Object.keys(byPool).forEach(p => byPool[p].forEach(r => { r.pool = p; recs.push(r); }));
recs.sort((a,b) => a.time === b.time ? (Number(a.id) - Number(b.id)) : (a.time < b.time ? -1 : 1));

// 每个卡池内部标注：这一抽是该池第几抽（pity），五星额外记录「该池第几金」
const PITY_SINCE = {};
Object.keys(byPool).forEach(p => {
  let since = 0, gold = 0;
  byPool[p].forEach(r => {
    since += 1;
    r.pity = since;
    if (r.rank_type === "5") { gold += 1; r.ord = gold; since = 0; }
  });
  PITY_SINCE[p] = since;
});

const golds = recs.filter(r => r.rank_type === "5");
const total = recs.length;
const spanText = recs.length ? recs[0].time.slice(0,10) + " — " + recs[recs.length-1].time.slice(0,10) : "无数据";
const meanPity = golds.length ? (golds.reduce((s,r) => s + r.pity, 0) / golds.length) : 0;
// 角色池单独统计（保底 90、有软保底，和 62.5 的理论期望才是同一口径）
const roleGolds = golds.filter(r => r.pool === "角色活动跃迁");
const roleMean = roleGolds.length ? (roleGolds.reduce((s,r) => s + r.pity, 0) / roleGolds.length) : 0;

// ---------- 星空背景 ----------
(function stars(){
  let seed = 20261116;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const frag = document.createDocumentFragment();
  for (let i = 0; i < 110; i++) {
    const s = document.createElement("span");
    const size = (rnd() * 1.5 + 0.4).toFixed(2);
    s.className = "star";
    s.style.cssText = "left:" + (rnd()*100).toFixed(2) + "%;top:" + (rnd()*100).toFixed(2) +
      "%;width:" + size + "px;height:" + size + "px;opacity:" + (0.12 + rnd()*0.5).toFixed(2);
    frag.appendChild(s);
  }
  document.getElementById("stars").appendChild(frag);
})();

// ---------- KPI ----------
function renderKPIs(){
  const rolePoolPity = PITY_SINCE["角色活动跃迁"] || 0;
  const cards = [
    {k:"总抽数", v:fmt(total), c:"跨 " + new Set(recs.map(r => r.time.slice(0,7))).size + " 个月"},
    {k:"五星", v:golds.length, c:"综合金率 " + (total ? (golds.length/total*100).toFixed(2) : "0.00") + "%"},
    {k:"平均每金", v:meanPity.toFixed(1), c:"角色池 " + roleMean.toFixed(1) + " · 期望约 62.5"},
    {k:"角色池垫数", v:rolePoolPity, c:"距 90 保底还差 " + Math.max(0, 90 - rolePoolPity) + " 抽"}
  ];
  document.getElementById("kpis").innerHTML = cards.map(c =>
    '<div class="kpi"><div class="k">'+c.k+'</div><div class="v">'+c.v+'</div><div class="c">'+c.c+'</div></div>'
  ).join("");
}

// ---------- 卡池构成 ----------
function renderPools(){
  const names = POOLS.filter(p => byPool[p] && byPool[p].length);
  const max = Math.max.apply(null, names.map(p => byPool[p].length));
  document.getElementById("pools").innerHTML = names.map(p => {
    const list = byPool[p];
    const c = {"5":0,"4":0,"3":0};
    list.forEach(r => { c[r.rank_type] = (c[r.rank_type] || 0) + 1; });
    const wPool = n => (n / max * 100).toFixed(2);      // 条形总宽：相对最大的池
    const wSeg = n => (n / list.length * 100).toFixed(2); // 段内比例：相对本池总数
    const segs = ["5","4","3"].map(k => c[k] ?
      '<div class="seg" style="width:'+wSeg(c[k])+'%;background:'+RARITY[k]+';opacity:'+(k==="5"?1:.82)+
      (k==="5"?';min-width:3px':'')+'"></div>' : "").join("");
    const rate = (c["5"] / list.length * 100).toFixed(2);
    return '<div class="poolrow"><div class="poolname">'+SHORT[p]+'</div>' +
      '<div class="bar" style="width:'+wPool(list.length)+'%;min-width:8px">'+segs+'</div>' +
      '<div class="poolmeta">'+list.length+' 抽 · 5★ '+c["5"]+' · 金率 '+rate+'%</div></div>';
  }).join("");
}

// ---------- 累计曲线 ----------
let active = "all";
const filtered = () => active === "all" ? recs : recs.filter(r => r.pool === active);

function niceMax(n){
  const step = n <= 40 ? 10 : n <= 120 ? 25 : n <= 400 ? 50 : 100;
  return Math.max(step, Math.ceil(n / step) * step);
}

function renderCurve(){
  const svg = document.getElementById("curve");
  const list = filtered();
  if (!list.length) { svg.innerHTML = '<text x="500" y="160" text-anchor="middle" fill="#6b768c" font-size="13">该卡池暂无记录</text>'; return; }

  const W = 1000, H = 320, P = {l:50, r:24, t:22, b:36};
  const t0 = ts(list[0].time), t1 = ts(list[list.length-1].time);
  const span = Math.max(1, t1 - t0);
  const X = t => P.l + (t - t0) / span * (W - P.l - P.r);
  const vmax = niceMax(list.length);
  const Y = v => H - P.b - v / vmax * (H - P.t - P.b);

  let g = "";
  for (let i = 0; i <= 5; i++) {
    const v = vmax * i / 5, y = Y(v).toFixed(1);
    g += '<line x1="'+P.l+'" x2="'+(W-P.r)+'" y1="'+y+'" y2="'+y+'" stroke="rgba(255,255,255,.06)"/>';
    g += '<text x="'+(P.l-10)+'" y="'+(Number(y)+4)+'" text-anchor="end" fill="#5f6a80" font-size="11">'+Math.round(v)+'</text>';
  }
  for (let i = 0; i <= 4; i++) {
    const t = t0 + span * i / 4, x = X(t).toFixed(1);
    g += '<line x1="'+x+'" x2="'+x+'" y1="'+P.t+'" y2="'+(H-P.b)+'" stroke="rgba(255,255,255,.035)"/>';
    g += '<text x="'+x+'" y="'+(H-P.b+20)+'" text-anchor="middle" fill="#5f6a80" font-size="11">'+mmdd(t)+'</text>';
  }

  let path = "M" + X(t0).toFixed(1) + "," + Y(0).toFixed(1);
  let marks = "";
  list.forEach((r, i) => {
    const x = X(ts(r.time)), y = Y(i + 1);
    path += " L" + x.toFixed(1) + "," + y.toFixed(1);
    if (r.rank_type === "5") {
      const tip = esc(r.name) + "|" + r.time + "|" + r.pity + "|" + r.pool;
      marks += '<g class="mk" data-tip="'+tip+'">' +
        '<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="10" fill="rgba(242,196,109,.14)"/>' +
        '<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="4.3" fill="'+RARITY["5"]+'" stroke="#0b0f18" stroke-width="1.6"/></g>';
    }
  });
  const lastX = X(ts(list[list.length-1].time)).toFixed(1);
  const area = path + " L" + lastX + "," + Y(0).toFixed(1) + " L" + X(t0).toFixed(1) + "," + Y(0).toFixed(1) + " Z";

  svg.innerHTML =
    '<defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">' +
    '<stop offset="0" stop-color="#6ea8fe" stop-opacity=".28"/>' +
    '<stop offset="1" stop-color="#6ea8fe" stop-opacity="0"/></linearGradient></defs>' +
    g + '<path d="'+area+'" fill="url(#fill)"/>' +
    '<path d="'+path+'" fill="none" stroke="#9ec1ff" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>' +
    marks;
}

// ---------- 月度节奏 ----------
function renderMonthly(){
  const svg = document.getElementById("monthly");
  // 连续月份：中间没抽卡的月份也要占位，否则时间轴会被压缩、节奏被误读
  const months = (function(){
    if (!recs.length) return [];
    const a = recs[0].time.slice(0,7).split("-").map(Number);
    const b = recs[recs.length-1].time.slice(0,7).split("-").map(Number);
    const out = []; let y = a[0], m = a[1];
    while (y < b[0] || (y === b[0] && m <= b[1])) {
      out.push(y + "-" + String(m).padStart(2, "0"));
      if (++m > 12) { m = 1; y++; }
    }
    return out;
  })();
  const rows = months.map(m => {
    const row = {m:m, total:0, parts:{}};
    recs.forEach(r => {
      if (r.time.slice(0,7) === m) { row.total++; row.parts[r.pool] = (row.parts[r.pool] || 0) + 1; }
    });
    return row;
  });

  const W = 700, H = 300, P = {l:38, r:12, t:18, b:34};
  const vmax = niceMax(Math.max.apply(null, rows.map(r => r.total).concat([1])));
  const Y = v => H - P.b - v / vmax * (H - P.t - P.b);
  const slot = (W - P.l - P.r) / rows.length;
  const bw = Math.min(30, slot * 0.58);

  let g = "";
  for (let i = 0; i <= 5; i++) {
    const v = vmax * i / 5, y = Y(v).toFixed(1);
    g += '<line x1="'+P.l+'" x2="'+(W-P.r)+'" y1="'+y+'" y2="'+y+'" stroke="rgba(255,255,255,.06)"/>';
    g += '<text x="'+(P.l-8)+'" y="'+(Number(y)+4)+'" text-anchor="end" fill="#5f6a80" font-size="10">'+Math.round(v)+'</text>';
  }

  let bars = "";
  rows.forEach((row, i) => {
    const cx = P.l + slot * (i + 0.5);
    let acc = 0;
    const parts = POOLS.filter(p => row.parts[p]).map(p => ({p:p, n:row.parts[p]}));
    parts.forEach(part => {
      const h = part.n / vmax * (H - P.t - P.b);
      const y = H - P.b - (acc + part.n) / vmax * (H - P.t - P.b);
      acc += part.n;
      bars += '<rect x="'+(cx-bw/2).toFixed(1)+'" y="'+y.toFixed(1)+'" width="'+bw.toFixed(1)+
        '" height="'+Math.max(1.2, h).toFixed(1)+'" rx="2.5" fill="'+COLOR[part.p]+'" opacity=".9"/>';
    });
    const tip = row.m + "|" + row.total + "|" + parts.map(x => SHORT[x.p] + " " + x.n).join("，");
    bars += '<rect class="mk" data-tip="'+esc(tip)+'" x="'+(cx-slot/2).toFixed(1)+'" y="'+P.t+'" width="'+slot.toFixed(1)+
      '" height="'+(H-P.t-P.b)+'" fill="transparent"/>';
    bars += '<text x="'+cx.toFixed(1)+'" y="'+(H-P.b+18)+'" text-anchor="middle" fill="#5f6a80" font-size="10">'+row.m.slice(2)+'</text>';
  });

  svg.innerHTML = g + bars;
}

// ---------- 五星表 ----------
function renderTable(){
  const list = filtered().filter(r => r.rank_type === "5").slice().reverse();
  const body = document.getElementById("goldbody");
  const line = document.getElementById("goldline");
  if (!list.length) {
    body.innerHTML = '<tr><td colspan="6"><div class="empty">该卡池还没有五星记录</div></td></tr>';
    line.textContent = "当前筛选范围内没有五星";
    return;
  }
  const avg = (list.reduce((s,r) => s + r.pity, 0) / list.length).toFixed(1);
  line.textContent = "共 " + list.length + " 金 · 平均 " + avg + " 抽出一金";
  body.innerHTML = list.map(r =>
    "<tr>" +
    "<td>" + r.time + "</td>" +
    '<td><span class="badge" style="color:' + COLOR[r.pool] + ';border-color:' + COLOR[r.pool] + '33">' + SHORT[r.pool] + "</span></td>" +
    '<td class="name5">' + esc(r.name) + "</td>" +
    "<td>" + (r.item_type || "-") + "</td>" +
    "<td>" + (r.ord || "-") + "</td>" +
    '<td class="pity">' + r.pity + ' <small>抽</small></td>' +
    "</tr>"
  ).join("");
}

// ---------- 筛选 ----------
function renderChips(){
  const opts = [{k:"all", label:"全部", n:total}].concat(
    POOLS.filter(p => byPool[p] && byPool[p].length).map(p => ({k:p, label:SHORT[p], n:byPool[p].length}))
  );
  document.getElementById("chips").innerHTML = opts.map(o =>
    '<button class="chip' + (o.k === active ? " on" : "") + '" data-k="' + esc(o.k) + '">' +
    o.label + " " + o.n + "</button>"
  ).join("");
}
document.getElementById("chips").addEventListener("click", e => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  active = btn.dataset.k;
  renderChips(); renderCurve(); renderTable();
});

// ---------- tooltip ----------
const tip = document.getElementById("tip");
document.addEventListener("mouseover", e => {
  const el = e.target.closest("[data-tip]");
  if (!el) { tip.style.opacity = 0; return; }
  const parts = el.dataset.tip.split("|");
  if (parts.length === 4) {
    tip.innerHTML = "<b>" + parts[0] + "</b><br>" + parts[1] + "<br>垫 " + parts[2] + " 抽 · " + SHORT[parts[3]];
  } else if (parts.length === 3) {
    tip.innerHTML = "<b>" + parts[0] + "</b> · " + parts[1] + " 抽<br>" + parts[2];
  } else {
    tip.innerHTML = el.dataset.tip;
  }
  const r = el.getBoundingClientRect();
  tip.style.left = (r.left + r.width / 2) + "px";
  tip.style.top = r.top + "px";
  tip.style.opacity = 1;
});
document.addEventListener("mouseout", e => {
  if (!e.target.closest("[data-tip]")) return;
  tip.style.opacity = 0;
});

// ---------- 启动 ----------
document.getElementById("span").textContent = spanText;
renderKPIs(); renderPools(); renderChips(); renderCurve(); renderMonthly(); renderTable();
</script>
</body>
</html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="把跃迁 JSON 渲染成可视化网页")
    ap.add_argument("--data", default=None, help="warp_*.json 路径，默认取最新")
    ap.add_argument("--uid", default=None, help="按 UID 选数据（多账号时用）")
    ap.add_argument("--out", default=None, help="输出 html 路径，默认与脚本同目录 warp_report.html")
    ap.add_argument("--open", action="store_true", help="生成后打开浏览器")
    args = ap.parse_args()

    src = pick_data_file(args.data, args.uid)
    payload = load_payload(src)

    # 统计 footer 里要用的平均数（页面上也有，但 footer 是静态文字，服务端算好省事）
    per_pool = {}
    for pool, recs in payload["pools"].items():
        since = 0
        vals = []
        for r in sorted(recs, key=lambda x: int(x["id"])):
            since += 1
            if r["rank_type"] == "5":
                vals.append(since)
                since = 0
        if vals:
            per_pool[pool] = vals
    values = [v for vals in per_pool.values() for v in vals]
    mean_pity, role_mean = "-", "-"
    if values:
        mean_pity = f"{sum(values) / len(values):.1f}"
        role = per_pool.get("角色活动跃迁")
        if role:
            role_mean = f"{sum(role) / len(role):.1f}"

    html = (TEMPLATE
            .replace("__DATA__", json.dumps(payload["pools"], ensure_ascii=False).replace("</", "<\\/"))
            .replace("__UID__", payload["uid"])
            .replace("__GENERATED__", payload["generated"])
            .replace("__SOURCE__", payload["source"])
            .replace("__MEAN__", mean_pity)
            .replace("__ROLE__", role_mean))

    if args.out:
        out = Path(args.out)
    else:
        # 多账号时按 UID 分开命名，避免第二个账号把第一个的页面覆盖掉
        multi = len(list((Path.home() / ".starrail_warp").glob("warp_*.json"))) > 1
        name = f"warp_report_{payload['uid']}.html" if (multi and payload["uid"]) else "warp_report.html"
        out = Path(__file__).with_name(name)
    out.write_text(html, encoding="utf-8")
    print(f"已生成：{out}  （{len(html) / 1024:.0f} KB）")
    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
