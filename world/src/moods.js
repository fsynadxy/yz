// 氛围。颜色写成显示值（sRGB），强度是线性光。两套之间可以平滑过渡：每个数都能插值。
// sky.a 朝向主光一侧，sky.b 背向主光一侧；五档从地平线以下到天顶，at 是对应的仰角（正弦）。
export const MOODS = {
  night: {
    name: '星夜', sun: {azimuth: -34, elevation: 41, show: 30}, light: {sun: ['#a6baff', .50], up: ['#4f60c6', .44], down: ['#5a56a8', .26], ao: '#3f3d78', fringe: ['#8a7bff', .08], rim: ['#a4b2ff', .30], lamp: ['#ffc98c', 1.15]},
    sky: {at: [-.05, .02, .16, .42, .95], a: ['#8d8ad8', '#7e82d6', '#4a5abd', '#28358a', '#121950'], b: ['#6a69be', '#7672c8', '#444eac', '#242e80', '#101648']},
    fog: {a: '#6d74cc', b: '#5d60b4', density: .0060, power: 1.35, top: -3.2, depth: 9.5, mist: '#6065b8'}, stars: 1, galaxy: 1, star: ['#eef2ff', 1.25], disc: ['#f4f1ff', 1, .020], halo: ['#aeb9ff', .50], cirrus: ['#6f78d0', .30],
    cloud: {lit: '#aab3f2', mid: '#656cc0', shade: '#3b4290', rim: '#ccd4ff', haze: .55}, sea: {lit: '#8f99e4', mid: '#565eb2', shade: '#363d88'},
    water: {deep: '#20265f', tint: '#3f4aa0', spark: ['#dfe6ff', .9]}, leaf: {glow: .16}, glow: 1, motes: ['#dfe4ff', 1], petals: '#cfd0fa', windK: .75,
    actor: {tint: '#e4e6ff', shade: '#b2b4e6', rim: ['#c3ccff', .55], ground: '#6b6bb5'},
  },
  dawn: {
    name: '晨光', sun: {azimuth: -38, elevation: 30, show: 11}, light: {sun: ['#ffdcc2', .86], up: ['#a9b2ee', .56], down: ['#c9a9cf', .34], ao: '#7a70b4', fringe: ['#ff9d9d', .16], rim: ['#ffe3da', .34], lamp: ['#ffd7a0', .30]},
    sky: {at: [-.05, .03, .17, .44, .95], a: ['#ffe9cf', '#ffdcc4', '#f2c0d2', '#a7abe6', '#6f86d6'], b: ['#b9b0df', '#dbb9dd', '#b3aee6', '#8a9be2', '#657fd2']},
    fog: {a: '#f3d3d8', b: '#bcb6e6', density: .0068, power: 1.30, top: -3.0, depth: 9.5, mist: '#d5c9ec'}, stars: .10, galaxy: 0, star: ['#fffaf2', .85], disc: ['#fff6e6', 1, .016], halo: ['#ffdcb8', .95], cirrus: ['#ffe4e2', .60],
    cloud: {lit: '#ffe6df', mid: '#d6bfe3', shade: '#a59fdb', rim: '#fff4ea', haze: .42}, sea: {lit: '#fbdfe0', mid: '#c9b8e4', shade: '#9c9ad8'},
    water: {deep: '#7780bd', tint: '#a6acdf', spark: ['#fff1e2', .8]}, leaf: {glow: .05}, glow: .12, motes: ['#fff0dc', .55], petals: '#fbe9f2', windK: 1,
    actor: {tint: '#fdf6f6', shade: '#c9c4e6', rim: ['#ffe9dc', .50], ground: '#b9a7d2'},
  },
};
