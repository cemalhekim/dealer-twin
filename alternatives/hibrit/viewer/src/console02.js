import * as THREE from "three";
export function retrofit(
  scene,
  { outline, box, cyl, M, std, uvFlat, feltTexture },
) {
  const sort = typeof H03 !== "undefined" && H03;
  const shape = new THREE.Shape();
  shape.moveTo(0.98, 0);
  shape.lineTo(0.98, 0.08);
  shape.absarc(0, 0.08, 0.98, 0, Math.PI, false);
  shape.lineTo(-0.98, 0);
  shape.closePath();
  const seat = new THREE.Path();
  seat.moveTo(-0.072, 0.352);
  seat.lineTo(0.002, 0.352);
  seat.lineTo(0.002, 0.448);
  seat.lineTo(-0.072, 0.448);
  seat.closePath();
  shape.holes.push(seat);
  const felt = new THREE.Mesh(
    uvFlat(new THREE.ShapeGeometry(shape, 80)),
    new THREE.MeshStandardMaterial({ map: feltTexture(), roughness: 0.95 }),
  );
  felt.receiveShadow = true;
  scene.add(felt);
  function slab(s, z, depth, mat) {
    const g = new THREE.ExtrudeGeometry(s, {
      depth,
      bevelEnabled: false,
      curveSegments: 80,
    });
    const mesh = new THREE.Mesh(g, mat);
    mesh.position.z = z;
    mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  }
  slab(shape, -0.016, 0.0158, M.accent);
  slab(outline(0.98, 0), -0.046, 0.03, M.wood).position.y = 0.08;
  scene.add(
    box(2.1, 0.08, 0.06, M.wood, 0, 0.04, -0.049),
    box(1.96, 0.08, 0.003, M.dark, 0, 0.04, -0.0175),
  );
  const rail = new THREE.Mesh(
    new THREE.TorusGeometry(1.01, 0.04, 24, 128, Math.PI),
    M.wood,
  );
  rail.position.set(0, 0.08, -0.016);
  scene.add(rail);
  scene.add(
    cyl(0.145, 0.74, M.dark, 0, 0.36, -0.416),
    cyl(0.38, 0.026, M.dark, 0, 0.36, -0.799),
  );
  scene.add(
    box(0.074, 0.096, 0.013, M.pit, -0.035, 0.4, -0.0095),
    cyl(0.002, 0.355, M.steel, 0, 0.176, -0.008, "y"),
  );
  const graphite = std(0x46525b, 0.32, 0.6);
  scene.add(box(0.65, 0.46, 0.032, graphite, -0.135, -0.231, -0.016));
  const extra = new THREE.Group();
  scene.add(extra);
  scene.userData.rear = extra;
  for (const x of [-0.426, 0.154, 0.905]) {
    for (const y of [-0.092, -0.426]) {
      (x > 0.8 ? extra : scene).add(
        box(
          0.048,
          0.048,
          x > 0.8 ? 0.56 : 0.748,
          graphite,
          x,
          y,
          x > 0.8 ? -0.5 : -0.406,
        ),
        cyl(0.042, 0.032, M.dark, x, y, -0.796),
      );
    }
    (x > 0.8 ? extra : scene).add(
      box(0.052, 0.39, 0.046, graphite, x, -0.259, -0.65),
    );
  }
  for (const y of [-0.092, -0.426])
    extra.add(box(1.36, 0.046, 0.048, graphite, 0.24, y, -0.244));
  if (typeof H04 !== "undefined" && H04) return;
  scene.add(
    box(0.74, 0.49, 0.01, M.pit, 0.57, -0.225, -0.215),
    box(
      0.74,
      sort ? 0.014 : 0.02,
      0.21,
      M.clear,
      0.57,
      sort ? -0.463 : -0.46,
      -0.105,
    ),
    box(0.74, 0.02, 0.131, M.clear, 0.57, 0.01, -0.1445),
  );
  for (const x of [0.21, 0.93]) {
    scene.add(
      box(0.02, 0.45, 0.21, M.clear, x, -0.225, -0.105),
      box(0.02, 0.45, 0.004, M.accent, x, -0.225, -0.002),
    );
  }
  scene.add(
    box(
      0.74,
      sort ? 0.014 : 0.02,
      0.004,
      M.accent,
      0.57,
      sort ? -0.463 : -0.46,
      -0.002,
    ),
    box(0.18, 0.014, 0.025, M.dark, 0.57, -0.478, -0.142),
  );
  for (const x of [-0.075, 0.075])
    for (const y of [-0.205, -0.055]) {
      scene.add(cyl(0.007, 0.005, M.steel, x, y, 0.016));
    }
}
