# 星垂之庭 · 银星的登场地图

云海之上的一座观星庭院。平面就是她胸前那枚长臂四角星：中心是星盘，北臂穿过星环到云海露台，南臂是长阶，东西两臂通向晶石台和花亭。
星环是空的，里面本该有一颗星；她站上星盘时，正好补上。

![登场点](renders/01_登场点_三种光照.jpg)

- 地图是一个独立的 Three.js 模块，建模、贴图、着色都由这里的代码生成，没有使用外部素材。
- 三套光照：星夜 `night`、晨光 `dawn`、暮色 `dusk`，可以平滑切换。
- 打开 `星垂之庭_网页预览.html` 就能走进去看（单文件，不联网）。里面是角色的最新实时版，可以走、跑、跳。

![跑和跳](renders/07_跑和跳.jpg)

## 接入

单位米，Y 向上，登场点在原点，角色面朝 +Z。需要 three 0.188 和 WebGL 2。`src/` 是普通 ES 模块，打包或不打包都能用，完整的最小示例在 `example/index.html`。

```js
import {createWorld} from './world/src/index.js';

const world = await createWorld({renderer, quality: 'high', mood: 'night', assets: './world/assets/'});
scene.add(world.group);

const actor = world.addActor(characterRoot);   // 影子、让开的草、环境色调、轮廓光

function frame(dt) {
  world.view.clamp(camera.position, target);   // 可选：镜头不入地、不进墙
  camera.updateMatrixWorld();
  world.update(dt, camera);
  renderer.render(scene, camera);
}
```

宿主需要保证：`renderer.toneMapping = NoToneMapping`（两边的颜色都是画好的），相机 `near` 约 0.1，`far` 不小于 150，推荐 400。更远的天空和浮岛自己处理深度，不用调大 `far`。
地图不使用 three 的灯光，场景里放灯不会影响它。渲染器不要开 `logarithmicDepthBuffer` 和 `reversedDepthBuffer`。

### createWorld 参数

| 参数 | 说明 |
|---|---|
| `renderer` | 必填，`WebGLRenderer` |
| `quality` | `high`、`medium`、`low`，建成后不能改，要换就 `dispose()` 后重建 |
| `mood` | `night`、`dawn`、`dusk` |
| `assets` | 贴图目录（以 `/` 结尾），或 `{文件名: 地址}` 对象。单文件页面传 data URI，见 `preview/build.mjs`。贴图只走 `<img>`，不用 fetch，也不生成 blob 地址 |
| `progress` | `f(0..1)`，载入进度 |

### 返回的 world

| 成员 | 说明 |
|---|---|
| `group` | 加进场景 |
| `update(dt, camera)` | 每帧调用，`dt` 单位秒。先更新好相机矩阵 |
| `spawn` | `{position, yaw, facing, flat}`。登场点与朝向，`flat` 是平地半径 6 米 |
| `spots` | 七个推荐站位：`{id, name, position, yaw, camera: {position, target, fov}, note}`。星盘、云海露台、星树下、花亭、晶石台、长阶、远门 |
| `heightAt(x, z, smooth)` | 地面高度。`smooth = true` 时台阶按斜坡算，斜坡穿过每级踏面的正中，和真实踏面最多差半级（7 厘米），用来移动身体；否则是准确的踏面高度，用来放脚 |
| `nav` | 行走与碰撞，见下 |
| `colliders` | 116 个简单碰撞体：`{type: 'cylinder', x, z, r, y0, y1}` 或 `{type: 'box', x, z, hx, hz, ry, y0, y1}`，`solid` 表示大到会挡住镜头 |
| `view` | 镜头边界：`minDistance` `maxDistance` `minPolar` `maxPolar` `near` `far` 和 `clamp(position, target)` |
| `wind` | 风，见下 |
| `light` | 灯光信息，见下 |
| `probe(x, z)` | 某处的光：`{sun, lamp}`，0 到 1。`sun = 0` 表示站在树荫或廊下 |
| `addActor(root, options)` | 角色对接，见下 |
| `setMood(name, seconds)` | 换光照，默认 2.4 秒过渡，0 为立即 |
| `mood`、`moods` | 当前光照，和 `{night: '星夜', …}` |
| `entrance(seconds, at)` | 登场演出：光沿星盘的线条散开，星环逐颗点亮，银星亮一下。返回 Promise，`at(0..1)` 每帧回调，用来控制她什么时候出现 |
| `dispose()` | 释放全部几何、贴图、着色器，并还原角色材质 |

