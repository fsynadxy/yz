// 把全部静态构件建出来。网页和离线烘焙（tools/bake-ao.mjs）用同一份代码，顶点顺序一致，烘好的遮蔽才对得上。
import {Kit} from './geo.js';
import * as arch from './architecture.js';
import * as land from './terrain.js';
import * as flora from './flora.js';

/** [name, bake AO, casts a shadow, sways] */
export const PARTS = [['庭心', 1, 1], ['星环', 1, 1], ['垂星', 0, 1, 1], ['露台', 1, 1], ['长阶', 1, 1], ['残廊', 1, 1], ['花亭', 1, 1], ['灯', 1, 1], ['星树', 1, 1], ['地面', 0, 0], ['崖壁', 0, 0], ['石与晶', 1, 1], ['木', 0, 1]];
export function build() {
  const K = {}, kit = (name, ...f) => { const k = K[name] = new Kit(); f.forEach(q => q(k)); }; let tips, bushes;
  kit('庭心', arch.court); kit('星环', arch.ring); kit('垂星', arch.pendants); kit('露台', arch.north); kit('长阶', arch.south); kit('残廊', arch.arcade); kit('花亭', arch.pavilion, arch.seat); kit('灯', arch.lamps);
  kit('星树', k => { tips = flora.starTree(k); }); kit('地面', k => land.ground(k)); kit('崖壁', k => land.cliff(k)); kit('石与晶', k => land.rocks(k), land.gems); kit('木', k => { bushes = flora.shrubs(k); }); return {kits: K, tips, bushes, crown: flora.crown(tips)};
}
