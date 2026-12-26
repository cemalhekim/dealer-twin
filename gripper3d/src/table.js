import * as THREE from "three";
// ------------------------------------------------------------------ textures
function canvasTex(w, h, draw) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

const RED = new Set(["♥", "♦"]);
function cardFace(label) {
  const rank = label.slice(0, -1);
  const suit = label.slice(-1);
  return canvasTex(256, 358, (g, w, h) => {
    g.fillStyle = "#fbfaf6";
    g.fillRect(0, 0, w, h);
    g.strokeStyle = "#c9c4b8";
    g.lineWidth = 4;
    g.strokeRect(6, 6, w - 12, h - 12);
    g.fillStyle = RED.has(suit) ? "#c8102e" : "#111";
    g.textAlign = "center";
    for (let i = 0; i < 2; i++) {
      g.save();
      if (i) {
        g.translate(w, h);
        g.rotate(Math.PI);
      }
      g.font = "900 84px Helvetica";
      g.fillText(rank, 49, 80, 86);
      g.font = "bold 60px Georgia";
      g.fillText(suit, 49, 133);
      g.restore();
    }
    const n = Number(rank);
    if (n >= 2 && n <= 10) {
      const rows = n <= 3 ? n : n <= 5 ? 2 : n <= 8 ? 3 : 4;
      const xs = n <= 3 ? [128] : [106, 150];
      g.font = "48px Georgia, serif";
      function pip(x, y) {
        g.save();
        g.translate(x, y);
        if (y > 180) g.rotate(Math.PI);
        g.fillText(suit, 0, 16);
        g.restore();
      }
      for (const x of xs) for (let i = 0; i < rows; i++) pip(x, 65 + (i * 228) / (rows - 1));
      if (n === 5 || n === 9) pip(128, 179);
      if (n === 7 || n === 8 || n === 10) pip(128, 115);
      if (n === 8 || n === 10) pip(128, 243);
    } else {
      g.font = "128px Georgia";
      g.fillText(suit, 128, 220);
    }
  });
}
const cardBack = canvasTex(256, 358, (g, w, h) => {
  g.fillStyle = "#fbfaf6";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#ab1534";
  g.fillRect(14, 14, w - 28, h - 28);
  g.save();
  g.beginPath();
  g.rect(18, 18, w - 36, h - 36);
  g.clip();
  g.strokeStyle = "rgba(255,255,255,0.35)";
  g.lineWidth = 3;
  for (let i = -h; i < w + h; i += 18) {
    g.beginPath();
    g.moveTo(i, 14);
    g.lineTo(i + h, h);
    g.stroke();
    g.beginPath();
    g.moveTo(i, h - 14);
    g.lineTo(i + h, 0);
    g.stroke();
  }
  g.restore();
  g.strokeStyle = "#f1e4be";
  g.lineWidth = 2;
  g.strokeRect(21, 21, w - 42, h - 42);
  g.translate(w / 2, h / 2);
  for (const s of [-1, 1]) {
    g.save();
    g.translate(0, s * 58);
    for (let i = 0; i < 16; i++) {
      g.rotate(Math.PI / 8);
      g.beginPath();
      g.ellipse(0, 0, 22, 55, 0, 0, Math.PI * 2);
      g.stroke();
    }
    g.restore();
  }
});
const cardEdge = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.6 });
const backMat = new THREE.MeshBasicMaterial({ map: cardBack, toneMapped: false });

const feltTex = canvasTex(1024, 1024, (g, w, h) => {
  g.fillStyle = "#490320";
  g.fillRect(0, 0, w, h);
  const img = g.getImageData(0, 0, w, h);
  for (let i = 0; i < img.data.length; i += 4) {
    const n = (Math.random() - 0.5) * 22;
    img.data[i] += n;
    img.data[i + 1] += n;
    img.data[i + 2] += n;
  }
  g.putImageData(img, 0, 0);
});
feltTex.wrapS = feltTex.wrapT = THREE.RepeatWrapping;
feltTex.repeat.set(3, 3);

const rollerTex = canvasTex(256, 64, (g, w, h) => {
  g.fillStyle = "#cf5723";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#8e3915";
  for (let x = 0; x < w; x += 64) g.fillRect(x, 0, 3, h);
});