### 角色对接

角色是无光照卡通材质，明暗已经画好，所以场景不会给她打光，只做三件事：

- **影子**：地面、台阶、桥、水面的着色器会算出她的影子和脚下的接触阴影，不增加绘制调用。形状是一个下宽上窄的锥，默认值按裙摆和长发调过。
- **色调**：给 `MeshBasicMaterial` 和 `MeshMatcapMaterial` 叠上环境色、脚边的地面反光、灯下的暖色和逆光的轮廓光，站到树荫里会慢慢变暗。`actor.remove()` 或 `world.dispose()` 之后材质恢复原样。
- **草和花**会在她脚边让开。

```js
const actor = world.addActor(root, {radius: .42, top: .14, height: 1.62, shadow: 1, contact: .5, tone: true, amount: 1});
```

`root` 的世界坐标在脚底。跳起来时把 `root` 抬高就行，影子会自己离开脚边、留在地上。`radius`、`top` 是影子下端和上端的半径，`amount` 是色调强度，`tone: false` 只要影子不改材质。同时最多两个角色。
自定义着色器（描边、自己的卡通材质）可以直接用 `ACTOR_GLSL.fragment` 里的 `worldTone()`，参数在 `actor.u`；也可以只读 `world.light` 自己处理。

场景主光方向与她身上画好的光一致：来自观看者的左上方，三套光照的方位角在 -34° 到 -42° 之间，她画好的主光约 -25°。角色转身后身上的明暗跟着转，这一点场景没法修正。

### 风

```js
const w = world.wind.at(x, z, {});   // {x, y, z} 米每秒，gust 0..1，speed
world.wind.dir                       // 单位方向
world.wind.strength                  // 总强度，随时间缓慢变化
```

阵风是沿风向移动的波，草和花用的是同一个公式，所以一阵风先吹弯远处的草，再吹到她的头发。`preview/hero.js` 里有把它接到角色头发和布料物理上的例子。

### 灯光信息

`world.light` 里的颜色都是活的，换光照时跟着变（线性空间）：`direction` 指向光源，`color` 主光，`sky` `ground` 上下环境光，`shade` 遮蔽处的颜色，`tint` `tintShade` 建议乘在角色上的亮处与阴影色调，`rim` 轮廓光，`bounce` 地面反光，`fog` 雾色，`lamp` 灯色，`lamps` 灯的位置。

### 行走与碰撞

```js
const [x, z] = world.nav.slide(ax, az, bx, bz, .35);   // 从 a 移动到 b，遇到障碍贴着滑过去，速度再快也不会穿墙
world.nav.walkable(x, z, .35);                         // 能不能站
world.nav.resolve(x, z, .35);                          // 推回最近的可站位置
world.nav.path(ax, az, bx, bz, .35);                   // 绕开水池和墙的路线 [[x, z], …]，走不到时为 null
world.nav.free(x, z);                                  // 离最近障碍还有几米，负数表示不能站
```

`nav.field` 是整张距离图（`nx` × `nz`，每格 `cell` = 0.25 米，左上角 `origin`），可以交给别的物理或寻路使用。

## 走、跑、跳

网页预览里的角色由四个互不依赖的小文件驱动，正式接入时可以整套拿走，也可以只拿一层：

| 文件 | 负责 |
|---|---|
| `preview/mover.js` | 她在哪里、多快、什么状态。只用 `world.nav.slide` 和 `world.heightAt`，不碰画面。`drive(x, z, run)` 按方向走或跑，`follow(path, run)` 沿 `nav.path` 的路线走，`jump()` 跳，`update(dt)` |
| `preview/gait.js` | 步态：每只脚此刻该在哪里、脚掌翘多高，骨盆、躯干、手臂怎么跟。只有数学 |
| `preview/hero.js` | 把上面两层装到骨骼上：动作文件里的待机、挥手、行礼、转身在下面，走跑跳在上面现场算，腿用两段式反向动力学 |
| `preview/sim.js` `physics.js` | 头发、布料、坠饰。`physics.js` 取自 `tools/viewer/physics.js`，为了走跑跳改了四处，见文件开头 |

