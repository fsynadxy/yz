import * as esbuild from 'esbuild'; import fs from 'fs';
const OUT = process.argv[2] || '../../Yinxing_v1_网页预览.html';
const r = await esbuild.build({entryPoints: ['viewer.js'], bundle: true, minify: true, format: 'iife', write: false, legalComments: 'none'}); const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script'), glb = fs.readFileSync('viewer.glb').toString('base64');
fs.writeFileSync(OUT, `<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>银星 v1 网页预览</title>
<meta name="claude:search" content="银星 v1 角色模型的实时三维预览（3D character viewer）。打开后可以拖动旋转、滚轮或双指缩放，用底部按钮切换正面、侧面、背面、半身和面部机位，并开关描边、自动旋转和深色背景。画面是浅紫色长发、白色礼服与中筒靴的日系二次元卡通着色角色，单页 WebGL 模型展示。">
<style>
:root{--ink:#4a4254;--soft:#857b92;--bg:#faf8fb;--panel:rgba(255,255,255,.82);--line:#ddd4e2;--on:#4e4656;--onink:#fff}
body.dark{--ink:#ece6f1;--soft:#b3a8c0;--bg:#2b2733;--panel:rgba(56,51,66,.82);--line:#544c60;--on:#ece6f1;--onink:#2b2733}
*{box-sizing:border-box}html,body{height:100%;margin:0}body{background:var(--bg);color:var(--ink);font:15px/1.5 "PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif;overflow:hidden}
#stage{position:fixed;inset:0}#stage canvas{display:block;touch-action:none;outline:none}
header{position:fixed;left:max(20px,env(safe-area-inset-left));top:max(16px,env(safe-area-inset-top));pointer-events:none}h1{font-size:20px;font-weight:600;margin:0;letter-spacing:.06em}header p{margin:2px 0 0;font-size:13px;color:var(--soft)}
nav{position:fixed;left:50%;bottom:max(16px,env(safe-area-inset-bottom));transform:translateX(-50%);display:flex;flex-wrap:wrap;justify-content:center;gap:6px;width:max-content;max-width:calc(100vw - 24px);padding:8px;border:1px solid var(--line);border-radius:14px;background:var(--panel);backdrop-filter:blur(10px)}
button{font:inherit;font-size:14px;color:var(--ink);background:transparent;border:1px solid transparent;border-radius:9px;padding:8px 12px;min-height:40px;cursor:pointer;white-space:nowrap}button:hover{border-color:var(--line)}button:focus-visible{outline:2px solid var(--soft);outline-offset:2px}button[aria-pressed=true]{background:var(--on);color:var(--onink)}
nav hr{width:1px;height:24px;align-self:center;margin:0 4px;border:0;background:var(--line)}#load{position:fixed;inset:0;display:grid;place-items:center;color:var(--soft);pointer-events:none}
@media(max-width:640px){button{padding:7px 10px;font-size:13px}nav hr{display:none}}
</style></head><body><div id="stage"></div><header><h1>银星 v1</h1><p>实时版，278,584 面。拖动旋转，滚轮或双指缩放。</p></header><div id="load">正在载入模型…</div>
<nav aria-label="视角与显示"><button data-view="three">3/4</button><button data-view="front">正面</button><button data-view="left">左侧</button><button data-view="back">背面</button><button data-view="right">右侧</button><button data-view="bust">半身</button><button data-view="face">面部</button><hr><button id="line">描边</button><button id="spin">自动旋转</button><button id="dark">深色背景</button></nav>
<script type="application/octet-stream" id="model">${glb}</script><script>${js}</script></body></html>`);
console.log('html', (fs.statSync(OUT).size / 1e6).toFixed(2), 'MB');