// ------------------------------------------------------------------ table (visual only; the physics felt is the plane z = 0)
function buildTable(META) {
  const g = new THREE.Group();
  const shape = new THREE.Shape();
  const R = 0.98;
  shape.moveTo(-R, -0.12);
  shape.absarc(0, -0.12, R, Math.PI, 0, true);
  shape.lineTo(R, -0.12);
  shape.lineTo(-R, -0.12);
  const opening = (x0,y0,x1,y1) => {
    const path = new THREE.Path();
    path.moveTo(x0,y0); path.lineTo(x1,y0); path.lineTo(x1,y1);
    path.lineTo(x0,y1); path.closePath();
    return path;
  };
  const [ox,oy] = META.origin || [];
  const slide = META.layout === "slide";
  if(META.central)shape.holes.push(slide ? opening(ox-.034,oy-.232,ox+.034,oy+.0465) : opening(ox-.046,oy-.034,ox+.046,oy+.034));
  const felt = new THREE.Mesh(
    new THREE.ExtrudeGeometry(shape, { depth: 0.03, bevelEnabled: false, curveSegments: 96 }),
    new THREE.MeshStandardMaterial({ map: feltTex, roughness: 0.97, bumpMap: feltTex, bumpScale: 0.00012 }),
  );
  felt.position.z = -0.03;
  felt.receiveShadow = true;
  g.add(felt);
  if(META.central){
    const solid = felt.geometry;
    shape.holes = [slide ? opening(ox-.036,oy-.245,ox+.30,oy+.06) : opening(ox-.272,oy-.094,ox+.076,oy+.30)];
    const section = new THREE.ExtrudeGeometry(shape, {depth:.03,bevelEnabled:false,curveSegments:96});
    g.userData.section = active => {
      felt.geometry = active ? section : solid;
      ink.visible = !active;
    };
  }
  // padded rail
  const rail = new THREE.Mesh(
    new THREE.TorusGeometry(R + 0.03, 0.04, 20, 120, Math.PI),
    new THREE.MeshStandardMaterial({ color: 0xd3af90, roughness: 0.55 }),
  );
  rail.position.set(0, -0.12, 0.0);
  rail.castShadow = rail.receiveShadow = true;
  g.add(rail);
  for (const [radius, z] of [
    [0.978, 0.022],
    [1.042, 0.022],
  ]) {
    const seam = new THREE.Mesh(
      new THREE.TorusGeometry(radius, 0.0017, 8, 180, Math.PI),
      new THREE.MeshStandardMaterial({ color: 0xc19654, metalness: 0.63, roughness: 0.34 }),
    );
    seam.position.set(0, -0.12, z + 0.003);
    g.add(seam);
  }
  // dealer-side apron
  const apron = new THREE.Mesh(
    new THREE.BoxGeometry(2 * R + 0.14, 0.08, 0.06),
    new THREE.MeshStandardMaterial({ color: 0xd3af90, roughness: 0.6 }),
  );
  apron.position.set(0, -0.16, -0.033);
  g.add(apron);
  const print = canvasTex(4096, 2048, (ctx, w, h) => {
    ctx.translate(w / 2, 0);
    ctx.scale(2048, 2048);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    function arc(str, r, angle, size, color, weight = 500) {
      ctx.fillStyle = color;
      // Measure at texture resolution so narrow letters and spaces keep their proportions.
      const pixels = 2048;
      ctx.save();
      ctx.scale(1 / pixels, 1 / pixels);
      ctx.font = `${weight} ${size * pixels}px Helvetica, Arial, sans-serif`;
      const chars = Array.from(str);
      const widths = chars.map((ch) => ctx.measureText(ch).width);
      const total = widths.reduce((a, b) => a + b, 0);
      const radius = r * pixels;
      const scale = Math.min(1, (angle * radius) / (total + size * pixels * 0.045 * (chars.length - 1)));
      const gap = (angle * radius - total * scale) / (chars.length - 1);
      let cursor = (-angle * radius) / 2;
      chars.forEach((ch, i) => {
        const width = widths[i] * scale;
        ctx.save();
        ctx.rotate(-(cursor + width / 2) / radius);
        ctx.scale(scale, 1);
        ctx.fillText(ch, 0, radius);
        ctx.restore();
        cursor += width + gap;
      });
      ctx.restore();
    }
    const gold = "#ffbb65",
      white = "#ffe9de";
    arc("BLACKJACK PAYS 3 TO 2", 0.504, 1.19, 0.029, white, 650);
    arc("Dealer must draw to 16 and stand on all 17s", 0.531, 1.19, 0.018, white);
    arc("♦   INSURANCE PAYS 2 TO 1   ♦", 0.56, 1.12, 0.019, gold, 700);
    ctx.strokeStyle = "#de9166";
    ctx.lineWidth = 0.0011;
    for (const r of [0.545, 0.575]) {
      ctx.beginPath();
      ctx.arc(0, 0, r, Math.PI / 2 - 0.65, Math.PI / 2 + 0.65);
      ctx.stroke();
    }
    for (let i = -3; i <= 3; i++) {
      ctx.save();
      ctx.rotate((i * 23 * Math.PI) / 180);
      ctx.translate(0, 0.745);
      ctx.strokeStyle = "#d99599";
      ctx.beginPath();
      ctx.arc(0, 0, 0.048, 0, 2 * Math.PI);
      ctx.stroke();
      arc("BET BEHIND", 0.063, 1.5, 0.012, white);
      ctx.fillStyle = gold;
      ctx.font = "600 .012px Helvetica";
      ctx.fillText("PP", -0.063, 0);
      ctx.fillText("21+3", 0.071, 0);
      ctx.restore();
    }
  });
  const ink = new THREE.Mesh(
    new THREE.PlaneGeometry(2, 1),
    new THREE.MeshBasicMaterial({ map: print, transparent: true, depthWrite: false, opacity: 0.9 }),
  );
  ink.rotation.z = Math.PI;
  ink.position.set(0, 0.5, 0.00004);
  g.add(ink);
  // Soft contact falloff around the floor mounts, beneath the cast shadows.
  const shade = canvasTex(128, 128, (ctx) => {
    const fade = ctx.createRadialGradient(64, 64, 15, 64, 64, 64);
    fade.addColorStop(0, "#000d");
    fade.addColorStop(1, "#0000");
    ctx.fillStyle = fade;
    ctx.fillRect(0, 0, 128, 128);
  });
  for (const [x, y, w, h] of [
    [0, -0.1, 0.25, 0.25],
    ...(META.central ? [] : [[...META.shoe.pos, 0.158, 0.175]]),
    ...(META.slider ? [] : [[0.45, 0.035, 0.23, 0.25]]),
  ]) {
    const shadow = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ map: shade, transparent: true, depthWrite: false, opacity: 0.73 }),
    );
    shadow.position.set(x, y, 0.00006);
    g.add(shadow);
  }
  return g;
}
// A single indexed blank shared by the deck. Separate the two printed
// surfaces from the cut edge so the radius does not distort the artwork.
let blank;
function cardBlank(a, b, c) {
  if (blank) return blank;
  const r = 0.003,
    points = [];
  for (let corner = 0; corner < 4; corner++) {
    const x = (corner === 0 || corner === 3 ? 1 : -1) * (a - r);
    const y = (corner < 2 ? 1 : -1) * (b - r);
    for (let i = 0; i <= 7; i++) {
      const angle = (Math.PI / 2) * (corner + i / 7);
      points.push([x + r * Math.cos(angle), y + r * Math.sin(angle)]);
    }
  }
  const n = points.length,
    pos = [],
    uv = [],
    idx = [];
  blank = new THREE.BufferGeometry();
  for (const z of [c, -c]) {
    const base = pos.length / 3,
      start = idx.length;
    pos.push(0, 0, z);
    uv.push(0.5, 0.5);
    points.forEach(([x, y], i) => {
      pos.push(x, y, z);
      uv.push(0.5 + (z > 0 ? x : -x) / (2 * a), 0.5 + y / (2 * b));
      const j = base + 1 + i,
        k = base + 1 + ((i + 1) % n);
      if (z > 0) idx.push(base, j, k);
      else idx.push(base, k, j);
    });
    blank.addGroup(start, n * 3, z > 0 ? 0 : 1);
  }
  const start = idx.length,
    edge = pos.length / 3;
  points.forEach(([x, y], i) => {
    pos.push(x, y, c, x, y, -c);
    uv.push(0, 1, 0, 0);
    const j = edge + i * 2,
      k = edge + ((i + 1) % n) * 2;
    idx.push(j, j + 1, k, k, j + 1, k + 1);
  });
  blank.addGroup(start, 6 * n, 2);
  blank.setIndex(idx);
  blank.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  blank.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  blank.computeVertexNormals();
  return blank;
}

export { canvasTex, cardFace, cardEdge, backMat, rollerTex, cardBlank, buildTable, cardBack, RED, feltTex };