- 走 1.4、跑 3.5 米每秒，有腾空；起跑约 0.7 秒，急停约 0.6 秒、滑出 1 米，掉头先减速再转。台阶上自动放慢到一步一级，跑的时候一步两级。
- 跳：下蹲、起跳、腾空、落地缓冲，重力按真实的 9.81，跳高 0.52 米，跑动跳跨出约 2.3 米。空中只能稍微改变方向，出不了可走区域。
- 踩下的脚固定在世界坐标里，直到抬起；下一步的落脚点提前半步在世界里选好，台阶上会挪到整只脚都踩得下的位置。
- 跳起来时头发和衣摆只感受到一部分上下起伏（`hero.js` 里的 `CALM`），否则落下时前发会翻到脸上。
- 预览的操控：摇杆推到外圈或按住 Shift 是跑，空格是跳，触屏右下角有「跑」和「跳」两个按钮。

![台阶与掉头](renders/08_台阶与掉头.jpg)

`node dev/motion.mjs` 在真实页面里逐帧量她。帧间隔照真机的样子来，长短不齐；用整齐的 1/60 秒量，会漏掉真机上的抖动。

| 动作 | 头部最快（度每秒） | 脚：陷入、悬空（毫米） | 滑步（米每秒） | 外摆抖动 | 短裙抖动 |
|---|---|---|---|---|---|
| 待机 | 2.2 | 0、0 | 0 | 0 | 0 |
| 走 | 37 | 0、0 | 0.03 | 0.21（修正前 1.28） | 0.03（0.49） |
| 跑 | 78 | 0、0 | 0.01 | 0.28（3.21） | 0.07（1.23） |
| 急停 | 70 | 0、1 | 0.00 | 0.17（0.92） | 0.03（0.07） |
| 掉头 | 326（身体在转） | 0、4 | 0.10 | 0.36（3.20） | 0.11（1.11） |
| 原地跳、跑动跳 | 43、79 | 1、0 | 0.06 | 0.20、0.22（0.46、2.98） | 0.08、0.11（0.11、1.43） |
| 走上、走下台阶 | 38、38 | 0、3 | 0.03 | 0.18、0.26（0.91、1.11） | 0.04、0.04（0.35、0.30） |
| 跑上、跑下台阶 | 108、90 | 0、2 | 0.02 | 0.26、0.27（2.36、2.75） | 0.09、0.08（0.72、0.78） |

抖动是布料相对腰部的速度在相邻两帧之间的变化（米每秒，均方根），括号里是修正前。裙摆在真机上抽搐有两个来源：

- 物理按固定步长走，而真机一帧有长有短，一帧里会走一步、两步或三步，等于她忽快忽慢。现在每一帧都均分成几步（`sim.js` 的 `update`）。
- 外摆和短裙、腿、地板的接触在大动作下会弹跳、翻边、翻面。改法写在 `physics.js` 开头。

## 性能

数字是在无显卡的浏览器里沿可走区域随机取一百多个机位量出来的，只能说明画了多少，**没有在真实的 iPad 或手机上测过帧率**。预览里的角色另有 22.9 万面（原实时版 32.9 万面，打包时减面）。她的动作和物理在这台服务器的处理器上每帧约 3 毫秒，物理每秒算 120 步，低画质时降到 60 步。

| 画质 | 地图三角面（最重的机位） | 绘制调用 | 贴图与阴影图约占显存 | 建议像素比上限 |
|---|---|---|---|---|
| 高 | 20.4 万 | 37 | 135 MB | 2 |
| 中 | 18.1 万 | 37 | 85 MB | 1.75 |
| 低 | 14.0 万 | 33 | 35 MB | 1.5 |

