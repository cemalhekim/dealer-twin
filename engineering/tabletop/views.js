scene.background = new THREE.Color(0x143540);
function renderShot(at, offset, w = 1250, h = 680) {
  renderer.setPixelRatio(1);
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  camera.position.copy(P(...at)).add(P(...offset));
  camera.lookAt(P(...at));
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL("image/jpeg", 0.962);
}
function follow(time, part, shift, off) {
  applyTime(time);
  return renderShot(
    bodies[part].position.toArray().map((a, i) => a + shift[i]),
    off,
  );
}
function sweepShot(time) {
  applyTime(time);
  shotGoal(9);
  const inv = (v) => [v.x, -v.z, v.y];
  return renderShot(
    inv(camGoal.look),
    inv(camGoal.pos.clone().sub(camGoal.look)),
  );
}
window.views = {
  wrist: () => follow(2.06, "pad", [-0.054, 0, 0.053], [-0.21, -0.26, 0.158]),
  seal: () => follow(2.06, "c04", [0, 0, 0.014], [0.086, 0.092, 0.047]),
  sweep: () => sweepShot(16.41),
  dump: () => {
    applyTime(18.695);
    return renderShot([0.45, 0.035, 0.121], [-0.32, 0.154, 0.11]);
  },
};
// Report-only cutaway. Dimensions in millimetres. Covers removed for clarity.
window.views.feed = () => {
  world.visible = false;
  const g = new THREE.Group();
  g.rotation.x = -Math.PI / 2;
  g.scale.setScalar(0.001);
  scene.add(g);
  const mat = (color, metalness = 0.35, roughness = 0.38) =>
    new THREE.MeshStandardMaterial({ color, metalness, roughness });
  const base = mat(0x26384b),
    steel = mat(0xb7c9d4, 0.69),
    white = mat(0xe4ebe9),
    rim = mat(0x0d1523),
    rubber = mat(0xf07528, 0.06),
    paper = mat(0xfbf7ed, 0),
    teal = mat(0x029f90);
  function mesh(geo, m, x, y, z, parent = g) {
    const o = new THREE.Mesh(geo, m);
    o.position.set(x, y, z);
    o.castShadow = o.receiveShadow = true;
    parent.add(o);
    return o;
  }
  const block = (x, y, z, a, b, c, m, parent) =>
    mesh(
      new RoundedBoxGeometry(a, b, c, 3, Math.min(1.7, c / 4, b / 4, a / 4)),
      m,
      x,
      y,
      z,
      parent,
    );
  function rod(x, y, z, r, h, m, axis = "z", n = 48) {
    const o = mesh(new THREE.CylinderGeometry(r, r, h, n), m, x, y, z);
    if (axis === "z") o.rotation.x = Math.PI / 2;
    if (axis === "x") o.rotation.z = Math.PI / 2;
    return o;
  }
  function card(x, z, face, parent = g) {
    block(x, 0, z, 88, 63, 0.38, paper, parent);
    const o = mesh(
      new THREE.PlaneGeometry(63, 88),
      new THREE.MeshStandardMaterial({ map: cardFace(face) }),
      x,
      0,
      z + 0.21,
      parent,
    );
    o.rotation.z = Math.PI / 2;
  }
  block(0, 0, -6, 9000, 9000, 10, mat(0x681b32, 0, 0.95));
  block(0, 0, 3, 389, 93, 7, base);
  block(0, 0, 7, 387, 90, 2, steel);
  for (const x of [-189, -90, 1, 93, 189])
    for (const y of [-41, 41]) {
      rod(x, y, 8, 2.4, 1.4, steel);
      rod(x, y, 8.75, 1.3, 0.25, rim, "z", 6);
    }
  // Removable magazine with a spring follower and bottom drive roller.
  const X = -140;
  block(X, 0, 14, 100, 78, 12, base);
  block(X, 34, 105, 98, 4, 172, white);
  for (const x of [X - 46.5, X + 46.5]) {
    block(x, 0, 118, 4, 69, 151, white);
    for (const y of [-35, 35]) rod(x, y, 106, 2.4, 174, steel);
  }
  for (const y of [-32, 32]) {
    block(X, y, 24, 90, 5, 6, steel);
    block(X, y, 36, 90, 6, 3, base);
    rod(X, y, 29, 5, 7, base, "y");
  }
  rod(X, 0, 29, 4, 78, steel, "y");
  for (const y of [-16, 16]) rod(X, y, 29, 11, 23, rubber, "y");
  for (let i = 0; i < 104; i++)
    block(X, 0, 40.5 + i * 1.06, 88, 63, 1.03, i % 13 === 0 ? steel : paper);
  block(X, 0, 153, 89, 64, 5, teal);
  block(X, 0, 193, 101, 77, 6, base);
  for (const x of [X - 24, X + 24]) {
    rod(x, 0, 175, 3, 40, steel);
    const pts = Array.from(
      { length: 260 },
      (_, i) =>
        new THREE.Vector3(
          x + 10 * Math.cos(i * 0.17),
          10 * Math.sin(i * 0.17),
          155 + (i * 35) / 259,
        ),
    );
    mesh(
      new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 260, 1.35, 10),
      steel,
      0,
      0,
      0,
    );
  }
  // Buffer, rotating guide and open pickup bed.
  for (const x of [-46, 136]) {
    block(x, 0, 22, 90, 72, 27, base);
    block(x, 0, 37.5, 90, 69, 4.6, steel);
    for (const y of [-34, 34]) block(x, y, 41, 90, 3, 4, teal);
  }
  card(-46, 40.1, "6♠");
  card(136, 40.1, "A♦");
  block(182, 0, 40, 3, 69, 5, rubber);
  for (const x of [-83, -9, 98]) block(x, 36, 44, 7, 5, 72, steel);
  block(6, 37, 44, 188, 4, 70, base);
  block(-81, 0, 51, 9, 71, 7, base);
  block(-81, -33, 45, 7, 5, 6, rubber);
  const rotor = new THREE.Group();
  g.add(rotor);
  rotor.position.set(45, 0, 40);
  rotor.rotation.x = 1.19;
  card(0, 0, "K♥", rotor);
  for (const y of [-33, 33]) block(0, y, 0, 89, 3, 6, rubber, rotor);
  for (const x of [-42, 42]) {
    block(x, 0, 0, 4, 68, 6, steel, rotor);
    const hoop = mesh(
      new THREE.TorusGeometry(35, 1.6, 16, 96),
      steel,
      45 + x,
      0,
      40,
    );
    hoop.rotation.y = Math.PI / 2;
    for (const y of [-26, 26]) {
      rod(45 + x, y, 10, 4, 6, rim, "x");
      block(45 + x, y, 10, 9, 12, 5, base);
    }
  }
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, {
    left: -0.29,
    right: 0.29,
    top: 0.29,
    bottom: -0.29,
  });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.bias = -0.00009;
  camera.zoom = 1.61;
  return renderShot([-0.009, 0, 0.088], [0.202, -0.6, 0.203], 2050, 1050);
};
