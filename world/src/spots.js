// 推荐站位：站在哪里、朝向（度，0 = 面向 +Z）、一个既看得到她又看得到景的机位。
export const SPOT_LIST = [
  {id: 'dial', name: '星盘', x: 0, z: 0, yaw: 0, camera: [.9, .85, 5.2], target: [0, 1.12, 0], fov: 32, note: '登场点。身后是星环，周围 6 米都是平地'},
  {id: 'terrace', name: '云海露台', x: .4, z: -24.6, yaw: -10, camera: [-.7, .02, -20.6], target: [.45, -.05, -24.6], fov: 34, note: '背后是云海和大教堂'},
  {id: 'tree', name: '星树下', x: 11.2, z: -9.4, yaw: -52, camera: [7.6, .72, -6.7], target: [11.2, .72, -9.4], fov: 38, note: '花枝垂到头顶上方'},
  {id: 'pavilion', name: '花亭', x: -21, z: 5.15, yaw: 80, camera: [-16.5, 1.0, 5.75], target: [-21, .92, 5.15], fov: 36, note: '有圆桌和椅子，适合聊天'},
  {id: 'seat', name: '晶石台', x: 19.6, z: 4.3, yaw: -64, camera: [15.9, .75, 6.1], target: [19.6, .68, 4.3], fov: 36, note: '东侧小台，长椅面向庭院'},
  {id: 'stairs', name: '长阶', x: 0, z: 25.4, yaw: 180, camera: [1.3, -.9, 30.6], target: [0, -.62, 25.4], fov: 36, note: '从这里走上长阶，迎面是星环'},
  {id: 'gate', name: '远门', x: .2, z: 42.4, yaw: 0, camera: [1.2, -.95, 37.6], target: [.2, -.68, 42.4], fov: 36, note: '南端圆台，门外是云海'},
];
