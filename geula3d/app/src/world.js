// Full 3D Jerusalem / Bnei Brak open-world city builder

import * as THREE from '../vendor/three.module.min.js';
import { H_ROADS, LAUNDRY_COLORS, V_ROADS, WORLD_HALF_X, WORLD_HALF_Z } from './config.js';
import {
  buildBusShelter,
  buildFountain,
  buildFurnitureItem,
  buildStreetLamp,
  buildTree,
} from './models.js';
import {
  createAsphaltTexture,
  createAwningTexture,
  createCurbTexture,
  createPlazaTileTexture,
  createRugTexture,
  createSidewalkTexture,
  createSignTexture,
  createSolarPanelTexture,
  createStoneFacadeTexture,
} from './textures.js';

function addStarOfDavid3D(parent, x, y, z, radius, mat) {
  const mkTri = (rot) => {
    const shape = new THREE.Shape();
    for (let i = 0; i < 3; i++) {
      const a = rot + (i * Math.PI * 2) / 3;
      const px = Math.cos(a) * radius;
      const py = Math.sin(a) * radius;
      if (i === 0) shape.moveTo(px, py);
      else shape.lineTo(px, py);
    }
    shape.closePath();
    const g = new THREE.ShapeGeometry(shape);
    const m = new THREE.Mesh(g, mat);
    m.material.side = THREE.DoubleSide;
    m.position.set(x, y, z);
    return m;
  };
  const group = new THREE.Group();
  group.add(mkTri(Math.PI / 2), mkTri(-Math.PI / 2));
  group.position.set(0, 0, 0);
  parent.add(group);
  return group;
}

export class CityWorld {
  constructor(scene) {
    this.scene = scene;
    this.buildingColliders = []; // { minX, maxX, minZ, maxZ, height, label }
    this.sidewalkBlocks = []; // { minX, maxX, minZ, maxZ }
    this.curbZones = []; // { minX, maxX, minZ, maxZ, kind, label }
    this.speedBumps = []; // { minX, maxX, minZ, maxZ }
    this.busStops = []; // { x, z, name }
    this.laundryItems = []; // animated cloth meshes
    this.clouds = [];
    this.fountainJet = null;
    this.lampBulbs = [];
    this.landmarks = {};
    this.parkSpawnVehicles = [];
    this.playerSpawn = { x: -42, z: -38 };
    this.beaconMeshes = {};

    this.solarTex = createSolarPanelTexture();
    this.asphaltTex = createAsphaltTexture();
    this.sidewalkTex = createSidewalkTexture();
    this.plazaTex = createPlazaTileTexture();
    this.redWhiteTex = createCurbTexture('#d6403c', '#f5f0e6');
    this.blueWhiteTex = createCurbTexture('#3478c8', '#f5f0e6');
    this.busCurbTex = createCurbTexture('#e6ba2e', '#d6403c');

    this._buildSkyAndSun();
    this._buildGroundAndRoads();
    this._buildBlocks();
    this._buildPerimeterBuildings();
    this._buildCurbsAndBusStops();
    this._buildLaundryLines();
    this._buildSpeedBumps();
    this._buildLandmarks();
    this._buildSpawnVehicles();
    this._buildBeacons();
  }

