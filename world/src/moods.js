// 氛围。颜色写成显示值（sRGB），强度是线性光。两套之间可以平滑过渡：每个数都能插值。
// sky.a 朝向主光一侧，sky.b 背向主光一侧；五档从地平线以下到天顶，at 是对应的仰角（正弦）。
export const MOODS = {
  night: {
    name: '星夜', sun: {azimuth: -34, elevation: 41, show: 30}, light: {sun: ['#a6baff', .50], up: ['#4f60c6', .44], down: ['#5a56a8', .26], ao: '#3f3d78', fringe: ['#8a7bff', .08], rim: ['#a4b2ff', .30], lamp: ['#ffc98c', 1.15]},
    sky: {at: [-.05, .02, .16, .42, .95], a: ['#8d8ad8', '#7e82d6', '#4a5abd', '#28358a', '#121950'], b: ['#8a72c4', '#8c77cb', '#4b50ae', '#242d80', '#0f1545']},
    fog: {a: '#6d74cc', b: '#6362b6', density: .0060, power: 1.35, top: -3.2, depth: 9.5, mist: '#6065b8'}, stars: 1, galaxy: 1, star: ['#eef2ff', 1.25], disc: ['#f4f1ff', 1, .020], halo: ['#aeb9ff', .50], cirrus: ['#6f78d0', .30],
    cloud: {lit: '#aab3f2', mid: '#656cc0', shade: '#3b4290', rim: '#ccd4ff', haze: .55}, sea: {lit: '#8f99e4', mid: '#565eb2', shade: '#363d88'},
    water: {deep: '#20265f', tint: '#3f4aa0', spark: ['#dfe6ff', .9]}, leaf: {glow: .16}, glow: 1, motes: ['#dfe4ff', 1], petals: '#cfd0fa', shaft: ['#aab8ff', .010], meteor: 1, windK: .75,
    actor: {tint: '#e4e6ff', shade: '#b2b4e6', rim: ['#c3ccff', .55], ground: '#6b6bb5'},
  },
  dawn: {
    name: '晨光', sun: {azimuth: -38, elevation: 30, show: 11}, light: {sun: ['#ffdcc2', .86], up: ['#a9b2ee', .56], down: ['#c9a9cf', .34], ao: '#7a70b4', fringe: ['#ff9d9d', .16], rim: ['#ffe3da', .34], lamp: ['#ffd9c4', .14]},
    sky: {at: [-.05, .03, .17, .44, .95], a: ['#ffe9cf', '#ffdcc4', '#f2c0d2', '#a7abe6', '#6f86d6'], b: ['#b9b0df', '#dbb9dd', '#b3aee6', '#8a9be2', '#657fd2']},
    fog: {a: '#f3d3d8', b: '#bcb6e6', density: .0068, power: 1.30, top: -3.0, depth: 9.5, mist: '#d5c9ec'}, stars: .10, galaxy: 0, star: ['#fffaf2', .85], disc: ['#fff6e6', 1, .016], halo: ['#ffdcb8', .95], cirrus: ['#ffe4e2', .60],
    cloud: {lit: '#ffe6df', mid: '#d6bfe3', shade: '#a59fdb', rim: '#fff4ea', haze: .42}, sea: {lit: '#fbdfe0', mid: '#c9b8e4', shade: '#9c9ad8'},
    water: {deep: '#7780bd', tint: '#a6acdf', spark: ['#fff1e2', .8]}, leaf: {glow: .05}, glow: .12, motes: ['#fff0dc', .55], petals: '#fbe9f2', shaft: ['#ffd9b8', .055], meteor: 0, windK: 1,
    actor: {tint: '#fdf6f6', shade: '#c9c4e6', rim: ['#ffe9dc', .50], ground: '#b9a7d2'},
  },
  dusk: {
    name: '暮色', sun: {azimuth: -42, elevation: 25, show: 6}, light: {sun: ['#ffb4a0', .76], up: ['#8088dc', .50], down: ['#a57ab8', .32], ao: '#4f4489', fringe: ['#ff7d92', .20], rim: ['#ffc6b4', .38], lamp: ['#ffc68a', .85]},
    sky: {at: [-.05, .03, .17, .44, .95], a: ['#ffd2a0', '#ffb48e', '#e58ba4', '#8a66b4', '#3f4092'], b: ['#c58cba', '#b487c4', '#7c71c2', '#4c55ac', '#2a3585']},
    fog: {a: '#e8a6ac', b: '#927ac0', density: .0066, power: 1.32, top: -3.1, depth: 9.5, mist: '#a086c6'}, stars: .40, galaxy: .26, star: ['#fff6ee', 1.05], disc: ['#fff0d8', 1, .019], halo: ['#ffb482', .95], cirrus: ['#ffb9ae', .50],
    cloud: {lit: '#ffccbe', mid: '#b28fc8', shade: '#6f66b4', rim: '#ffe2c8', haze: .46}, sea: {lit: '#eeb6bf', mid: '#9c82c6', shade: '#6963b2'},
    water: {deep: '#574f9c', tint: '#9684c8', spark: ['#ffdcc0', .9]}, leaf: {glow: .08}, glow: .62, motes: ['#ffe4c6', .8], petals: '#f6d6e4', shaft: ['#ffbb90', .045], meteor: .4, windK: .85,
    actor: {tint: '#ffeae2', shade: '#bcaedc', rim: ['#ffccb6', .62], ground: '#9c80c2'},
  },
};