- 静态建筑按区域并成 13 个网格；草、花、叶、星屑、花瓣都是实例化。
- 晶花近处是真模型，远处换成贴图片；草只画镜头周围一圈，近密远疏。
- 阴影图每换一次光照只拍一张，平时只查表。没有后期处理，光晕是画出来的。
- 预览按实际帧时间自动降低分辨率，再不够就降一档画质；在设置里打开「显示帧数」可以看到。

## 目录与重建

| 路径 | 内容 |
|---|---|
| `src/index.js` | 入口，三套画质档 |
| `src/layout.js` | 平面布局、高度、边界。地形、建筑、植物、碰撞都从这里取同一份数据 |
| `src/architecture.js` `terrain.js` `flora.js` `water.js` `backdrop.js` `air.js` | 建筑、地面、植物、水、远景、空气中的光与粒子 |
| `src/moods.js` | 光照的全部颜色与强度。加一套只需要再写一组数 |
| `src/materials.js` `glsl.js` | 着色器 |
| `src/nav.js` `wind.js` `actor.js` `spots.js` | 行走与镜头、风、角色对接、站位 |
| `assets/` | 贴图，由 `bake/` 里的 Python 脚本画出来，共约 2.2 MB |
| `src/ao.js` `assets/floor.webp` | 烘好的环境遮蔽 |
| `preview/` | 网页预览的源码与打包：`main.js` 页面，`pack.mjs` 压角色，`build.mjs` 合成单文件，其余见「走、跑、跳」 |
| `example/` | 不打包的最小接入示例 |
| `tools/test-nav.mjs` `test-move.mjs` `test-overlap.mjs` | 行走、寻路、镜头；步态、跑跳、出界；有没有两层石面叠在同一高度（真机上会闪） |
| `dev/motion.mjs` `flicker.mjs` `e2e.mjs` | 在真实页面里逐帧量动作和布料；镜头挪动不到半毫米时画面有没有变；模拟触摸和键盘操作整个页面 |

```bash
cd world && npm i
npm test            # 行走、碰撞、步态、跑跳自检，不需要浏览器
npm run test:page   # 在页面里量动作、试操作，需要 Playwright 和 Chromium
npm run build       # 打包单文件网页预览
npm run bake:ao     # 改过布局或建筑之后重烘遮蔽，约 20 秒
python bake/cloud.py    # 重画某一组贴图，需要 numpy scipy numba pillow
```

改布局先动 `src/layout.js`，然后重烘遮蔽。忘了重烘时控制台会提示，画面只是少一层暗部，不会出错。

## 来源

- 几何、贴图、着色器、天空、云、星图全部由本目录的脚本生成，没有使用任何外部模型、图片或字体。
- 运行时依赖 three（MIT）。网页预览另用 meshoptimizer 的解码器（MIT）；three-mesh-bvh（MIT）只在离线烘焙时使用。
- 预览里的角色读取自本仓库的 `export/Yinxing_v1_realtime.glb` 和 `tools/viewer/physics.json`，打包时减面、缩小贴图，并把动作从样条改成线性关键帧（样条的切线在压缩时会被破坏，头部会抽搐）。原文件没有改动。

## 还没有做到

- 没有真机帧率，见上。
- 走、跑、跳是现场算出来的，不是动捕也不是手调动画：手指、表情不跟着变化，没有侧身步和后退步，也没有跑累了的起伏。
- 动作很急时（原地急转、落地那一刻）外摆的内衬和飘带仍可能有几帧轻微穿插；减面后的角色比原版更容易出现。跑下台阶时外摆末端会稍微没进踏面，它碰的是斜面，不是一级一级的台阶。
- 上下台阶只对这里的规则台阶调过；草坡上脚掌不会跟着坡面倾斜。
- 角色的影子是一个柔和的锥形，不是她的真实轮廓；水里没有她的倒影。
- 建筑只能从外面看和穿行，没有室内。远处的大教堂和浮岛是背景，走不到。
- 坐到椅子上、和道具互动还没有做，桌椅的位置在 `src/architecture.js` 的 `pavilion()`。
- 没有环境声音，也没有脚步声。
