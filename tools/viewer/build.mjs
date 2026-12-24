import * as esbuild from 'esbuild'; import fs from 'fs';
const OUT = process.argv[2] || '../../Yinxing_v1_网页预览.html';
const r = await esbuild.build({entryPoints: ['viewer.js'], bundle: true, minify: true, format: 'iife', write: false, legalComments: 'none'}); const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script'), glb = fs.readFileSync('viewer.glb').toString('base64'), skins = fs.readFileSync('skins.json', 'utf8');
fs.writeFileSync(OUT, `<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>银星 v1 网页预览</title>
<meta name="claude:search" content="银星 v1 角色模型的实时三维预览（3D character viewer）。可以拖动旋转和缩放，在部件面板里逐件穿上或取下衣物、头发和饰品，单独查看某一件，用滑杆从不带衣物的光面裸模一步步穿到完整造型，并切换上色、素模、布线、透视四种检查方式。画面是浅紫色长发、白色礼服与中筒靴的日系二次元卡通着色角色，单页 WebGL 模型展示。">
<style>
:root{--ink:#4a4254;--soft:#857b92;--bg:#faf8fb;--panel:rgba(255,255,255,.86);--line:#ddd4e2;--on:#4e4656;--onink:#fff;--off:#f0ebf3}
body.dark{--ink:#ece6f1;--soft:#b3a8c0;--bg:#2b2733;--panel:rgba(56,51,66,.88);--line:#544c60;--on:#ece6f1;--onink:#2b2733;--off:#3a3444}
*{box-sizing:border-box;min-width:0}html,body{height:100%;margin:0}body{background:var(--bg);color:var(--ink);font:15px/1.5 "PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif;overflow:hidden}
#stage{position:fixed;inset:0}#stage canvas{display:block;touch-action:none;outline:none}
header{position:fixed;left:max(20px,env(safe-area-inset-left));top:max(16px,env(safe-area-inset-top));pointer-events:none;max-width:calc(100vw - 130px)}h1{font-size:20px;font-weight:600;margin:0;letter-spacing:.06em}header p{margin:2px 0 0;font-size:13px;color:var(--soft)}
button{font:inherit;font-size:14px;color:var(--ink);background:transparent;border:1px solid transparent;border-radius:9px;padding:8px 12px;min-height:40px;cursor:pointer;white-space:nowrap}button:hover{border-color:var(--line)}button:focus-visible,input:focus-visible{outline:2px solid var(--soft);outline-offset:2px}button[aria-pressed=true]{background:var(--on);color:var(--onink)}
nav,aside,#open{border:1px solid var(--line);background:var(--panel);backdrop-filter:blur(10px)}
nav{position:fixed;left:50%;bottom:max(16px,env(safe-area-inset-bottom));transform:translateX(-50%);display:flex;flex-wrap:wrap;justify-content:center;gap:6px;width:max-content;max-width:calc(100vw - 24px);padding:8px;border-radius:14px}nav hr{width:1px;height:24px;align-self:center;margin:0 4px;border:0;background:var(--line)}
aside{position:fixed;right:max(16px,env(safe-area-inset-right));top:max(16px,env(safe-area-inset-top));width:248px;max-height:calc(100vh - 110px);overflow:auto;border-radius:14px;padding:14px}
aside h2{font-size:15px;margin:0}#steptext{margin:0 0 6px;font-size:13px;color:var(--soft)}#step{width:100%;height:28px;accent-color:var(--on);margin:0}.row{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:6px 0 10px}.row button,.modes button{border-color:var(--line)}
#list{list-style:none;margin:0;padding:0}#list li{display:grid;grid-template-columns:1fr auto;gap:4px;margin-bottom:3px}#list button{min-height:32px;padding:4px 10px;font-size:13px}#list [data-part]{text-align:left;background:var(--off);color:var(--soft)}#list [data-part][aria-pressed=true]{background:var(--on);color:var(--onink)}#list [data-part]:disabled{cursor:default}#list [data-solo]{border-color:var(--line);color:var(--soft)}#list [data-solo][aria-pressed=true]{background:var(--on);color:var(--onink)}
.modes{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin-top:10px}.modes button{padding:6px 0;min-height:36px;font-size:13px}#open{display:none;position:fixed;right:max(12px,env(safe-area-inset-right));top:max(12px,env(safe-area-inset-top));border-radius:12px;min-height:44px}
#load{position:fixed;inset:0;display:grid;place-items:center;color:var(--soft);pointer-events:none}
@media(max-width:860px){#open{display:block}aside{display:none;top:max(64px,calc(env(safe-area-inset-top) + 58px));max-height:calc(100vh - 210px)}body.panel aside{display:block}#list button{min-height:38px}}
@media(max-width:640px){aside{width:min(212px,56vw);padding:10px}#list button{padding:4px 7px;font-size:12.5px}.row button{padding:6px 4px;font-size:13px}}
@media(min-width:861px) and (max-height:760px){aside{padding:10px 12px;top:10px;max-height:calc(100vh - 88px)}#list li{margin-bottom:2px}#list button{min-height:27px;padding:2px 9px}.row{margin:2px 0 6px}.row button,.modes button{min-height:32px;padding:4px 0}.modes{margin-top:6px}#step{height:22px}}
@media(max-width:640px){nav button{padding:7px 10px;font-size:13px}nav hr{display:none}}
</style></head><body><div id="stage"></div><header><h1>银星 v1</h1><p>实时版，292,108 面。拖动旋转，滚轮或双指缩放。</p></header><div id="load">正在载入模型…</div>
<button id="open" aria-expanded="false" aria-controls="parts">部件</button>
<aside id="parts" aria-label="部件与检查方式"><h2>逐件穿着</h2><p id="steptext" aria-live="polite">全部穿上</p><input id="step" type="range" min="0" max="11" step="1" aria-label="从裸模开始穿到第几件"><div class="row"><button id="none">裸模</button><button id="all">全部穿上</button></div><ul id="list"></ul><div class="modes" role="group" aria-label="检查方式"><button data-mode="color">上色</button><button data-mode="clay">素模</button><button data-mode="wire">布线</button><button data-mode="xray">透视</button></div></aside>
<nav aria-label="视角与显示"><button data-view="three">3/4</button><button data-view="front">正面</button><button data-view="left">左侧</button><button data-view="back">背面</button><button data-view="right">右侧</button><button data-view="bust">半身</button><button data-view="face">面部</button><hr><button id="line">描边</button><button id="spin">自动旋转</button><button id="dark">深色背景</button></nav>
<script type="application/json" id="skins">${skins}</script><script type="application/octet-stream" id="model">${glb}</script><script>${js}</script></body></html>`);
console.log('html', (fs.statSync(OUT).size / 1e6).toFixed(2), 'MB');