  _buildSkyAndSun() {
    // Gradient golden Friday-afternoon sky dome shader
    const skyGeo = new THREE.SphereGeometry(520, 28, 18);
    const skyMat = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        topColor: { value: new THREE.Color(0x3e76c4) },
        midColor: { value: new THREE.Color(0xaecae8) },
        bottomColor: { value: new THREE.Color(0xf4dfb4) },
        sunDir: { value: new THREE.Vector3(0.55, 0.42, -0.72).normalize() },
      },
      vertexShader: `
        varying vec3 vWorldPos;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform vec3 topColor;
        uniform vec3 midColor;
        uniform vec3 bottomColor;
        uniform vec3 sunDir;
        varying vec3 vWorldPos;
        void main() {
          vec3 d = normalize(vWorldPos);
          float h = clamp(d.y, 0.0, 1.0);
          vec3 col = mix(bottomColor, midColor, smoothstep(0.0, 0.25, h));
          col = mix(col, topColor, smoothstep(0.22, 0.82, h));
          float sunAmt = max(dot(d, sunDir), 0.0);
          col += vec3(1.0, 0.88, 0.56) * pow(sunAmt, 14.0) * 0.42;
          col += vec3(1.0, 0.96, 0.82) * pow(sunAmt, 180.0) * 1.1;
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });
    this.skyMat = skyMat;
    this.scene.add(new THREE.Mesh(skyGeo, skyMat));

    // Soft drifting low-poly clouds
    const cloudMat = new THREE.MeshBasicMaterial({ color: 0xfff8eb, transparent: true, opacity: 0.84 });
    for (let i = 0; i < 16; i++) {
      const cg = new THREE.Group();
      const puffs = 3 + (i % 3);
      for (let p = 0; p < puffs; p++) {
        const s = 4.5 + (p % 2) * 2.5;
        const m = new THREE.Mesh(new THREE.DodecahedronGeometry(s, 0), cloudMat);
        m.scale.set(1.5, 0.55, 1.1);
        m.position.set((p - 1) * 5.2, (p % 2) * 1.4, (p % 3 - 1) * 1.8);
        cg.add(m);
      }
      cg.position.set((Math.random() - 0.5) * 340, 56 + Math.random() * 24, (Math.random() - 0.5) * 280);
      this.clouds.push({ g: cg, speed: 1.4 + Math.random() * 1.8 });
      this.scene.add(cg);
    }
  }

  _buildGroundAndRoads() {
    // Full asphalt base
    const groundGeo = new THREE.PlaneGeometry(WORLD_HALF_X * 2 + 120, WORLD_HALF_Z * 2 + 120);
    const groundMat = new THREE.MeshStandardMaterial({ map: this.asphaltTex, roughness: 0.92 });
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    this.scene.add(ground);

    // Subtle yellow dashed centerlines & white zebra crosswalks
    const dashMat = new THREE.MeshBasicMaterial({ color: 0xeec442 });
    const whiteMat = new THREE.MeshBasicMaterial({ color: 0xf4f0e8 });

    for (const hr of H_ROADS) {
      for (let x = -WORLD_HALF_X + 6; x <= WORLD_HALF_X - 6; x += 6) {
        if (V_ROADS.some((vr) => Math.abs(x - vr.x) < vr.width / 2 + 1.5)) continue;
        const dash = new THREE.Mesh(new THREE.PlaneGeometry(3.0, 0.28), dashMat);
        dash.rotation.x = -Math.PI / 2;
        dash.position.set(x, 0.03, hr.z);
        this.scene.add(dash);
      }
    }
    for (const vr of V_ROADS) {
      for (let z = -WORLD_HALF_Z + 6; z <= WORLD_HALF_Z - 6; z += 6) {
        if (H_ROADS.some((hr) => Math.abs(z - hr.z) < hr.width / 2 + 1.5)) continue;
        const dash = new THREE.Mesh(new THREE.PlaneGeometry(0.28, 3.0), dashMat);
        dash.rotation.x = -Math.PI / 2;
        dash.position.set(vr.x, 0.03, z);
        this.scene.add(dash);
      }
    }

    // Crosswalks around every intersection
    for (const hr of H_ROADS) {
      for (const vr of V_ROADS) {
        const hw = hr.width / 2;
        const vw = vr.width / 2;
        for (const side of [-1, 1]) {
          // Across vertical road
          for (let x = -vw + 1.4; x <= vw - 1.4; x += 1.9) {
            const stripe = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 2.8), whiteMat);
            stripe.rotation.x = -Math.PI / 2;
            stripe.position.set(vr.x + x, 0.035, hr.z + side * (hw + 1.9));
            this.scene.add(stripe);
          }
          // Across horizontal road
          for (let z = -hw + 1.4; z <= hw - 1.4; z += 1.9) {
            const stripe = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 0.95), whiteMat);
            stripe.rotation.x = -Math.PI / 2;
            stripe.position.set(vr.x + side * (vw + 1.9), 0.035, hr.z + z);
            this.scene.add(stripe);
          }
        }
      }
    }
  }

  _addBuildingBox(x, z, w, d, h, opts = {}) {
    const stoneColors = ['#ede0c2', '#e4d2ae', '#d9c39b', '#f2e8d2'];
    const shutters = ['#3b5e85', '#426b4e', '#75543c', '#4a505c'];
    const baseHex = opts.baseHex || stoneColors[(Math.abs(Math.round(x + z)) % stoneColors.length)];
    const shutHex = opts.shutterHex || shutters[(Math.abs(Math.round(x * 3)) % shutters.length)];
    const floors = opts.floors || Math.max(2, Math.round(h / 4.1));

    const sideTex = opts.sideTex || createStoneFacadeTexture(baseHex, shutHex, floors, Math.max(2, Math.round(Math.max(w, d) / 6.5)));
    const sideMat = new THREE.MeshStandardMaterial({ map: sideTex, roughness: 0.85 });
    const roofMat = new THREE.MeshStandardMaterial({ color: 0xdccaa6, roughness: 0.92 });
    const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [sideMat, sideMat, roofMat, roofMat, sideMat, sideMat]);
    body.position.set(x, h / 2 + 0.2, z);
    body.castShadow = true;
    body.receiveShadow = true;
    this.scene.add(body);

    // Rooftop stone parapet rim
    const parMat = new THREE.MeshStandardMaterial({ color: 0xcab58f, roughness: 0.88 });
    const parThick = 0.55;
    for (const s of [-1, 1]) {
      const pZ = new THREE.Mesh(new THREE.BoxGeometry(w + 0.2, 0.72, parThick), parMat);
      pZ.position.set(x, h + 0.52, z + s * (d / 2 - parThick / 2));
      pZ.castShadow = true;
      const pX = new THREE.Mesh(new THREE.BoxGeometry(parThick, 0.72, d + 0.2), parMat);
      pX.position.set(x + s * (w / 2 - parThick / 2), h + 0.52, z);
      pX.castShadow = true;
      this.scene.add(pZ, pX);
    }

    // Protruding 3D Jerusalem stone balconies (placed clear of storefront signs!)
    if (opts.balconies !== false && h >= 10 && w > 12) {
      const railMat = new THREE.MeshStandardMaterial({ color: 0x2a2f36, roughness: 0.6, metalness: 0.4 });
      const balMat = new THREE.MeshStandardMaterial({ color: 0xe6d6b4, roughness: 0.82 });
      const floorsCount = Math.min(2, floors - 1);
      for (let f = 1; f <= floorsCount; f++) {
        const by = f * (h / floors) + 0.4;
        if (by < 7.8) continue; // Keep storefront awnings & signs completely clear!
        for (const side of [-1, 1]) {
          const bal = new THREE.Mesh(new THREE.BoxGeometry(5.2, 0.26, 1.45), balMat);
          bal.position.set(x + (f % 2 === 0 ? -w * 0.18 : w * 0.18), by, z + side * (d / 2 + 0.65));
          bal.castShadow = true;
          const rail = new THREE.Mesh(new THREE.BoxGeometry(5.2, 0.85, 0.1), railMat);
          rail.position.set(bal.position.x, by + 0.55, z + side * (d / 2 + 1.32));
          this.scene.add(bal, rail);
        }
      }
    }

    // Iconic Israeli rooftop solar water heaters (dudei shemesh)!
    if (!opts.noSolar && w > 9 && d > 9) {
      const panelMat = new THREE.MeshStandardMaterial({ map: this.solarTex, roughness: 0.3, metalness: 0.4 });
      const boilerMat = new THREE.MeshStandardMaterial({ color: 0xf4f4f2, roughness: 0.4 });
      const cnt = w > 22 ? 3 : 2;
      for (let i = 0; i < cnt; i++) {
        const sg = new THREE.Group();
        const px = x - w * 0.28 + i * (w * 0.26);
        const pz = z - d * 0.14 + (i % 2) * (d * 0.26);
        const panel = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.12, 2.8), panelMat);
        panel.rotation.x = 0.52;
        panel.position.y = 0.72;
        const boiler = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 1.65, 10), boilerMat);
        boiler.rotation.x = Math.PI / 2;
        boiler.position.set(0, 1.15, -1.2);
        sg.add(panel, boiler);
        sg.position.set(px, h + 0.2, pz);
        this.scene.add(sg);
      }
    }

    // Striped 3D storefront awning + crisp Hebrew/English sign plaque!
    if (opts.awningColor && opts.frontDir) {
      const awnTex = createAwningTexture(opts.awningColor);
      const awnMat = new THREE.MeshStandardMaterial({ map: awnTex, roughness: 0.75, side: THREE.DoubleSide });
      const signTex = opts.titleHe
        ? createSignTexture(opts.titleHe, opts.titleEn || '', '#1c263b', opts.awningColor)
        : null;

      let aw = w - 2.4;
      let ad = 2.6;
      const fd = opts.frontDir; // 'N'(-Z), 'S'(+Z), 'E'(+X), 'W'(-X)
      const awning = new THREE.Mesh(new THREE.BoxGeometry(fd === 'E' || fd === 'W' ? ad : aw, 0.18, fd === 'E' || fd === 'W' ? d - 2.4 : ad), awnMat);
      awning.castShadow = true;

      if (fd === 'N') {
        awning.position.set(x, 3.85, z - d / 2 - 1.2);
        awning.rotation.x = -0.22;
      } else if (fd === 'S') {
        awning.position.set(x, 3.85, z + d / 2 + 1.2);
        awning.rotation.x = 0.22;
      } else if (fd === 'E') {
        awning.position.set(x + w / 2 + 1.2, 3.85, z);
        awning.rotation.z = -0.22;
      } else {
        awning.position.set(x - w / 2 - 1.2, 3.85, z);
        awning.rotation.z = 0.22;
      }
      this.scene.add(awning);

      if (signTex) {
        const sW = Math.min(fd === 'E' || fd === 'W' ? d - 2 : w - 2, 13);
        const sMat = new THREE.MeshBasicMaterial({ map: signTex });
        const sign = new THREE.Mesh(new THREE.BoxGeometry(sW, 2.7, 0.28), [parMat, parMat, parMat, parMat, sMat, sMat]);
        if (fd === 'N') {
          sign.position.set(x, 5.45, z - d / 2 - 0.18);
        } else if (fd === 'S') {
          sign.position.set(x, 5.45, z + d / 2 + 0.18);
        } else if (fd === 'E') {
          sign.rotation.y = Math.PI / 2;
          sign.position.set(x + w / 2 + 0.18, 5.45, z);
        } else {
          sign.rotation.y = -Math.PI / 2;
          sign.position.set(x - w / 2 - 0.18, 5.45, z);
        }
        this.scene.add(sign);
      }
    }

    this.buildingColliders.push({
      minX: x - w / 2,
      maxX: x + w / 2,
      minZ: z - d / 2,
      maxZ: z + d / 2,
      height: h,
      label: opts.titleHe || '',
    });
  }

  _buildBlocks() {
    const swMat = new THREE.MeshStandardMaterial({ map: this.sidewalkTex, roughness: 0.92 });
    const plazaMat = new THREE.MeshStandardMaterial({ map: this.plazaTex, roughness: 0.85 });
    const grassMat = new THREE.MeshStandardMaterial({ color: 0x7ea15b, roughness: 0.95 });

    for (let row = 0; row < H_ROADS.length - 1; row++) {
      for (let col = 0; col < V_ROADS.length - 1; col++) {
        const minX = V_ROADS[col].x + V_ROADS[col].width / 2;
        const maxX = V_ROADS[col + 1].x - V_ROADS[col + 1].width / 2;
        const minZ = H_ROADS[row].z + H_ROADS[row].width / 2;
        const maxZ = H_ROADS[row + 1].z - H_ROADS[row + 1].width / 2;
        const w = maxX - minX;
        const d = maxZ - minZ;
        const cx = (minX + maxX) / 2;
        const cz = (minZ + maxZ) / 2;

        // Raised 3D sidewalk platform
        const sw = new THREE.Mesh(new THREE.BoxGeometry(w, 0.25, d), swMat);
        sw.position.set(cx, 0.125, cz);
        sw.receiveShadow = true;
        this.scene.add(sw);
        this.sidewalkBlocks.push({ minX, maxX, minZ, maxZ });

        // Corner streetlamps
        for (const [lx, lz, rot] of [
          [minX + 1.4, minZ + 1.4, Math.PI],
          [maxX - 1.4, minZ + 1.4, Math.PI],
          [minX + 1.4, maxZ - 1.4, 0],
          [maxX - 1.4, maxZ - 1.4, 0],
        ]) {
          const lamp = buildStreetLamp();
          lamp.group.position.set(lx, 0.25, lz);
          lamp.group.rotation.y = rot;
          this.scene.add(lamp.group);
          this.lampBulbs.push(lamp.bulb);
        }

        const pad = 4.6;
        const iw = w - pad * 2;
        const id = d - pad * 2;

        if (col === 1 && row === 1) {
          // מאפיית זלמן (Zalman's Bakery — right at the heart!)
          this._addBuildingBox(cx, cz, iw, id, 12.2, {
            baseHex: '#f5e7c4',
            awningColor: '#9c2d36',
            frontDir: 'N',
            titleHe: 'מאפיית זלמן',
            titleEn: 'CHALLAH • KUGEL • RUGS',
            floors: 3,
          });
          // Sidewalk golden braided challah crates & rolled rugs!
          const crateMat = new THREE.MeshStandardMaterial({ color: 0xa4723c, roughness: 0.78 });
          const loafMat = new THREE.MeshStandardMaterial({ color: 0xe6a63c, roughness: 0.55 });
          for (const dx of [-5.5, -2.5]) {
            const c = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.85, 1.2), crateMat);
            c.position.set(cx + dx, 0.68, minZ + 2.4);
            c.castShadow = true;
            const l = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.6, 6, 8), loafMat);
            l.rotation.z = Math.PI / 2;
            l.position.set(cx + dx, 1.2, minZ + 2.4);
            this.scene.add(c, l);
          }
          // Playful rolled woven rugs standing near bakery door
          for (const [rx, rhex] of [[5.5, '#a8343a'], [7.4, '#365c91']]) {
            const rug = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 2.2, 12), new THREE.MeshStandardMaterial({ map: createRugTexture(rhex) }));
            rug.position.set(cx + rx, 1.35, minZ + 2.2);
            rug.rotation.z = 0.08;
            rug.castShadow = true;
            this.scene.add(rug);
          }
        } else if (col === 2 && row === 0) {
          // בית מדרש אור שלום (Grand Synagogue with Blue & Gold Dome!)
          const plaza = new THREE.Mesh(new THREE.BoxGeometry(w - 1.4, 0.08, d - 1.4), plazaMat);
          plaza.position.set(cx, 0.28, cz);
          plaza.receiveShadow = true;
          this.scene.add(plaza);

          this._addBuildingBox(cx, cz - 1, iw - 2, id - 4, 13.5, {
            baseHex: '#f7efd8',
            shutterHex: '#2f5fa8',
            awningColor: '#2c64b6',
            frontDir: 'S',
            titleHe: 'בית מדרש אור שלום',
            titleEn: 'BEIT MIDRASH OR SHALOM',
            noSolar: true,
            balconies: false,
            floors: 2,
          });
          // Iconic Blue & Gold Hemisphere Dome!
          const domeDrum = new THREE.Mesh(new THREE.CylinderGeometry(6.4, 6.8, 2.4, 24), new THREE.MeshStandardMaterial({ color: 0xefe3c6, roughness: 0.72 }));
          domeDrum.position.set(cx, 14.9, cz - 1);
          domeDrum.castShadow = true;
          const dome = new THREE.Mesh(new THREE.SphereGeometry(6.1, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.5), new THREE.MeshStandardMaterial({ color: 0x2c64b8, roughness: 0.3, metalness: 0.35 }));
          dome.position.set(cx, 16.0, cz - 1);
          dome.castShadow = true;
          const spire = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.24, 2.6, 8), new THREE.MeshStandardMaterial({ color: 0xf4c442, metalness: 0.85, roughness: 0.2 }));
          spire.position.set(cx, 22.8, cz - 1);
          const goldMat = new THREE.MeshStandardMaterial({ color: 0xf7ce54, metalness: 0.85, roughness: 0.2 });
          this.scene.add(domeDrum, dome, spire);
          addStarOfDavid3D(this.scene, cx, 24.4, cz - 1, 1.05, goldMat);

          // Courtyard cypress trees
          for (const tx of [minX + 3.2, maxX - 3.2]) {
            const tr = buildTree('cypress');
            tr.position.set(tx, 0.3, maxZ - 3.6);
            this.scene.add(tr);
          }
        } else if (col === 2 && row === 1) {
          // כיכר שבת (Kikar Shabbat Square — open sunny fountain plaza!)
          const grass = new THREE.Mesh(new THREE.BoxGeometry(w - 1.5, 0.06, d - 1.5), grassMat);
          grass.position.set(cx, 0.27, cz);
          grass.receiveShadow = true;
          this.scene.add(grass);
          const plaza = new THREE.Mesh(new THREE.BoxGeometry(w - 7.5, 0.08, d - 7.5), plazaMat);
          plaza.position.set(cx, 0.29, cz);
          plaza.receiveShadow = true;
          this.scene.add(plaza);

          const ftn = buildFountain();
          ftn.group.position.set(cx, 0.3, cz);
          this.scene.add(ftn.group);
          this.fountainJet = ftn.jet;

          for (const [dx, dz] of [[-12, -10], [12, -10], [-12, 10], [12, 10]]) {
            const p = buildTree('palm');
            p.position.set(cx + dx, 0.3, cz + dz);
            this.scene.add(p);
          }
          // Stone plaza benches
          const benchMat = new THREE.MeshStandardMaterial({ color: 0x7b5838, roughness: 0.8 });
          for (const [bx, bz, rot] of [[cx - 7.5, cz, Math.PI / 2], [cx + 7.5, cz, Math.PI / 2], [cx, cz - 7.2, 0], [cx, cz + 7.2, 0]]) {
            const bm = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.55, 0.8), benchMat);
            bm.position.set(bx, 0.6, bz);
            bm.rotation.y = rot;
            bm.castShadow = true;
            this.scene.add(bm);
          }
        } else if (col === 3 && row === 1) {
          // פלאפל אבי & קוגל גולדי
          const half = (iw - 2.6) / 2;
          this._addBuildingBox(cx - half / 2 - 1.3, cz, half, id - 3, 10.5, {
            awningColor: '#2c8a56',
            frontDir: 'N',
            titleHe: 'פלאפל אבי',
            titleEn: 'HOT PITA & TEHINA',
            floors: 2,
          });
          this._addBuildingBox(cx + half / 2 + 1.3, cz, half, id - 3, 11.4, {
            awningColor: '#d98426',
            frontDir: 'N',
            titleHe: 'קוגל גולדי',
            titleEn: 'POTATO & YERUSHALMI',
            floors: 3,
          });
          // Outdoor dining umbrellas!
          for (const [ux, ucol] of [[cx - 10, 0x30965e], [cx - 4, 0x30965e], [cx + 4, 0xe08d2e], [cx + 10, 0xe08d2e]]) {
            const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.7, 6), new THREE.MeshStandardMaterial({ color: 0x3e4248 }));
            pole.position.set(ux, 1.5, minZ + 2.6);
            const cap = new THREE.Mesh(new THREE.ConeGeometry(1.9, 0.72, 8), new THREE.MeshStandardMaterial({ color: ucol, roughness: 0.7 }));
            cap.position.set(ux, 2.9, minZ + 2.6);
            cap.castShadow = true;
            this.scene.add(pole, cap);
          }
        } else if (col === 0 && row === 2) {
          // גמ"ח חסד לאברהם (Chairs & Tables center!)
          this._addBuildingBox(cx - 2, cz, iw - 4, id, 10.8, {
            baseHex: '#ebe4d4',
            awningColor: '#2e8a56',
            frontDir: 'E',
            titleHe: 'גמ"ח חסד לאברהם',
            titleEn: 'CHAIRS & TABLES',
            floors: 2,
          });
          // Stacked 3D white plastic folding chairs right on the dock!
          for (const dz of [-6, 0, 6]) {
            for (let s = 0; s < 5; s++) {
              const ch = buildFurnitureItem('chair');
              ch.position.set(maxX - 3.6, 0.35 + s * 0.28, cz + dz);
              this.scene.add(ch);
            }
          }
        } else if (col === 4 && row === 0) {
          // שטייבל הגבעה (East Synagogue / Gemach Destination)
          this._addBuildingBox(cx, cz, iw - 2, id - 2, 12.6, {
            baseHex: '#f4ecd4',
            awningColor: '#2e7884',
            frontDir: 'S',
            titleHe: 'שטייבל הגבעה',
            titleEn: 'SIMCHA HALL & MINYAN',
            noSolar: true,
            balconies: false,
            floors: 2,
          });
          const dome = new THREE.Mesh(new THREE.SphereGeometry(4.4, 20, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), new THREE.MeshStandardMaterial({ color: 0x30828e, roughness: 0.35, metalness: 0.3 }));
          dome.position.set(cx, 12.8, cz);
          dome.castShadow = true;
          this.scene.add(dome);
          const goldMat = new THREE.MeshStandardMaterial({ color: 0xf4c442, metalness: 0.85, roughness: 0.2 });
          addStarOfDavid3D(this.scene, cx, 18.2, cz, 0.85, goldMat);
        } else if (col === 0 && row === 0) {
          // משפחת כהן (Delivery #1)
          this._addBuildingBox(cx, cz, iw, id, 15.2, {
            awningColor: '#c46a30',
            frontDir: 'S',
            titleHe: 'משפחת כהן',
            titleEn: 'COHEN FAMILY • APT 4',
            floors: 4,
          });
        } else if (col === 4 && row === 2) {
          // משפחת לוי (Delivery #2)
          this._addBuildingBox(cx, cz, iw, id, 14.0, {
            awningColor: '#914d84',
            frontDir: 'W',
            titleHe: 'משפחת לוי',
            titleEn: 'LEVY FAMILY • APT 2',
            floors: 3,
          });
        } else if (col === 2 && row === 3) {
          // משפחת גולדשטיין (Delivery #3)
          this._addBuildingBox(cx, cz, iw, id, 13.8, {
            awningColor: '#3a7ab8',
            frontDir: 'N',
            titleHe: 'משפחת גולדשטיין',
            titleEn: 'GOLDSTEIN FAMILY • APT 7',
            floors: 3,
          });
        } else if (col === 1 && row === 2) {
          // ספרים & מכולת
          const half = (iw - 2.2) / 2;
          this._addBuildingBox(cx - half / 2 - 1.1, cz, half, id, 13.2, {
            awningColor: '#344878',
            frontDir: 'N',
            titleHe: 'ספרי ישיבה',
            titleEn: 'SFARIM & TALLIT',
            floors: 3,
          });
          this._addBuildingBox(cx + half / 2 + 1.1, cz, half, id, 11.8, {
            awningColor: '#3d8856',
            frontDir: 'N',
            titleHe: 'מכולת אקספרס',
            titleEn: 'GROCERIES & CHALLAH',
            floors: 3,
          });
        } else if (col === 3 && row === 2) {
          // בורסלינו פאלאס & שטיחי גאולה
          const half = (iw - 2.2) / 2;
          this._addBuildingBox(cx - half / 2 - 1.1, cz, half, id, 12.6, {
            awningColor: '#262a36',
            frontDir: 'N',
            titleHe: 'בורסלינו פאלאס',
            titleEn: 'BLACK HATS',
            floors: 3,
          });
          this._addBuildingBox(cx + half / 2 + 1.1, cz, half, id, 12.2, {
            awningColor: '#983834',
            frontDir: 'N',
            titleHe: 'שטיחי גאולה',
            titleEn: 'WOVEN RUGS',
            floors: 3,
          });
        } else if (col === 2 && row === 2) {
          // Pocket olive park
          const grass = new THREE.Mesh(new THREE.BoxGeometry(w - 2, 0.08, d - 2), grassMat);
          grass.position.set(cx, 0.28, cz);
          grass.receiveShadow = true;
          this.scene.add(grass);
          for (const [dx, dz] of [[-11, -5], [11, -5], [0, 6]]) {
            const tr = buildTree('olive');
            tr.position.set(cx + dx, 0.3, cz + dz);
            this.scene.add(tr);
          }
        } else {
          // Lively residential / boutique blocks across Bnei Brak / Geula
          const cfg = {
            '0,1': ['כולל תפארת', 'TORAH STUDY CENTER', '#3f547c', 'E', 15.0],
            '1,0': ['מגורי רבי מאיר', 'RESIDENCES 14-18', '#785e46', 'S', 16.5],
            '3,0': ['אופנת שירז', 'MODEST BOUTIQUE', '#8c485a', 'S', 13.6],
            '4,1': ['חייט משה', 'SUITS & SHIRTS', '#303f59', 'W', 14.5],
            '0,3': ['חזון איש 12', 'FAMILY FLATS', '#5a684a', 'N', 15.8],
            '1,3': ['חצרות בני ברק', 'APARTMENTS', '#7d563f', 'N', 14.8],
            '3,3': ['אמנות השטריימל', 'FESTIVE HATS', '#5e402c', 'N', 12.6],
            '4,3': ['בית מרקחת שלום', 'PHARMACY', '#358482', 'N', 13.0],
          }[`${col},${row}`] || ['בניין גאולה', 'GEULA', '#786c58', 'S', 13.0];

          this._addBuildingBox(cx, cz, iw, id, cfg[4], {
            titleHe: cfg[0],
            titleEn: cfg[1],
            awningColor: cfg[2],
            frontDir: cfg[3],
            floors: Math.max(3, Math.round(cfg[4] / 4)),
          });
        }
      }
    }
  }

  _buildPerimeterBuildings() {
    // Low/mid skyline framing the neighborhood boundary so edges feel alive
    const pad = 16;
    for (let col = 0; col < V_ROADS.length - 1; col++) {
      const x0 = V_ROADS[col].x + V_ROADS[col].width / 2 + 3;
      const x1 = V_ROADS[col + 1].x - V_ROADS[col + 1].width / 2 - 3;
      const cx = (x0 + x1) / 2;
      const w = x1 - x0;
      this._addBuildingBox(cx, -WORLD_HALF_Z + 9, w, 16, 14 + (col % 3) * 3, { balconies: false });
      this._addBuildingBox(cx, WORLD_HALF_Z - 7, w, 14, 12 + ((col + 1) % 3) * 3, { balconies: false });
    }
    for (let row = 0; row < H_ROADS.length - 1; row++) {
      const z0 = H_ROADS[row].z + H_ROADS[row].width / 2 + 3;
      const z1 = H_ROADS[row + 1].z - H_ROADS[row + 1].width / 2 - 3;
      const cz = (z0 + z1) / 2;
      const d = z1 - z0;
      this._addBuildingBox(-WORLD_HALF_X + 12, cz, 16, d, 13 + (row % 3) * 2.5, { balconies: false });
      this._addBuildingBox(WORLD_HALF_X - 8, cz, 14, d, 12 + ((row + 1) % 3) * 2.5, { balconies: false });
    }
    void pad;
  }

  _buildCurbsAndBusStops() {
    const addCurb = (x, z, w, d, kind, label) => {
      const tex = kind === 'blue_white' ? this.blueWhiteTex : kind === 'red_white' ? this.redWhiteTex : this.busCurbTex;
      const mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.72 });
      const strip = new THREE.Mesh(new THREE.BoxGeometry(w, 0.28, d), mat);
      strip.position.set(x, 0.14, z);
      this.scene.add(strip);

      // Subtle painted bay tint on asphalt next to curb
      const tintCol = kind === 'blue_white' ? 0x3b82d6 : kind === 'red_white' ? 0xd94440 : 0xe8b82e;
      const bay = new THREE.Mesh(
        new THREE.PlaneGeometry(w > d ? w : 3.2, w > d ? 3.2 : d),
        new THREE.MeshBasicMaterial({ color: tintCol, transparent: true, opacity: 0.24 })
      );
      bay.rotation.x = -Math.PI / 2;
      bay.position.set(x, 0.04, z);
      this.scene.add(bay);

      this.curbZones.push({
        minX: x - (w > d ? w / 2 : 2.6),
        maxX: x + (w > d ? w / 2 : 2.6),
        minZ: z - (w > d ? 2.6 : d / 2),
        maxZ: z + (w > d ? 2.6 : d / 2),
        kind,
        label,
      });
    };

    // Legal blue-white parking bays
    addCurb(-42, -40.5, 16, 0.75, 'blue_white', 'חניה חוקית (כחול-לבן)');
    addCurb(16, -40.5, 16, 0.75, 'blue_white', 'חניה חוקית כיכר שבת');
    addCurb(16, -55.5, 16, 0.75, 'blue_white', 'חניה לבית מדרש');
    addCurb(74, -2.5, 16, 0.75, 'blue_white', 'חניה חוקית');
    addCurb(118, -55.5, 14, 0.75, 'blue_white', 'חניה לשטייבל');

    // Illegal red-white NO PARKING curbs (Wardens chase!)
    addCurb(-27, -40.5, 10, 0.75, 'red_white', 'אדום-לבן! אסור לחנות');
    addCurb(33, -40.5, 12, 0.75, 'red_white', 'אדום-לבן! כיכר שבת');
    addCurb(64, -40.5, 14, 0.75, 'red_white', 'אדום-לבן! פלאפל');
    addCurb(-48, -2.5, 12, 0.75, 'red_white', 'אדום-לבן! ברז כיבוי');
    addCurb(26, -2.5, 12, 0.75, 'red_white', 'אדום-לבן!');

    // Yellow-red bus stops + 3D blue glass shelters!
    const stops = [
      [-40, 14.2, 'תחנת רבי עקיבא', 0],
      [74, 14.2, 'תחנת כיכר שבת', 0],
      [18, -93.8, 'תחנת הישיבה', Math.PI],
      [-92, -40.5, 'תחנת הכולל', Math.PI],
    ];
    for (const [bx, bz, name, rot] of stops) {
      addCurb(bx, bz, 15, 0.85, 'bus_stop', name);
      const sh = buildBusShelter();
      sh.position.set(bx, 0.25, bz + (rot === 0 ? 2.2 : -2.2));
      sh.rotation.y = rot;
      this.scene.add(sh);
      this.busStops.push({ x: bx, z: bz, name });
    }
  }

  _buildLaundryLines() {
    // Colorful swaying clotheslines draped HIGH overhead across narrow alleys!
    const ropeMat = new THREE.MeshBasicMaterial({ color: 0x3b352d });
    const lines = [
      [[-20.5, -80], [-7.5, -78], 7.4],
      [[-20.5, -67], [-7.5, -69], 8.1],
      [[-20.5, -28], [-7.5, -25], 7.2],
      [[-20.5, -15], [-7.5, -17], 8.0],
      [[-20.5, 25], [-7.5, 28], 7.6],
      [[93, -78], [107, -75], 7.5],
      [[93, -64], [107, -66], 8.2],
      [[93, -24], [107, -21], 7.4],
      [[93, 28], [107, 25], 7.8],
      [[-46, 51], [-44, 65], 7.6],
      [[18, 51], [20, 65], 7.5],
    ];

    lines.forEach(([p1, p2, y], lidx) => {
      const a = new THREE.Vector3(p1[0], y, p1[1]);
      const b = new THREE.Vector3(p2[0], y, p2[1]);
      const len = a.distanceTo(b);
      const mid = a.clone().add(b).multiplyScalar(0.5);
      const rope = new THREE.Mesh(new THREE.BoxGeometry(len, 0.05, 0.05), ropeMat);
      rope.position.copy(mid);
      rope.rotation.y = -Math.atan2(b.z - a.z, b.x - a.x);
      this.scene.add(rope);

      const n = 7;
      for (let i = 0; i < n; i++) {
        const f = (i + 1) / (n + 1);
        const col = LAUNDRY_COLORS[(lidx * 3 + i) % LAUNDRY_COLORS.length];
        const cloth = new THREE.Mesh(
          new THREE.BoxGeometry(0.9 + (i % 2) * 0.35, 1.05 + ((i + 1) % 2) * 0.35, 0.08),
          new THREE.MeshStandardMaterial({ color: col, roughness: 0.85, side: THREE.DoubleSide })
        );
        const pos = a.clone().lerp(b, f);
        pos.y -= 0.65;
        cloth.position.copy(pos);
        cloth.rotation.y = rope.rotation.y;
        cloth.castShadow = true;
        this.scene.add(cloth);
        this.laundryItems.push({ mesh: cloth, seed: lidx * 1.7 + i * 0.8, baseRot: rope.rotation.y });
      }
    });
  }

  _buildSpeedBumps() {
    const bumpMat = new THREE.MeshStandardMaterial({ color: 0x2a2d34, roughness: 0.85 });
    const yellowMat = new THREE.MeshBasicMaterial({ color: 0xf0c238 });
    const defs = [
      { x: 12, z: -48, horizRoad: true, len: 16.5 },
      { x: -34, z: -48, horizRoad: true, len: 16.5 },
      { x: 74, z: -48, horizRoad: true, len: 16.5 },
      { x: 18, z: 6, horizRoad: true, len: 16.5 },
      { x: 46, z: -72, horizRoad: false, len: 16.5 },
      { x: 46, z: -22, horizRoad: false, len: 16.5 },
      { x: -68, z: -22, horizRoad: false, len: 15.5 },
    ];
    for (const d of defs) {
      const w = d.horizRoad ? 1.8 : d.len;
      const dep = d.horizRoad ? d.len : 1.8;
      const bm = new THREE.Mesh(new THREE.BoxGeometry(w, 0.24, dep), bumpMat);
      bm.position.set(d.x, 0.08, d.z);
      this.scene.add(bm);
      for (let i = -3; i <= 3; i++) {
        const s = new THREE.Mesh(new THREE.BoxGeometry(d.horizRoad ? 1.85 : 1.2, 0.26, d.horizRoad ? 1.2 : 1.85), yellowMat);
        s.position.set(d.x + (d.horizRoad ? 0 : i * 2.1), 0.085, d.z + (d.horizRoad ? i * 2.1 : 0));
        this.scene.add(s);
      }
      this.speedBumps.push({ minX: d.x - w / 2, maxX: d.x + w / 2, minZ: d.z - dep / 2, maxZ: d.z + dep / 2 });
    }
  }

  _buildLandmarks() {
    const list = [
      ['bakery', 'מאפיית זלמן', -42, -39, 8.5, 0xf29c2b],
      ['synagogue', 'בית מדרש אור שלום', 16, -56, 9.5, 0x3a7be0],
      ['gemach', 'גמ"ח חסד לאברהם', -84, 32, 9.0, 0x2ea866],
      ['shtiebel', 'שטייבל הגבעה', 118, -56, 9.5, 0x2ea8b8],
      ['family_cohen', 'משפחת כהן', -98, -56, 8.5, 0xe87d32],
      ['family_levy', 'משפחת לוי', 102, -16, 8.5, 0x9b5494],
      ['family_goldstein', 'משפחת גולדשטיין', 16, 68, 8.5, 0x3e88d4],
      ['friend_yossi', 'יוסי (פלאפל אבי)', 68, -36, 8.0, 0x2ea866],
      ['friend_mendel', 'מנדל (תחנה)', 74, 15, 8.0, 0x3a7be0],
      ['friend_chaim', 'חיים (מכולת)', -36, 15, 8.0, 0xe8a832],
      ['park', 'כיכר שבת', 16, -22, 12.0, 0x7ea15b],
    ];
    for (const [id, name, x, z, radius, color] of list) {
      this.landmarks[id] = { id, name, x, z, radius, color };
    }
  }

  _buildBeacons() {
    // Glowing 3D vertical light-pillars for missions!
    for (const [id, lm] of Object.entries(this.landmarks)) {
      const g = new THREE.Group();
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(2.6, 3.3, 28),
        new THREE.MeshBasicMaterial({ color: lm.color, side: THREE.DoubleSide, transparent: true, opacity: 0.9 })
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.22;

      const beam = new THREE.Mesh(
        new THREE.CylinderGeometry(2.2, 2.8, 22, 18, 1, true),
        new THREE.MeshBasicMaterial({ color: lm.color, side: THREE.DoubleSide, transparent: true, opacity: 0.22, depthWrite: false })
      );
      beam.position.y = 11.2;

      g.add(ring, beam);
      g.position.set(lm.x, 0, lm.z);
      g.visible = false;
      this.scene.add(g);
      this.beaconMeshes[id] = { group: g, ring, beam };
    }
  }

  _buildSpawnVehicles() {
    this.playerSpawn = { x: -46, z: -42.5 };
    this.parkSpawnVehicles = [
      { kind: 'minivan', x: -41, z: -42.5, yaw: Math.PI / 2, color: 0xd2d8de }, // Silver Mazda 5 right outside Bakery!
      { kind: 'ebike', x: -50, z: -41.5, yaw: 0.4, color: 0x2b9e96 }, // Teal E-bike!
      { kind: 'taxi', x: 16, z: -43.5, yaw: Math.PI / 2, color: 0xf5f1e6 }, // Old Taxi by Kikar Shabbat!
      { kind: 'van', x: -78, z: 32, yaw: 0, color: 0xf6f3ec }, // Delivery van at Gemach!
      { kind: 'minivan', x: 16, z: -53, yaw: -Math.PI / 2, color: 0x3b5882 }, // Navy Minivan at Beit Midrash!
      { kind: 'ebike', x: 64, z: -38, yaw: 1.2, color: 0xd87432 }, // Orange E-bike near Falafel!
      { kind: 'bus', x: -40, z: 10.5, yaw: Math.PI / 2, color: 0x2e7d54 }, // Line 402 Bus!
      { kind: 'taxi', x: 74, z: 9.5, yaw: -Math.PI / 2, color: 0xf5f1e6 }, // Taxi near bus stop!
    ];
  }

  updateAmbient(dt, t, sunsetFactor = 0) {
    // Sway laundry lines
    for (const li of this.laundryItems) {
      li.mesh.rotation.x = Math.sin(t * 2.1 + li.seed) * 0.14;
      li.mesh.rotation.y = li.baseRot + Math.sin(t * 1.4 + li.seed) * 0.05;
    }
    // Fountain jet bob
    if (this.fountainJet) {
      this.fountainJet.scale.y = 0.85 + Math.sin(t * 8.0) * 0.18;
    }
    // Drifting clouds
    for (const c of this.clouds) {
      c.g.position.x += c.speed * dt;
      if (c.g.position.x > 190) c.g.position.x = -190;
    }
    // Subtle golden Shabbat dimming as sunset approaches
    if (this.skyMat) {
      const topC = new THREE.Color(0x3e76c4).lerp(new THREE.Color(0x28346e), sunsetFactor);
      const botC = new THREE.Color(0xf4dfb4).lerp(new THREE.Color(0xf29f58), sunsetFactor);
      this.skyMat.uniforms.topColor.value.copy(topC);
      this.skyMat.uniforms.bottomColor.value.copy(botC);
    }
  }

  isOnRoad(x, z) {
    for (const hr of H_ROADS) {
      if (Math.abs(z - hr.z) <= hr.width / 2) return true;
    }
    for (const vr of V_ROADS) {
      if (Math.abs(x - vr.x) <= vr.width / 2) return true;
    }
    return false;
  }

  isOnSpeedBump(x, z) {
    for (const sb of this.speedBumps) {
      if (x >= sb.minX && x <= sb.maxX && z >= sb.minZ && z <= sb.maxZ) return true;
    }
    return false;
  }

  getCurbZone(x, z) {
    for (const cz of this.curbZones) {
      if (x >= cz.minX && x <= cz.maxX && z >= cz.minZ && z <= cz.maxZ) return cz;
    }
    return null;
  }

  getRoadName(x, z) {
    for (const hr of H_ROADS) {
      if (Math.abs(z - hr.z) <= hr.width / 2) return hr.name;
    }
    for (const vr of V_ROADS) {
      if (Math.abs(x - vr.x) <= vr.width / 2) return vr.name;
    }
    return 'מדרכה / חצר • Sidewalk';
  }

  collideCircleBuildings(x, z, r) {
    let hit = false;
    const limX = WORLD_HALF_X - r - 2;
    const limZ = WORLD_HALF_Z - r - 2;
    if (x < -limX) { x = -limX; hit = true; }
    if (x > limX) { x = limX; hit = true; }
    if (z < -limZ) { z = -limZ; hit = true; }
    if (z > limZ) { z = limZ; hit = true; }

    for (const b of this.buildingColliders) {
      const cx = Math.max(b.minX, Math.min(x, b.maxX));
      const cz = Math.max(b.minZ, Math.min(z, b.maxZ));
      const dx = x - cx;
      const dz = z - cz;
      const d2 = dx * dx + dz * dz;
      if (d2 < r * r) {
        hit = true;
        if (d2 > 0.0001) {
          const d = Math.sqrt(d2);
          const ov = r - d;
          x += (dx / d) * ov;
          z += (dz / d) * ov;
        } else {
          const dl = Math.abs(x - b.minX);
          const dr = Math.abs(b.maxX - x);
          const dt = Math.abs(z - b.minZ);
          const db = Math.abs(b.maxZ - z);
          const m = Math.min(dl, dr, dt, db);
          if (m === dl) x = b.minX - r;
          else if (m === dr) x = b.maxX + r;
          else if (m === dt) z = b.minZ - r;
          else z = b.maxZ + r;
        }
      }
    }
    return { x, z, hit };
  }
}
