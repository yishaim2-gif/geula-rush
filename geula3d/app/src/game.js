// Geula City 3D — Main Three.js GTA-style open-world engine

import * as THREE from '../vendor/three.module.min.js';
import { AudioEngine } from './audio.js';
import {
  FRIEND_LINES,
  HEAD_COVER_COLORS,
  H_ROADS,
  KIPPAH_COLORS,
  MISSION_META,
  MODEST_DRESS_COLORS,
  PEDESTRIAN_LINES,
  VEHICLE_SPECS,
  V_ROADS,
  WARDEN_LINES,
  WORLD_HALF_X,
  WORLD_HALF_Z,
} from './config.js';
import { buildCharacterMesh, buildFurnitureItem, buildVehicleMesh } from './models.js';
import { CityWorld } from './world.js';

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);
const angleDiff = (a, b) => {
  let d = (b - a) % (Math.PI * 2);
  if (d > Math.PI) d -= Math.PI * 2;
  if (d < -Math.PI) d += Math.PI * 2;
  return d;
};

export class GeulaCity3D {
  constructor() {
    this.canvas = document.getElementById('game-canvas');
    this.minimapCanvas = document.getElementById('minimap-canvas');
    this.minimapCtx = this.minimapCanvas.getContext('2d');
    this.bubbleLayer = document.getElementById('bubble-layer');

    this.audio = new AudioEngine();

    // Renderer with soft PCF shadows & warm tone mapping
    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.06;

    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.FogExp2(0xeddcb8, 0.0038);

    this.camera = new THREE.PerspectiveCamera(62, window.innerWidth / window.innerHeight, 0.4, 650);
    this.camPos = new THREE.Vector3(-41, 10, -24);
    this.camLook = new THREE.Vector3(-41, 1.5, -42);
    this.camMode = 0; // 0=GTA Chase, 1=Wide Cruise, 2=Aerial Top-Down
    this.orbitYawOffset = 0;
    this.dragging = false;
    this.lastMouseX = 0;

    // Warm golden Friday afternoon lighting (luminous sunlit & shaded alleys)
    this.hemi = new THREE.HemisphereLight(0xcbe2ff, 0xe3cba0, 1.18);
    this.scene.add(this.hemi);

    this.sun = new THREE.DirectionalLight(0xfff0cc, 1.95);
    this.sun.position.set(55, 82, -62);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 10;
    this.sun.shadow.camera.far = 260;
    const d = 68;
    this.sun.shadow.camera.left = -d;
    this.sun.shadow.camera.right = d;
    this.sun.shadow.camera.top = d;
    this.sun.shadow.camera.bottom = -d;
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun);
    this.scene.add(this.sun.target);

    // Build entire 3D neighborhood!
    this.world = new CityWorld(this.scene);

    // 3D floating directional arrow guiding player to active mission beacon
    this.guideArrow = this._createGuideArrow();
    this.scene.add(this.guideArrow);

    // Game state
    this.state = 'menu'; // 'menu', 'playing', 'paused', 'result'
    this.score = 0;
    this.bestScore = Number(localStorage.getItem('geula3d_best') || '0');
    this.shailah = 0;
    this.wardenMsg = '';
    this.wardenMsgTimer = 0;
    this.wardenCooldown = 0;
    this.completedIds = new Set();
    this.lastMissionId = 'challah';
    this.mission = null;
    this.lastResult = null;
    this.neatParkAwarded = false;
    this.parkingStatus = '';
    this.speedingTimer = 0;
    this.beaconCooldown = 0;
    this.shakeTimer = 0;
    this.shakeMag = 0;
    this.timeNow = 0;

    // Input state
    this.keys = new Set();

    // Dynamic entities
    this.vehicles = [];
    this.pedestrians = [];
    this.friendPeds = [];
    this.wardens = [];
    this.droppedItems = [];
    this.particles = [];
    this.speechEntries = [];

    this._initPlayer();
    this._populateVehiclesAndPeds();
    this._bindEvents();
    this._bindUI();

    this.lastTime = performance.now();
    this._updateHUDStatic();

    // Expose hook for automated visual verification & inspection
    window.__GEULA__ = this;
    requestAnimationFrame((t) => this._loop(t));
  }

  _createGuideArrow() {
    const g = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({
      color: 0xf4c430,
      emissive: 0xd99b18,
      emissiveIntensity: 0.7,
      roughness: 0.3,
    });
    const cone = new THREE.Mesh(new THREE.ConeGeometry(0.58, 1.45, 4), mat);
    cone.rotation.x = -Math.PI / 2;
    cone.position.z = -0.5;
    const shaft = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.24, 1.2), mat);
    shaft.position.z = 0.55;
    g.add(cone, shaft);
    g.visible = false;
    return g;
  }

  _initPlayer() {
    const rig = buildCharacterMesh('player', { cloth: 0x181b22, skin: 0xe3ba96 });
    rig.group.position.set(this.world.playerSpawn.x, 0.25, this.world.playerSpawn.z);
    this.scene.add(rig.group);
    this.player = {
      x: this.world.playerSpawn.x,
      z: this.world.playerSpawn.z,
      yaw: Math.PI * 0.5,
      radius: 0.6,
      walkPhase: 0,
      inVehicle: null,
      carrying: '',
      rig,
      speechText: '',
      speechTimer: 0,
    };
  }

  _createVehicleEntity(kind, x, z, yaw, color, isAI = false, aiCfg = {}) {
    const built = buildVehicleMesh(kind, color);
    built.group.position.set(x, 0, z);
    built.group.rotation.y = yaw;
    this.scene.add(built.group);
    const v = {
      kind,
      spec: VEHICLE_SPECS[kind],
      x,
      z,
      yaw,
      speed: isAI ? (aiCfg.targetSpeed || 12) * 0.6 : 0,
      vx: 0,
      vz: 0,
      steer: 0,
      roll: 0,
      pitch: 0,
      bumpY: 0,
      built,
      isAI,
      isInspector: kind === 'inspector',
      aiOrient: aiCfg.orient || 'H',
      aiIdx: aiCfg.roadIdx || 0,
      aiDir: aiCfg.dir || 1,
      aiTargetSpeed: aiCfg.targetSpeed || 12,
      aiTurnCd: 0,
      aiStopTimer: 0,
      hornTimer: 0,
      bumpCd: 0,
      illegalParkTimer: 0,
      legalParkTimer: 0,
      hasChallah: false,
      cargoItems: [],
      cargoMeshes: [],
      cargoStability: 0,
      cargoShake: 0,
      passengers: [],
      radius: kind === 'bus' ? 2.6 : kind === 'ebike' ? 0.85 : 1.75,
    };
    this.vehicles.push(v);
    return v;
  }

  _populateVehiclesAndPeds() {
    // Parked hero vehicles ready to jump in!
    for (const s of this.world.parkSpawnVehicles) {
      this._createVehicleEntity(s.kind, s.x, s.z, s.yaw, s.color, false);
    }

    // Lively right-hand traffic AI
    const mix = ['minivan', 'taxi', 'bus', 'ebike', 'van', 'minivan', 'taxi', 'ebike', 'bus', 'minivan', 'taxi', 'van'];
    for (let i = 0; i < mix.length; i++) {
      const kind = mix[i];
      const spec = VEHICLE_SPECS[kind];
      const color = spec.colors[i % spec.colors.length];
      let x, z, yaw, orient, roadIdx, dir;
      if (i % 2 === 0) {
        orient = 'H';
        roadIdx = i % H_ROADS.length;
        const hr = H_ROADS[roadIdx];
        dir = i % 4 === 0 ? 1 : -1;
        z = hr.z + (dir > 0 ? hr.width * 0.25 : -hr.width * 0.25);
        x = -110 + ((i * 47) % 220);
        yaw = dir > 0 ? -Math.PI / 2 : Math.PI / 2;
      } else {
        orient = 'V';
        roadIdx = i % V_ROADS.length;
        const vr = V_ROADS[roadIdx];
        dir = i % 3 === 0 ? 1 : -1;
        x = vr.x + (dir > 0 ? -vr.width * 0.25 : vr.width * 0.25);
        z = -90 + ((i * 43) % 180);
        yaw = dir > 0 ? Math.PI : 0;
      }
      if (this.vehicles.some((o) => Math.hypot(o.x - x, o.z - z) < 12)) continue;
      this._createVehicleEntity(kind, x, z, yaw, color, true, {
        orient,
        roadIdx,
        dir,
        targetSpeed: kind === 'bus' ? 9.5 : kind === 'ebike' ? 12.5 : 11.5 + (i % 3) * 1.4,
      });
    }

    // Respectful Haredi pedestrians strolling every block sidewalk
    const styles = ['man_hat', 'man_shtreimel', 'man_kippah', 'woman_tichel', 'woman_sheitel', 'woman_beret', 'boy', 'girl'];
    this.world.sidewalkBlocks.forEach((blk, bIdx) => {
      const count = bIdx === 6 || bIdx === 7 || bIdx === 8 ? 3 : 2;
      for (let i = 0; i < count; i++) {
        const style = styles[(bIdx * 3 + i * 2) % styles.length];
        const isWoman = style.startsWith('woman') || style === 'girl';
        const cloth = isWoman
          ? MODEST_DRESS_COLORS[(bIdx + i) % MODEST_DRESS_COLORS.length]
          : style === 'man_kippah' || style === 'boy'
            ? (i % 2 === 0 ? 0xf5f3ed : 0x2c3e5a)
            : 0x191c22;
        const head = isWoman
          ? HEAD_COVER_COLORS[(bIdx * 2 + i) % HEAD_COVER_COLORS.length]
          : style === 'man_kippah' || style === 'boy'
            ? KIPPAH_COLORS[(bIdx + i) % KIPPAH_COLORS.length]
            : 0x16171c;
        const acc =
          style.startsWith('woman') && i === 0 && bIdx % 3 === 0
            ? 'stroller'
            : !isWoman && i === 1 && bIdx % 2 === 0
              ? 'challah_bag'
              : style === 'man_hat' && bIdx % 3 === 1
                ? 'tallit_bag'
                : 'none';

        const rig = buildCharacterMesh(style, { cloth, head, accessory: acc });
        const edge = (bIdx + i) % 4;
        const p = this._pointOnBlock(blk, edge, 0.25 + (i * 0.28) % 0.6);
        rig.group.position.set(p.x, 0.25, p.z);
        this.scene.add(rig.group);
        this.pedestrians.push({
          x: p.x,
          z: p.z,
          yaw: 0,
          rig,
          blockIdx: bIdx,
          edge,
          cw: (bIdx + i) % 2 === 0,
          speed: acc === 'stroller' ? 2.2 : 2.8 + (i % 3) * 0.45,
          phase: i * 1.4,
          hopTimer: 0,
          hopCd: 0,
          speechText: '',
          speechTimer: 0,
          isFriend: false,
          active: true,
        });
      }
    });
  }

  _pointOnBlock(blk, edge, frac) {
    const ins = 2.0;
    if (edge === 0) return { x: blk.minX + ins + (blk.maxX - blk.minX - ins * 2) * frac, z: blk.minZ + ins };
    if (edge === 1) return { x: blk.maxX - ins, z: blk.minZ + ins + (blk.maxZ - blk.minZ - ins * 2) * frac };
    if (edge === 2) return { x: blk.minX + ins + (blk.maxX - blk.minX - ins * 2) * frac, z: blk.maxZ - ins };
    return { x: blk.minX + ins, z: blk.minZ + ins + (blk.maxZ - blk.minZ - ins * 2) * frac };
  }

  _bindEvents() {
    window.addEventListener('resize', () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    });

    window.addEventListener('keydown', (e) => {
      if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) {
        e.preventDefault();
      }
      this.audio.unlock();
      this.keys.add(e.code);

      if (e.code === 'KeyM') {
        this.audio.toggle();
        this._updateHUDStatic();
      } else if (e.code === 'KeyR' && this.state === 'playing') {
        const st = this.audio.cycleRadio();
        this._toast(`📻 ${st.name}`);
        this._updateHUDStatic();
      } else if (e.code === 'KeyV' && this.state === 'playing') {
        this.camMode = (this.camMode + 1) % 3;
        this.orbitYawOffset = 0;
        const labels = ['מצלמת GTA קרובה', 'זווית נהיגה רחבה', 'מבט על קלאסי'];
        this._toast(`🎥 ${labels[this.camMode]}`);
      } else if (this.state === 'menu') {
        if (e.code === 'Enter' || e.code === 'Space') this.startFreeRoam();
        if (e.code === 'Digit1') this.startMission('challah');
        if (e.code === 'Digit2') this.startMission('minyan');
        if (e.code === 'Digit3') this.startMission('gemach');
      } else if (this.state === 'playing') {
        if (e.code === 'KeyP' || e.code === 'Escape') this.togglePause();
        if (e.code === 'KeyE' || e.code === 'KeyF' || e.code === 'Enter') this.toggleVehicle();
        if (e.code === 'KeyH') this.honk();
        if (e.code === 'KeyG') this.resetCarToRoad();
        if (!this.mission) {
          if (e.code === 'Digit1') this.startMission('challah');
          if (e.code === 'Digit2') this.startMission('minyan');
          if (e.code === 'Digit3') this.startMission('gemach');
        }
      } else if (this.state === 'paused') {
        if (e.code === 'KeyP' || e.code === 'Escape' || e.code === 'Enter') this.togglePause();
      } else if (this.state === 'result') {
        if (e.code === 'Enter' || e.code === 'Space') this.startFreeRoam();
      }
    });

    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
    });

    // Mouse-drag free camera orbit (authentic GTA look-around!)
    this.canvas.addEventListener('mousedown', (e) => {
      this.dragging = true;
      this.lastMouseX = e.clientX;
      this.audio.unlock();
    });
    window.addEventListener('mousemove', (e) => {
      if (!this.dragging || this.state !== 'playing') return;
      const dx = e.clientX - this.lastMouseX;
      this.lastMouseX = e.clientX;
      this.orbitYawOffset -= dx * 0.0065;
    });
    window.addEventListener('mouseup', () => {
      this.dragging = false;
    });
  }

  _bindUI() {
    const on = (id, fn) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener('click', () => { this.audio.unlock(); this.audio.playClick(); fn(); });
    };
    on('btn-play', () => this.startFreeRoam());
    on('btn-m-challah', () => this.startMission('challah'));
    on('btn-m-minyan', () => this.startMission('minyan'));
    on('btn-m-gemach', () => this.startMission('gemach'));
    on('btn-sound-menu', () => { this.audio.toggle(); this._updateHUDStatic(); });
    on('btn-controls', () => document.getElementById('controls-modal').classList.toggle('hidden'));
    on('btn-close-controls', () => document.getElementById('controls-modal').classList.add('hidden'));

    on('hud-sound', () => { this.audio.toggle(); this._updateHUDStatic(); });
    on('hud-radio', () => { const st = this.audio.cycleRadio(); this._toast(`📻 ${st.name}`); this._updateHUDStatic(); });
    on('hud-cam', () => { this.camMode = (this.camMode + 1) % 3; this.orbitYawOffset = 0; });
    on('hud-pause', () => this.togglePause());
    on('chip-challah', () => this.startMission('challah'));
    on('chip-minyan', () => this.startMission('minyan'));
    on('chip-gemach', () => this.startMission('gemach'));

    on('btn-resume', () => this.togglePause());
    on('btn-restart-mission', () => this.startMission(this.mission ? this.mission.id : this.lastMissionId));
    on('btn-free-roam', () => this.startFreeRoam());
    on('btn-pause-sound', () => { this.audio.toggle(); this._updateHUDStatic(); });
    on('btn-main-menu', () => this.goToMenu());

    on('btn-res-retry', () => this.startMission(this.lastResult ? this.lastResult.id : this.lastMissionId));
    on('btn-res-continue', () => this.startFreeRoam());
  }

  _updateHUDStatic() {
    const sText = this.audio.enabled ? 'קול: פעיל 🔊' : 'קול: כבוי 🔇';
    ['btn-sound-menu', 'btn-pause-sound'].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.textContent = sText;
    });
    const hs = document.getElementById('hud-sound');
    if (hs) hs.textContent = this.audio.enabled ? '🔊' : '🔇';
    const hr = document.getElementById('hud-radio');
    if (hr) hr.textContent = `📻 ${this.audio.getStation().name}`;
    const best = document.getElementById('best-score');
    if (best) best.textContent = this.bestScore.toLocaleString();
  }

  _toast(msg) {
    const el = document.getElementById('toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.remove('hidden');
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => el.classList.add('hidden'), 2600);
  }

  goToMenu() {
    this.state = 'menu';
    this._syncOverlays();
  }

  togglePause() {
    if (this.state === 'playing') this.state = 'paused';
    else if (this.state === 'paused') this.state = 'playing';
    this._syncOverlays();
  }

  _syncOverlays() {
    document.getElementById('menu-overlay').classList.toggle('hidden', this.state !== 'menu');
    document.getElementById('hud-overlay').classList.toggle('hidden', this.state !== 'playing' && this.state !== 'paused');
    document.getElementById('pause-overlay').classList.toggle('hidden', this.state !== 'paused');
    document.getElementById('result-overlay').classList.toggle('hidden', this.state !== 'result');
  }

  startFreeRoam() {
    this.mission = null;
    this._clearMissionObjects();
    this.state = 'playing';
    this.beaconCooldown = 2.0;
    this._syncOverlays();
    this._updateHUDStatic();
    this._toast('מצב סיור חופשי! לחץ E לעלות למאזדה 5 או 1/2/3 למשימה');
  }

  startMission(id) {
    const meta = MISSION_META[id];
    if (!meta) return;
    this.lastMissionId = id;
    this._clearMissionObjects();
    this.state = 'playing';
    this.orbitYawOffset = 0;

    if (id === 'challah') {
      this.mission = {
        id,
        title: meta.title,
        stage: 'pickup',
        timeLeft: meta.timeLimit,
        objective: 'אספו חלות חמות וקוגל ממאפיית זלמן!',
        targets: ['bakery'],
        done: 0,
        total: 3,
        color: meta.hex,
        sirenPlayed: false,
      };
      const bk = this.world.landmarks.bakery;
      if (Math.hypot(this.playerPos().x - bk.x, this.playerPos().z - bk.z) < 16) {
        this._loadChallah();
      }
    } else if (id === 'minyan') {
      this.mission = {
        id,
        title: meta.title,
        stage: 'pickup',
        timeLeft: meta.timeLimit,
        objective: 'אספו ברכב מרווח את יוסי, מנדל וחיים!',
        targets: ['friend_yossi', 'friend_mendel', 'friend_chaim'],
        done: 0,
        total: 3,
        color: meta.hex,
      };
      this._spawnFriends();
    } else {
      this.mission = {
        id,
        title: meta.title,
        stage: 'pickup',
        timeLeft: meta.timeLimit,
        objective: 'הגיעו עם מאזדה 5 / ואן / אוטובוס לגמ"ח להעמסת כיסאות ושולחנות!',
        targets: ['gemach'],
        done: 0,
        total: 8,
        lost: 0,
        color: meta.hex,
      };
    }

    this.audio.playPickup();
    this._syncOverlays();
    this._updateHUDStatic();
    this._toast(`🎯 משימה החלה: ${meta.title}`);
  }

  _clearMissionObjects() {
    for (const fp of this.friendPeds) {
      this.scene.remove(fp.rig.group);
    }
    this.friendPeds = [];
    this.pedestrians = this.pedestrians.filter((p) => !p.isFriend);

    for (const v of this.vehicles) {
      v.hasChallah = false;
      if (v.built.challahCrate) v.built.challahCrate.visible = false;
      v.passengers = [];
      this._clearCargoMeshes(v);
      v.cargoItems = [];
      v.cargoStability = 0;
      v.cargoShake = 0;
    }
    for (const di of this.droppedItems) {
      this.scene.remove(di.mesh);
    }
    this.droppedItems = [];
  }

  _clearCargoMeshes(v) {
    for (const m of v.cargoMeshes) {
      v.built.roofCargoGroup.remove(m);
    }
    v.cargoMeshes = [];
  }

  _spawnFriends() {
    const specs = [
      ['friend_yossi', 'יוסי', 'man_hat', 0x1a1c22, 0x14151a],
      ['friend_mendel', 'מנדל', 'man_shtreimel', 0x181a20, 0x764c28],
      ['friend_chaim', 'חיים', 'man_kippah', 0xf6f4ef, 0x2c64b6],
    ];
    for (const [fid, fname, style, cloth, head] of specs) {
      const lm = this.world.landmarks[fid];
      const rig = buildCharacterMesh(style, { cloth, head, accessory: 'tallit_bag' });
      rig.group.position.set(lm.x, 0.25, lm.z);
      this.scene.add(rig.group);
      const fp = {
        x: lm.x,
        z: lm.z,
        yaw: 0,
        rig,
        isFriend: true,
        friendId: fid,
        friendName: fname,
        active: true,
        hopTimer: 0,
        hopCd: 0,
        phase: 0,
        speechText: 'כאן! בוא למניין!',
        speechTimer: 5,
      };
      this.friendPeds.push(fp);
      this.pedestrians.push(fp);
    }
  }

  playerPos() {
    return this.player.inVehicle
      ? { x: this.player.inVehicle.x, z: this.player.inVehicle.z }
      : { x: this.player.x, z: this.player.z };
  }

  _nearestVehicle(maxDist = 6.5) {
    let best = null;
    let bestD = maxDist;
    for (const v of this.vehicles) {
      if (v.isInspector) continue;
      const d = Math.hypot(v.x - this.player.x, v.z - this.player.z);
      const reach = v.kind === 'bus' ? maxDist + 2.5 : maxDist;
      if (d < reach && d < bestD) {
        best = v;
        bestD = d;
      }
    }
    return best;
  }

  toggleVehicle() {
    if (this.player.inVehicle) {
      const v = this.player.inVehicle;
      // Step out to driver side cleanly
      const sideX = Math.cos(v.yaw) * -(v.spec.width * 0.65 + 1.1);
      const sideZ = -Math.sin(v.yaw) * -(v.spec.width * 0.65 + 1.1);
      const res = this.world.collideCircleBuildings(v.x + sideX, v.z + sideZ, 0.6);
      this.player.x = res.x;
      this.player.z = res.z;
      this.player.yaw = v.yaw;
      this.player.inVehicle = null;
      this.player.rig.group.visible = true;
      this.audio.playEnterExit(false);
    } else {
      const cand = this._nearestVehicle();
      if (!cand) return;
      cand.isAI = false;
      this.player.inVehicle = cand;
      this.player.rig.group.visible = false;
      this.orbitYawOffset = 0;
      if (this.player.carrying === 'challah') {
        cand.hasChallah = true;
        if (cand.built.challahCrate) cand.built.challahCrate.visible = true;
        this.player.carrying = '';
      }
      this.audio.playEnterExit(true);
      this._toast(`🚗 נכנסת ל${cand.spec.name}`);
    }
  }

  resetCarToRoad() {
    const v = this.player.inVehicle;
    if (!v) return;
    const nearestH = H_ROADS.reduce((a, b) => (Math.abs(b.z - v.z) < Math.abs(a.z - v.z) ? b : a));
    v.z = nearestH.z + nearestH.width * 0.25;
    v.yaw = -Math.PI / 2;
    v.speed = 0;
    v.vx = 0;
    v.vz = 0;
    this._toast('↩ הרכב הוחזר לכביש!');
  }

  honk() {
    const v = this.player.inVehicle;
    if (v) {
      if (v.hornTimer > 0.05) return;
      v.hornTimer = 0.5;
      this.audio.playHorn(v.spec.horn);
      for (const p of this.pedestrians) {
        if (!p.active) continue;
        const d = Math.hypot(p.x - v.x, p.z - v.z);
        if (p.isFriend && d < 24) {
          p.hopTimer = 0.5;
          p.speechText = 'הנה אני! זריז!';
          p.speechTimer = 2.8;
        } else if (d < 16 && p.hopCd <= 0) {
          p.hopTimer = 0.45;
          p.hopCd = 3.0;
          p.speechText = PEDESTRIAN_LINES[Math.floor(Math.random() * PEDESTRIAN_LINES.length)];
          p.speechTimer = 2.5;
        }
      }
    } else {
      this.player.speechText = 'סליחה! שבת שלום!';
      this.player.speechTimer = 2.0;
      this.audio.playPedHop();
    }
  }

  _loadChallah() {
    const v = this.player.inVehicle;
    if (v) {
      v.hasChallah = true;
      if (v.built.challahCrate) v.built.challahCrate.visible = true;
    } else {
      this.player.carrying = 'challah';
    }
    this.mission.stage = 'deliver';
    this.mission.targets = ['family_cohen', 'family_levy', 'family_goldstein'];
    this.mission.objective = 'ספקו חלות חמות למשפחות כהן, לוי וגולדשטיין!';
    this.audio.playPickup();
    this._toast('🥖 הועמסו חלות חמות וקוגל! סעו בזהירות!');
  }

  _loadGemach(v) {
    v.cargoItems = ['table', 'table', 'chair', 'chair', 'chair', 'chair', 'chair', 'chair'];
    v.cargoStability = 0;
    v.cargoShake = 0;
    this._clearCargoMeshes(v);
    for (let i = 0; i < v.cargoItems.length; i++) {
      const k = v.cargoItems[i];
      const m = buildFurnitureItem(k);
      if (k === 'table') {
        m.position.set(0, 0.34 + i * 0.13, 0);
      } else {
        const ci = i - 2;
        m.rotation.x = Math.PI / 2;
        m.position.set(((ci % 3) - 1) * 0.56, 0.62 + Math.floor(ci / 3) * 0.18, 0);
      }
      v.built.roofCargoGroup.add(m);
      v.cargoMeshes.push(m);
    }
    this.mission.stage = 'deliver';
    this.mission.targets = ['shtiebel'];
    this.mission.objective = 'סעו חלק לשטייבל הגבעה! האטו בפסי האטה ובפניות!';
    this.audio.playPickup();
    this._toast('🪑 הועמסו 6 כיסאות ו-2 שולחנות על הגגון!');
  }

  _dropOneCargo(v) {
    if (!v.cargoItems.length) return;
    const kind = v.cargoItems.pop();
    const m = v.cargoMeshes.pop();
    if (m) v.built.roofCargoGroup.remove(m);
    v.cargoStability = 0.35;

    const dm = buildFurnitureItem(kind);
    const side = Math.random() < 0.5 ? -1 : 1;
    const ang = v.yaw + side * (Math.PI * 0.55);
    dm.position.set(v.x, 2.2, v.z);
    this.scene.add(dm);
    this.droppedItems.push({
      mesh: dm,
      x: v.x,
      y: 2.2,
      z: v.z,
      vx: -Math.sin(ang) * 5.2,
      vy: 4.8,
      vz: -Math.cos(ang) * 5.2,
      life: 20,
      bounced: false,
    });
    if (this.mission && this.mission.id === 'gemach') this.mission.lost += 1;
    this.audio.playChairDrop();
    this._toast(kind === 'table' ? '💥 אוי! נפל שולחן!' : '💥 אוי! נפל כיסא מהגגון!');
  }

  _addScore(pts, label = '') {
    this.score = Math.max(0, this.score + pts);
    if (this.score > this.bestScore) {
      this.bestScore = this.score;
      localStorage.setItem('geula3d_best', String(this.bestScore));
    }
    if (label) this._toast(`${pts >= 0 ? '+' : ''}${pts} שכויח! ${label}`);
  }

  _raiseShailah(amount, reason) {
    if (this.wardenCooldown > 0) return;
    this.shailah = Math.min(5, this.shailah + amount);
    this.wardenMsg = reason;
    this.wardenMsgTimer = 4.0;
    this.audio.playMegaphone();
    this._ensureWardens();
  }

  _ensureWardens() {
    const pp = this.playerPos();
    const level = Math.ceil(this.shailah);
    const footCount = this.wardens.filter((w) => !w.vehicle && w.active).length;
    const carCount = this.wardens.filter((w) => w.vehicle && w.active).length;

    if (level >= 1 && footCount < 1) {
      const ang = Math.random() * Math.PI * 2;
      const res = this.world.collideCircleBuildings(pp.x + Math.cos(ang) * 24, pp.z + Math.sin(ang) * 24, 1.0);
      const rig = buildCharacterMesh('warden');
      rig.group.position.set(res.x, 0.25, res.z);
      this.scene.add(rig.group);
      this.wardens.push({
        x: res.x,
        z: res.z,
        yaw: 0,
        rig,
        vehicle: null,
        phase: 0,
        speechText: WARDEN_LINES[0],
        speechTimer: 3.5,
        active: true,
        dismissTimer: 0,
      });
    }
    if (level >= 2 && carCount < 1) {
      const ang = Math.random() * Math.PI * 2;
      const res = this.world.collideCircleBuildings(pp.x + Math.cos(ang) * 38, pp.z + Math.sin(ang) * 38, 2.2);
      const v = this._createVehicleEntity('inspector', res.x, res.z, 0, 0xf6f7fa, true);
      this.wardens.push({
        x: res.x,
        z: res.z,
        yaw: 0,
        rig: null,
        vehicle: v,
        phase: 0,
        speechText: 'פקח עירוני: לעצור בצד!',
        speechTimer: 4.0,
        active: true,
        dismissTimer: 0,
      });
    }
  }

  _spawnParticle(x, y, z, color, size = 0.45, life = 0.7, vy = 1.6) {
    const m = new THREE.Mesh(
      new THREE.DodecahedronGeometry(size, 0),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.75 })
    );
    m.position.set(x, y, z);
    this.scene.add(m);
    this.particles.push({
      mesh: m,
      vx: (Math.random() - 0.5) * 1.4,
      vy,
      vz: (Math.random() - 0.5) * 1.4,
      life,
      maxLife: life,
    });
  }

  _loop(now) {
    const dt = Math.min((now - this.lastTime) / 1000, 0.05);
    this.lastTime = now;
    this.update(dt);
    this.render();
    requestAnimationFrame((t) => this._loop(t));
  }

  update(dt) {
    this.timeNow += dt;
    if (this.state === 'paused') return;

    const sunset = this.mission && this.mission.id === 'challah'
      ? clamp(1 - this.mission.timeLeft / 75, 0, 0.75)
      : 0.0;
    this.world.updateAmbient(dt, this.timeNow, sunset);

    if (this.state === 'menu' || this.state === 'result') {
      this._updateTraffic(dt);
      this._updatePedestrians(dt);
      this._updateParticles(dt);
      this._updateCamera(dt);
      this.audio.updateDriving(0, false, 'minivan', false);
      return;
    }

    // Playing state
    this.beaconCooldown = Math.max(0, this.beaconCooldown - dt);
    this.wardenCooldown = Math.max(0, this.wardenCooldown - dt);
    if (this.wardenMsgTimer > 0) {
      this.wardenMsgTimer -= dt;
      if (this.wardenMsgTimer <= 0) this.wardenMsg = '';
    }
    if (this.player.speechTimer > 0) this.player.speechTimer -= dt;

    this._updatePlayer(dt);
    this._updateTraffic(dt);
    this._updateCollisions();
    this._updatePedestrians(dt);
    this._updateWardens(dt);
    this._updateMissions(dt);
    this._updateDroppedItems(dt);
    this._updateParticles(dt);
    this._updateCamera(dt);
    this._updateHUDLive();
    this._drawMinimap();
  }

  _updatePlayer(dt) {
    const up = this.keys.has('KeyW') || this.keys.has('ArrowUp');
    const dn = this.keys.has('KeyS') || this.keys.has('ArrowDown');
    const lt = this.keys.has('KeyA') || this.keys.has('ArrowLeft');
    const rt = this.keys.has('KeyD') || this.keys.has('ArrowRight');
    const sprint = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') || this.keys.has('Space');
    this.parkingStatus = '';

    if (!this.player.inVehicle) {
      this.audio.updateDriving(0, false, 'minivan', false);
      const ix = (rt ? 1 : 0) - (lt ? 1 : 0);
      const iz = (dn ? 1 : 0) - (up ? 1 : 0);
      if (ix !== 0 || iz !== 0) {
        // Camera-relative movement (feels like real 3D GTA!)
        const camDir = new THREE.Vector3();
        this.camera.getWorldDirection(camDir);
        camDir.y = 0;
        camDir.normalize();
        const right = new THREE.Vector3().crossVectors(camDir, new THREE.Vector3(0, 1, 0)).normalize();
        const move = camDir.multiplyScalar(-iz).add(right.multiplyScalar(ix)).normalize();

        const sp = sprint ? 9.5 : 5.6;
        const res = this.world.collideCircleBuildings(this.player.x + move.x * sp * dt, this.player.z + move.z * sp * dt, 0.65);
        this.player.x = res.x;
        this.player.z = res.z;
        const targetYaw = Math.atan2(-move.x, -move.z);
        this.player.yaw += angleDiff(this.player.yaw, targetYaw) * Math.min(1, 12 * dt);
        this.player.walkPhase += dt * (sprint ? 12 : 7.5);
      } else {
        this.player.walkPhase *= 0.82;
      }

      const rig = this.player.rig;
      const py = this.world.isOnRoad(this.player.x, this.player.z) ? 0.0 : 0.25;
      rig.group.position.set(this.player.x, py, this.player.z);
      rig.group.rotation.y = this.player.yaw;
      const sw = Math.sin(this.player.walkPhase) * 0.55;
      rig.leftLeg.rotation.x = sw;
      rig.rightLeg.rotation.x = -sw;
      rig.leftArm.rotation.x = -sw * 0.8;
      rig.rightArm.rotation.x = sw * 0.8;
      return;
    }

    // Driving vehicle!
    const v = this.player.inVehicle;
    const spec = v.spec;
    v.hornTimer = Math.max(0, v.hornTimer - dt);
    v.bumpCd = Math.max(0, v.bumpCd - dt);
    const throttle = (up ? 1 : 0) - (dn ? 1 : 0);
    const steer = (lt ? 1 : 0) - (rt ? 1 : 0);
    const handbrake = this.keys.has('Space');
    v.steer = steer;

    if (handbrake) {
      const dec = spec.brake * 1.4 * dt;
      v.speed = Math.abs(v.speed) <= dec ? 0 : v.speed - Math.sign(v.speed) * dec;
    } else if (throttle > 0) {
      v.speed += (v.speed < 0 ? spec.brake : spec.accel) * dt;
    } else if (throttle < 0) {
      v.speed -= (v.speed > 0 ? spec.brake : spec.accel * 0.65) * dt;
    } else {
      const roll = 10 * dt;
      v.speed = Math.abs(v.speed) <= roll ? 0 : v.speed - Math.sign(v.speed) * roll;
    }

    const onRoad = this.world.isOnRoad(v.x, v.z);
    const maxS = spec.maxSpeed * (onRoad ? 1 : 0.72);
    v.speed = clamp(v.speed, -spec.reverseSpeed, maxS);

    if (Math.abs(v.speed) > 0.5 && steer !== 0) {
      const dirSign = v.speed >= 0 ? 1 : -1;
      const sf = clamp(Math.abs(v.speed) / 8, 0.38, 1.05);
      v.yaw += steer * spec.turnRate * sf * dirSign * dt;
    }

    // Forward = (-sin(yaw), -cos(yaw))
    const fx = -Math.sin(v.yaw);
    const fz = -Math.cos(v.yaw);
    const grip = spec.grip * (handbrake ? 0.38 : 1.0) * dt;
    v.vx += (fx * v.speed - v.vx) * Math.min(1, grip);
    v.vz += (fz * v.speed - v.vz) * Math.min(1, grip);

    const res = this.world.collideCircleBuildings(v.x + v.vx * dt, v.z + v.vz * dt, v.radius);
    if (res.hit) {
      if (Math.abs(v.speed) > 6 && v.bumpCd <= 0) {
        v.bumpCd = 0.35;
        this.audio.playBump();
        this.shakeTimer = 0.16;
        this.shakeMag = 0.35;
        this._joltCargo(v, 0.45);
      }
      v.speed *= -0.22;
      v.vx *= 0.2;
      v.vz *= 0.2;
    }
    v.x = res.x;
    v.z = res.z;

    // Speed bumps ('bamperim')!
    if (this.world.isOnSpeedBump(v.x, v.z) && Math.abs(v.speed) > 10 && v.bumpCd <= 0) {
      v.bumpCd = 0.45;
      v.bumpY = 0.38;
      this.audio.playBump();
      this._joltCargo(v, Math.abs(v.speed) > 18 ? 0.42 : 0.22);
      if (v.cargoItems.length) this._toast('⚠ פס האטה! הורד מהירות!');
    }
    v.bumpY *= 0.82;

    // Suspension roll/pitch feel + wheels turning/spinning
    const targetRoll = -steer * (Math.abs(v.speed) / spec.maxSpeed) * 0.085;
    const targetPitch = (handbrake && v.speed > 4) ? -0.055 : throttle * 0.025;
    v.roll += (targetRoll - v.roll) * Math.min(1, 10 * dt);
    v.pitch += (targetPitch - v.pitch) * Math.min(1, 10 * dt);

    const drifting = handbrake && Math.abs(v.speed) > 8;
    if (drifting && Math.random() < 0.55) {
      this._spawnParticle(v.x - fx * 1.8, 0.35, v.z - fz * 1.8, 0xe8e4dc, 0.38, 0.55, 0.9);
    }
    if (v.hasChallah && Math.random() < 0.22) {
      this._spawnParticle(v.x, 2.4, v.z, 0xfff7e6, 0.32, 0.85, 2.0);
    }

    // Gemach roof cargo balance!
    if (v.cargoItems.length) {
      const stress = (Math.abs(steer) * (Math.abs(v.speed) / spec.maxSpeed) * 0.48 + (drifting ? 0.45 : 0) + (!onRoad && Math.abs(v.speed) > 6 ? 0.3 : 0)) * dt;
      const cool = Math.abs(steer) < 0.1 && onRoad ? 0.22 * dt : 0;
      v.cargoStability = clamp(v.cargoStability + stress - cool, 0, 1);
      v.cargoShake = v.cargoStability * 0.85;
      v.built.roofCargoGroup.rotation.z = Math.sin(this.timeNow * 24) * v.cargoShake * 0.14;
      if (v.cargoStability >= 0.99) this._dropOneCargo(v);
    }

    // Curb zone & Shkoyach/Shailah checks
    const cz = this.world.getCurbZone(v.x, v.z);
    if (cz) {
      if (cz.kind === 'blue_white') {
        this.parkingStatus = 'חניה חוקית ✓';
        if (Math.abs(v.speed) < 1.2) {
          v.legalParkTimer += dt;
          if (v.legalParkTimer > 1.5 && !this.neatParkAwarded) {
            this.neatParkAwarded = true;
            this._addScore(30, 'חניה מסודרת!');
          }
        }
        v.illegalParkTimer = 0;
      } else {
        this.parkingStatus = cz.kind === 'red_white' ? 'אדום-לבן!' : 'תחנת אוטובוס!';
        if (Math.abs(v.speed) < 1.8) {
          v.illegalParkTimer += dt;
          if (v.illegalParkTimer > 3.2) {
            v.illegalParkTimer = 0;
            this._raiseShailah(1.1, cz.kind === 'red_white' ? 'אדום-לבן!' : 'לא בתחנת אוטובוס!');
          }
        }
        this.neatParkAwarded = false;
      }
    } else {
      v.illegalParkTimer = 0;
      v.legalParkTimer = 0;
      if (Math.abs(v.speed) > 4) this.neatParkAwarded = false;
    }

    if (Math.abs(v.speed) > 26.5) {
      this.speedingTimer += dt;
      if (this.speedingTimer > 2.4) {
        this.speedingTimer = 0;
        this._raiseShailah(0.95, 'שכויח, הורד מהירות!');
      }
    } else {
      this.speedingTimer = Math.max(0, this.speedingTimer - dt * 0.5);
    }

    this._syncVehicleVisual(v, dt, handbrake || (dn && v.speed > 2));
    this.audio.updateDriving(Math.abs(v.speed) / spec.maxSpeed, true, v.kind, drifting);
    this.player.x = v.x;
    this.player.z = v.z;
    this.player.yaw = v.yaw;
  }

  _joltCargo(v, amt) {
    if (!v.cargoItems.length) return;
    v.cargoStability = clamp(v.cargoStability + amt, 0, 1);
    if (v.cargoStability >= 0.96) this._dropOneCargo(v);
  }

  _syncVehicleVisual(v, dt, braking) {
    const g = v.built.group;
    g.position.set(v.x, v.bumpY + (this.world.isOnRoad(v.x, v.z) ? 0 : 0.22), v.z);
    g.rotation.set(v.pitch, v.yaw, v.roll);
    for (const w of v.built.wheels) w.rotation.x -= (v.speed * dt) * 2.2;
    for (const fp of v.built.frontWheelPivots) fp.rotation.y = v.steer * 0.42;
    for (const bm of v.built.brakeLights) {
      bm.emissive.setHex(braking ? 0xff1111 : 0x440000);
      bm.emissiveIntensity = braking ? 2.0 : 0.4;
    }
    if (v.isInspector && v.built.lightbarLeft) {
      const flash = Math.floor(this.timeNow * 9) % 2 === 0;
      v.built.lightbarLeft.material.emissiveIntensity = flash ? 2.5 : 0.2;
      v.built.lightbarRight.material.emissiveIntensity = !flash ? 2.5 : 0.2;
      v.built.megaphoneRings.forEach((r, i) => {
        const p = ((this.timeNow * 2.4 + i * 0.5) % 1);
        r.scale.setScalar(0.7 + p * 2.8);
        r.material.opacity = (1 - p) * 0.72;
      });
    }
  }

  _updateTraffic(dt) {
    for (const v of this.vehicles) {
      if (!v.isAI || v.isInspector) {
        if (!v.isAI && v !== this.player.inVehicle) this._syncVehicleVisual(v, dt, false);
        continue;
      }
      v.aiTurnCd = Math.max(0, v.aiTurnCd - dt);
      if (v.aiStopTimer > 0) {
        v.aiStopTimer -= dt;
        v.speed = Math.max(0, v.speed - 20 * dt);
        this._syncVehicleVisual(v, dt, true);
        continue;
      }
      const fx = -Math.sin(v.yaw);
      const fz = -Math.cos(v.yaw);
      let blocked = false;
      const look = v.kind === 'bus' ? 14 : 10;
      for (const o of this.vehicles) {
        if (o === v) continue;
        const dx = o.x - v.x;
        const dz = o.z - v.z;
        const ahead = dx * fx + dz * fz;
        const side = Math.abs(dx * -fz + dz * fx);
        if (ahead > 1.5 && ahead < look && side < 2.6) {
          blocked = true;
          break;
        }
      }
      const target = blocked ? 0 : v.aiTargetSpeed;
      v.speed += (target - v.speed) * Math.min(1, (blocked ? 8 : 3) * dt);

      if (v.aiOrient === 'H') {
        const hr = H_ROADS[v.aiIdx];
        const laneZ = hr.z + (v.aiDir > 0 ? hr.width * 0.25 : -hr.width * 0.25);
        v.z += (laneZ - v.z) * Math.min(1, 5 * dt);
        v.yaw += angleDiff(v.yaw, v.aiDir > 0 ? -Math.PI / 2 : Math.PI / 2) * Math.min(1, 6 * dt);
        v.x += v.aiDir * v.speed * dt;
        if (v.x > WORLD_HALF_X - 18 && v.aiDir > 0) v.aiDir = -1;
        if (v.x < -WORLD_HALF_X + 18 && v.aiDir < 0) v.aiDir = 1;
        if (v.aiTurnCd <= 0) {
          for (let vi = 1; vi < V_ROADS.length - 1; vi++) {
            if (Math.abs(v.x - V_ROADS[vi].x) < 1.5 && Math.random() < 0.3) {
              v.aiOrient = 'V';
              v.aiIdx = vi;
              v.aiDir = Math.random() < 0.5 ? 1 : -1;
              v.aiTurnCd = 2.0;
              break;
            }
          }
        }
      } else {
        const vr = V_ROADS[v.aiIdx];
        const laneX = vr.x + (v.aiDir > 0 ? -vr.width * 0.25 : vr.width * 0.25);
        v.x += (laneX - v.x) * Math.min(1, 5 * dt);
        v.yaw += angleDiff(v.yaw, v.aiDir > 0 ? Math.PI : 0) * Math.min(1, 6 * dt);
        v.z += v.aiDir * v.speed * dt;
        if (v.z > WORLD_HALF_Z - 18 && v.aiDir > 0) v.aiDir = -1;
        if (v.z < -WORLD_HALF_Z + 18 && v.aiDir < 0) v.aiDir = 1;
        if (v.aiTurnCd <= 0) {
          for (let hi = 1; hi < H_ROADS.length - 1; hi++) {
            if (Math.abs(v.z - H_ROADS[hi].z) < 1.5 && Math.random() < 0.34) {
              v.aiOrient = 'H';
              v.aiIdx = hi;
              v.aiDir = Math.random() < 0.5 ? 1 : -1;
              v.aiTurnCd = 2.0;
              break;
            }
          }
        }
      }
      if (v.kind === 'bus' && v.aiTurnCd <= 0) {
        for (const bs of this.world.busStops) {
          if (Math.hypot(v.x - bs.x, v.z - bs.z) < 4.5) {
            v.aiStopTimer = 2.8;
            v.aiTurnCd = 7.0;
            break;
          }
        }
      }
      this._syncVehicleVisual(v, dt, blocked);
    }
  }

  _updateCollisions() {
    for (let i = 0; i < this.vehicles.length; i++) {
      const a = this.vehicles[i];
      for (let j = i + 1; j < this.vehicles.length; j++) {
        const b = this.vehicles[j];
        const dx = b.x - a.x;
        const dz = b.z - a.z;
        const d = Math.hypot(dx, dz);
        const minD = a.radius + b.radius;
        if (d > 0.01 && d < minD) {
          const nx = dx / d;
          const nz = dz / d;
          const ov = (minD - d) * 0.52;
          a.x -= nx * ov; a.z -= nz * ov;
          b.x += nx * ov; b.z += nz * ov;
          const pv = a === this.player.inVehicle ? a : b === this.player.inVehicle ? b : null;
          if (pv && Math.abs(pv.speed) > 6 && pv.bumpCd <= 0) {
            pv.bumpCd = 0.5;
            pv.speed *= 0.48;
            this.audio.playBump();
            this.shakeTimer = 0.14;
            this.shakeMag = 0.3;
            this._joltCargo(pv, 0.34);
            this._raiseShailah(0.7, 'זהירות בפנייה!');
          }
        }
      }
    }
  }

  _updatePedestrians(dt) {
    const pp = this.playerPos();
    const pv = this.player.inVehicle;
    for (const p of this.pedestrians) {
      if (!p.active) continue;
      p.hopTimer = Math.max(0, p.hopTimer - dt);
      p.hopCd = Math.max(0, p.hopCd - dt);
      if (p.speechTimer > 0) p.speechTimer -= dt;

      if (p.isFriend) {
        p.yaw = Math.atan2(-(pp.x - p.x), -(pp.z - p.z));
        p.rig.group.rotation.y = p.yaw;
        p.rig.group.position.y = 0.25 + (Math.sin(this.timeNow * 6) * 0.14 + 0.14);
        p.rig.rightArm.rotation.x = 2.4 + Math.sin(this.timeNow * 8) * 0.3;
        continue;
      }

      // Polite comic dodge hop — zero violence!
      if (pv && Math.abs(pv.speed) > 4) {
        const d = Math.hypot(p.x - pv.x, p.z - pv.z);
        const safe = pv.radius + 2.8;
        if (d < safe) {
          const ang = Math.atan2(p.z - pv.z, p.x - pv.x);
          const res = this.world.collideCircleBuildings(p.x + Math.cos(ang) * (safe - d + 0.6), p.z + Math.sin(ang) * (safe - d + 0.6), 0.7);
          p.x = res.x;
          p.z = res.z;
          if (p.hopCd <= 0) {
            p.hopTimer = 0.45;
            p.hopCd = 3.0;
            this.audio.playPedHop();
            p.speechText = PEDESTRIAN_LINES[Math.floor(Math.random() * PEDESTRIAN_LINES.length)];
            p.speechTimer = 2.5;
          }
        }
      }

      const blk = this.world.sidewalkBlocks[p.blockIdx];
      const nextEdge = p.cw ? (p.edge + 1) % 4 : (p.edge + 3) % 4;
      const target = this._pointOnBlock(blk, nextEdge, 0.08);
      const dx = target.x - p.x;
      const dz = target.z - p.z;
      const d = Math.hypot(dx, dz);
      if (d < 1.2) {
        p.edge = nextEdge;
      } else {
        p.yaw = Math.atan2(-dx, -dz);
        p.x += (dx / d) * p.speed * dt;
        p.z += (dz / d) * p.speed * dt;
        p.phase += dt * p.speed * 2.1;
      }
      const hopY = p.hopTimer > 0 ? Math.sin((p.hopTimer / 0.45) * Math.PI) * 0.95 : 0;
      p.rig.group.position.set(p.x, 0.25 + hopY, p.z);
      p.rig.group.rotation.y = p.yaw;
      const sw = Math.sin(p.phase) * 0.42;
      p.rig.leftLeg.rotation.x = sw;
      p.rig.rightLeg.rotation.x = -sw;
      p.rig.leftArm.rotation.x = -sw * 0.6;
      p.rig.rightArm.rotation.x = sw * 0.6;
    }
  }

  _updateWardens(dt) {
    const pp = this.playerPos();
    const pv = this.player.inVehicle;
    if (this.shailah > 0) {
      const calm = !pv || Math.abs(pv.speed) < 16;
      this.shailah = Math.max(0, this.shailah - (calm ? 0.16 : 0.04) * dt);
    }

    for (const w of this.wardens) {
      if (!w.active) continue;
      if (w.speechTimer > 0) w.speechTimer -= dt;
      if (this.shailah < 0.18) {
        w.dismissTimer += dt;
        if (w.dismissTimer > 2.2) {
          w.active = false;
          if (w.rig) this.scene.remove(w.rig.group);
          if (w.vehicle) {
            this.scene.remove(w.vehicle.built.group);
            this.vehicles = this.vehicles.filter((x) => x !== w.vehicle);
          }
        }
        continue;
      }
      w.dismissTimer = 0;
      if (w.vehicle) {
        const v = w.vehicle;
        const dx = pp.x - v.x;
        const dz = pp.z - v.z;
        const dist = Math.hypot(dx, dz);
        v.yaw += angleDiff(v.yaw, Math.atan2(-dx, -dz)) * Math.min(1, 3.6 * dt);
        const tsp = dist > 10 ? 22 : 8;
        v.speed += (tsp - v.speed) * Math.min(1, 3 * dt);
        const res = this.world.collideCircleBuildings(v.x - Math.sin(v.yaw) * v.speed * dt, v.z - Math.cos(v.yaw) * v.speed * dt, v.radius);
        v.x = res.x; v.z = res.z;
        w.x = v.x; w.z = v.z;
        this._syncVehicleVisual(v, dt, dist < 9);
        if (w.speechTimer <= 0 && dist < 28) {
          w.speechText = WARDEN_LINES[Math.floor(Math.random() * WARDEN_LINES.length)];
          w.speechTimer = 3.2;
          this.audio.playMegaphone();
        }
        if (dist < 6.8 && this.wardenCooldown <= 0 && (!pv || Math.abs(pv.speed) < 9)) {
          this._issueWarning();
        }
      } else {
        const dx = pp.x - w.x;
        const dz = pp.z - w.z;
        const dist = Math.hypot(dx, dz);
        if (dist > 1.2) {
          w.yaw = Math.atan2(-dx, -dz);
          const sp = 7.2;
          const res = this.world.collideCircleBuildings(w.x + (dx / dist) * sp * dt, w.z + (dz / dist) * sp * dt, 0.8);
          w.x = res.x; w.z = res.z;
          w.phase += dt * 9;
        }
        w.rig.group.position.set(w.x, 0.25, w.z);
        w.rig.group.rotation.y = w.yaw;
        const sw = Math.sin(w.phase) * 0.5;
        w.rig.leftLeg.rotation.x = sw;
        w.rig.rightLeg.rotation.x = -sw;
        w.rig.megaphoneRings.forEach((r, i) => {
          const p = ((this.timeNow * 2.4 + i * 0.5) % 1);
          r.scale.setScalar(0.6 + p * 2.5);
          r.material.opacity = (1 - p) * 0.72;
        });
        if (dist < 4.5 && this.wardenCooldown <= 0 && (!pv || Math.abs(pv.speed) < 8)) {
          this._issueWarning();
        }
      }
    }
    this.wardens = this.wardens.filter((w) => w.active);
  }

  _issueWarning() {
    this.wardenCooldown = 4.5;
    this.shailah = 0;
    this.wardenMsg = 'אזהרת חניה ידידותית!';
    this.wardenMsgTimer = 3.2;
    this._addScore(-40, 'אזהרת חניה!');
    this.audio.playTicket();
  }

  _updateMissions(dt) {
    const pp = this.playerPos();
    // Show active 3D vertical light pillars
    const activeIds = this.mission ? this.mission.targets : ['bakery', 'synagogue', 'gemach'];
    for (const [id, bm] of Object.entries(this.world.beaconMeshes)) {
      const show = activeIds.includes(id);
      bm.group.visible = show;
      if (show) {
        bm.ring.scale.setScalar(1 + Math.sin(this.timeNow * 4.5) * 0.14);
        bm.beam.material.opacity = this.mission ? 0.24 + Math.sin(this.timeNow * 4) * 0.08 : 0.13;
      }
    }

    if (!this.mission) {
      this.guideArrow.visible = false;
      if (this.beaconCooldown <= 0) {
        for (const [bid, mid] of [['bakery', 'challah'], ['synagogue', 'minyan'], ['gemach', 'gemach']]) {
          const lm = this.world.landmarks[bid];
          if (Math.hypot(pp.x - lm.x, pp.z - lm.z) < 5.5) {
            this.startMission(mid);
            return;
          }
        }
      }
      return;
    }

    const m = this.mission;
    m.timeLeft -= dt;
    if (m.id === 'challah' && m.timeLeft < 16 && !m.sirenPlayed) {
      m.sirenPlayed = true;
      this.audio.playSiren();
      this._toast('📣 צפירת שבת עוד רגע! מהרו!');
    }
    if (m.timeLeft <= 0) {
      this._finishMission(false, 'הזמן אזל!', 'לא הספקתם לפני הצפירה — נסו שוב!');
      return;
    }

    // Guide arrow pointing to nearest target
    let nearest = null;
    let bestD = 1e9;
    for (const tid of m.targets) {
      const lm = this.world.landmarks[tid];
      if (!lm) continue;
      const d = Math.hypot(lm.x - pp.x, lm.z - pp.z);
      if (d < bestD) { bestD = d; nearest = lm; }
    }
    if (nearest && bestD > 8) {
      this.guideArrow.visible = true;
      this.guideArrow.position.set(pp.x, (this.player.inVehicle ? 4.4 : 3.2) + Math.sin(this.timeNow * 4.5) * 0.25, pp.z);
      this.guideArrow.rotation.y = Math.atan2(-(nearest.x - pp.x), -(nearest.z - pp.z));
    } else {
      this.guideArrow.visible = false;
    }

    if (m.id === 'challah') {
      if (m.stage === 'pickup') {
        const bk = this.world.landmarks.bakery;
        if (Math.hypot(pp.x - bk.x, pp.z - bk.z) < 8.5) this._loadChallah();
      } else {
        for (const tid of [...m.targets]) {
          const lm = this.world.landmarks[tid];
          if (Math.hypot(pp.x - lm.x, pp.z - lm.z) < 9.5) {
            m.targets = m.targets.filter((x) => x !== tid);
            m.done += 1;
            this._addScore(150, `נמסר ל${lm.name}!`);
            this.audio.playDeliver();
            for (let i = 0; i < 16; i++) this._spawnParticle(lm.x, 1.8, lm.z, [0xf7c948, 0x3ea866, 0x3a7be0][i % 3], 0.35, 1.1, 4.0);
            if (!m.targets.length) {
              this._finishMission(true, 'שבת שלום! 🎉', 'כל 3 המשפחות קיבלו חלות חמות וקוגל בזמן!');
              return;
            }
          }
        }
      }
    } else if (m.id === 'minyan') {
      const pv = this.player.inVehicle;
      if (m.stage === 'pickup') {
        for (const tid of [...m.targets]) {
          const lm = this.world.landmarks[tid];
          if (Math.hypot(pp.x - lm.x, pp.z - lm.z) < 9.5) {
            if (!pv || !pv.spec.canMinyan) {
              this._toast('עלו על מאזדה 5, מונית, ואן או אוטובוס!');
              continue;
            }
            m.targets = m.targets.filter((x) => x !== tid);
            m.done += 1;
            pv.passengers.push(lm.name);
            const fp = this.friendPeds.find((f) => f.friendId === tid);
            if (fp) { fp.active = false; fp.rig.group.visible = false; }
            this._addScore(120, `${FRIEND_LINES[m.done % FRIEND_LINES.length]}`);
            this.audio.playPickup();
            if (!m.targets.length) {
              m.stage = 'return';
              m.targets = ['synagogue'];
              m.objective = 'כולם ברכב! סעו במהירות לבית מדרש אור שלום!';
            }
          }
        }
      } else {
        const syn = this.world.landmarks.synagogue;
        if (Math.hypot(pp.x - syn.x, pp.z - syn.z) < 10.5) {
          this._finishMission(true, 'ברכו! הספקנו למניין! 🎉', 'יוסי, מנדל וחיים הגיעו בדיוק לתחילת התפילה!');
        }
      }
    } else if (m.id === 'gemach') {
      const pv = this.player.inVehicle;
      if (m.stage === 'pickup') {
        const g = this.world.landmarks.gemach;
        if (Math.hypot(pp.x - g.x, pp.z - g.z) < 10.0) {
          if (!pv || !pv.spec.canGemach) {
            this._toast('דרוש מאזדה 5, ואן או אוטובוס כדי להעמיס כיסאות!');
          } else {
            this._loadGemach(pv);
          }
        }
      } else {
        const sh = this.world.landmarks.shtiebel;
        if (Math.hypot(pp.x - sh.x, pp.z - sh.z) < 10.5) {
          const intact = Math.max(0, m.total - m.lost);
          this._finishMission(true, 'מזל טוב! הרהיטים הגיעו! 🎉', `${intact}/${m.total} כיסאות ושולחנות הגיעו בשלום לשטייבל הגבעה!`, intact * 60);
        }
      }
    }
  }

  _finishMission(success, headline, summary, extraBonus = 0) {
    const meta = MISSION_META[this.mission.id];
    const timeBonus = success ? Math.round(this.mission.timeLeft * 6) : 0;
    const total = success ? meta.reward + timeBonus + extraBonus : 0;
    if (success) {
      this.completedIds.add(this.mission.id);
      this._addScore(total);
      this.audio.playWin();
    } else {
      this.audio.playSiren();
    }
    this.lastResult = { id: this.mission.id, title: meta.title, success, headline, summary, reward: success ? meta.reward : 0, timeBonus, extraBonus, total };
    this.mission = null;
    this.guideArrow.visible = false;
    this._clearMissionObjects();

    document.getElementById('res-title').textContent = headline;
    document.getElementById('res-sub').textContent = summary;
    document.getElementById('res-stats').textContent = success ? `סה״כ: +${total} שכויח! (בונוס זמן: +${timeBonus})` : '';
    this.state = 'result';
    this._syncOverlays();
    this._updateHUDStatic();
  }

  _updateDroppedItems(dt) {
    for (const d of this.droppedItems) {
      d.life -= dt;
      d.x += d.vx * dt;
      d.z += d.vz * dt;
      d.vx *= 0.92;
      d.vz *= 0.92;
      d.vy -= 18 * dt;
      d.y += d.vy * dt;
      if (d.y < 0.25) {
        d.y = 0.25;
        d.vy = d.bounced ? 0 : -d.vy * 0.35;
        d.bounced = true;
      }
      d.mesh.position.set(d.x, d.y, d.z);
      d.mesh.rotation.y += dt * (d.bounced ? 0 : 2.5);
    }
    const dead = this.droppedItems.filter((d) => d.life <= 0);
    for (const d of dead) this.scene.remove(d.mesh);
    this.droppedItems = this.droppedItems.filter((d) => d.life > 0);
  }

  _updateParticles(dt) {
    for (const pt of this.particles) {
      pt.life -= dt;
      pt.mesh.position.x += pt.vx * dt;
      pt.mesh.position.y += pt.vy * dt;
      pt.mesh.position.z += pt.vz * dt;
      pt.mesh.scale.setScalar(0.8 + (1 - pt.life / pt.maxLife) * 1.4);
      pt.mesh.material.opacity = Math.max(0, (pt.life / pt.maxLife) * 0.75);
    }
    const dead = this.particles.filter((p) => p.life <= 0);
    for (const p of dead) this.scene.remove(p.mesh);
    this.particles = this.particles.filter((p) => p.life > 0);
  }

  _updateCamera(dt) {
    const pp = this.playerPos();
    if (this.state === 'menu') {
      // Sweeping golden helicopter showcase orbit around Zalman's Bakery, Kikar Shabbat & Beit Midrash!
      const ang = this.timeNow * 0.14;
      const cx = -10 + Math.sin(ang) * 48;
      const cz = -42 + Math.cos(ang * 0.8) * 34;
      this.camera.position.set(cx + Math.cos(ang) * 28, 22, cz + Math.sin(ang) * 28);
      this.camera.lookAt(-6, 4, -44);
      this.camera.fov = 58;
      this.camera.updateProjectionMatrix();
      this.sun.position.set(55, 82, -62);
      this.sun.target.position.set(-10, 0, -40);
      return;
    }

    const v = this.player.inVehicle;
    const yaw = (v ? v.yaw : this.player.yaw) + this.orbitYawOffset;
    let dist = v ? 11.2 : 7.4;
    let height = v ? 4.8 : 3.4;
    if (this.camMode === 1) { dist = v ? 18.5 : 12.5; height = v ? 9.5 : 6.8; }
    else if (this.camMode === 2) { dist = 4.0; height = 38.0; }

    // Subtle speed pull-back & FOV kick (classic GTA rush!)
    const spNorm = v ? Math.abs(v.speed) / v.spec.maxSpeed : 0;
    const targetFov = this.camMode === 2 ? 55 : 60 + spNorm * 14;
    this.camera.fov += (targetFov - this.camera.fov) * Math.min(1, 6 * dt);
    this.camera.updateProjectionMatrix();

    const desiredPos = new THREE.Vector3(
      pp.x + Math.sin(yaw) * (dist + spNorm * 2.5),
      height,
      pp.z + Math.cos(yaw) * (dist + spNorm * 2.5)
    );
    const desiredLook = new THREE.Vector3(
      pp.x - Math.sin(yaw) * (this.camMode === 2 ? 0.5 : 4.2),
      v ? 1.8 : 1.7,
      pp.z - Math.cos(yaw) * (this.camMode === 2 ? 0.5 : 4.2)
    );

    this.camPos.lerp(desiredPos, Math.min(1, 7.2 * dt));
    this.camLook.lerp(desiredLook, Math.min(1, 10.0 * dt));

    if (this.shakeTimer > 0) {
      this.shakeTimer -= dt;
      this.camera.position.set(
        this.camPos.x + (Math.random() - 0.5) * this.shakeMag,
        this.camPos.y + (Math.random() - 0.5) * this.shakeMag,
        this.camPos.z + (Math.random() - 0.5) * this.shakeMag
      );
    } else {
      this.camera.position.copy(this.camPos);
    }
    this.camera.lookAt(this.camLook);

    // Keep shadow map razor-sharp around player!
    this.sun.position.set(pp.x + 42, 72, pp.z - 46);
    this.sun.target.position.set(pp.x, 0, pp.z);
  }

  _updateHUDLive() {
    document.getElementById('hud-score').textContent = this.score.toLocaleString();

    // 5 Shailah Megaphone stars
    const starsEl = document.getElementById('hud-stars');
    const level = this.shailah > 0.2 ? Math.ceil(this.shailah) : 0;
    let html = '';
    for (let i = 0; i < 5; i++) {
      html += `<span class="star ${i < level ? 'active' : ''}">📢</span>`;
    }
    starsEl.innerHTML = html;
    document.getElementById('hud-warden-msg').textContent = this.wardenMsg || (level > 0 ? 'הפקח בעקבותיך!' : 'שכונה שקטה ✓');

    // Mission card vs free roam quick chips
    const mBox = document.getElementById('hud-mission');
    const fBox = document.getElementById('hud-freeroam');
    if (this.mission) {
      mBox.classList.remove('hidden');
      fBox.classList.add('hidden');
      const m = this.mission;
      document.getElementById('m-title').textContent = m.title;
      document.getElementById('m-obj').textContent = m.objective;
      const secs = Math.max(0, Math.ceil(m.timeLeft));
      const tEl = document.getElementById('m-timer');
      tEl.textContent = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}`;
      tEl.style.background = secs < 18 ? '#d63b3b' : secs < 35 ? '#e09124' : '#2ea866';
      const prog = m.id === 'gemach'
        ? (m.stage === 'pickup' ? 'העמסה בגמ"ח' : `${m.total - m.lost}/${m.total} רהיטים`)
        : `${m.done}/${m.total}`;
      document.getElementById('m-prog').textContent = `התקדמות: ${prog}`;
      const stabWrap = document.getElementById('m-stab-wrap');
      if (m.id === 'gemach' && this.player.inVehicle && this.player.inVehicle.cargoItems.length) {
        stabWrap.classList.remove('hidden');
        document.getElementById('m-stab-fill').style.width = `${Math.round(this.player.inVehicle.cargoStability * 100)}%`;
      } else {
        stabWrap.classList.add('hidden');
      }
    } else {
      mBox.classList.add('hidden');
      fBox.classList.remove('hidden');
    }

    // Bottom-left street + speedometer + prompt
    const pp = this.playerPos();
    document.getElementById('hud-street').textContent = this.world.getRoadName(pp.x, pp.z);
    const v = this.player.inVehicle;
    if (v) {
      document.getElementById('hud-veh').textContent = `${v.spec.name}${this.parkingStatus ? ' • ' + this.parkingStatus : ''}`;
      document.getElementById('hud-speed').textContent = `${Math.round(Math.abs(v.speed) * 3.2)} קמ״ש`;
      document.getElementById('hud-hint').textContent = '[E] יציאה • [H] צופר • [Space] דריפט • [V] מצלמה • [R] רדיו';
    } else {
      const nv = this._nearestVehicle();
      document.getElementById('hud-veh').textContent = 'שלמה (ברגל)';
      document.getElementById('hud-speed').textContent = nv ? `לחץ [E] לעלות: ${nv.spec.shortName}` : 'הליכה בשכונה';
      document.getElementById('hud-hint').textContent = '[WASD] תנועה • [Shift] ריצה • [1/2/3] משימה • [V] מצלמה';
    }
  }

  _drawMinimap() {
    const ctx = this.minimapCtx;
    const w = this.minimapCanvas.width;
    const h = this.minimapCanvas.height;
    ctx.fillStyle = '#243044';
    ctx.fillRect(0, 0, w, h);

    const sx = w / (WORLD_HALF_X * 2);
    const sz = h / (WORLD_HALF_Z * 2);
    const toX = (x) => (x + WORLD_HALF_X) * sx;
    const toY = (z) => (z + WORLD_HALF_Z) * sz;

    // Blocks
    ctx.fillStyle = '#6f685a';
    for (const blk of this.world.sidewalkBlocks) {
      ctx.fillRect(toX(blk.minX), toY(blk.minZ), (blk.maxX - blk.minX) * sx, (blk.maxZ - blk.minZ) * sz);
    }
    // Roads
    ctx.fillStyle = '#b4b8bf';
    for (const hr of H_ROADS) ctx.fillRect(0, toY(hr.z - hr.width / 2), w, hr.width * sz);
    for (const vr of V_ROADS) ctx.fillRect(toX(vr.x - vr.width / 2), 0, vr.width * sx, h);

    // Landmarks
    for (const lm of Object.values(this.world.landmarks)) {
      if (!['bakery', 'synagogue', 'gemach', 'shtiebel'].includes(lm.id)) continue;
      ctx.fillStyle = '#' + lm.color.toString(16).padStart(6, '0');
      ctx.beginPath();
      ctx.arc(toX(lm.x), toY(lm.z), 4, 0, Math.PI * 2);
      ctx.fill();
    }

    // Active targets pulsing
    if (this.mission) {
      const r = 5 + Math.sin(this.timeNow * 7) * 2.5;
      ctx.strokeStyle = this.mission.color;
      ctx.lineWidth = 2;
      for (const tid of this.mission.targets) {
        const lm = this.world.landmarks[tid];
        if (!lm) continue;
        ctx.beginPath();
        ctx.arc(toX(lm.x), toY(lm.z), r, 0, Math.PI * 2);
        ctx.stroke();
      }
    }

    // Wardens flashing orange
    for (const wd of this.wardens) {
      ctx.fillStyle = Math.floor(this.timeNow * 8) % 2 === 0 ? '#ff9922' : '#3399ff';
      ctx.beginPath();
      ctx.arc(toX(wd.x), toY(wd.z), 4, 0, Math.PI * 2);
      ctx.fill();
    }

    // Player heading triangle
    const pp = this.playerPos();
    const pyaw = this.player.inVehicle ? this.player.inVehicle.yaw : this.player.yaw;
    ctx.save();
    ctx.translate(toX(pp.x), toY(pp.z));
    ctx.rotate(-pyaw);
    ctx.fillStyle = '#ffd54a';
    ctx.strokeStyle = '#141c2c';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, -6);
    ctx.lineTo(4.5, 5);
    ctx.lineTo(-4.5, 5);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  _updateSpeechBubbles() {
    if (this.state !== 'playing') {
      this.bubbleLayer.innerHTML = '';
      return;
    }
    const items = [];
    const proj = (x, y, z, text, cls = '') => {
      const v = new THREE.Vector3(x, y, z).project(this.camera);
      if (v.z > 1 || v.z < -1) return;
      const sx = (v.x * 0.5 + 0.5) * window.innerWidth;
      const sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
      if (sx < 40 || sx > window.innerWidth - 40 || sy < 40 || sy > window.innerHeight - 40) return;
      items.push(`<div class="bubble ${cls}" style="left:${sx.toFixed(0)}px;top:${sy.toFixed(0)}px">${text}</div>`);
    };

    if (this.player.speechTimer > 0) {
      const pp = this.playerPos();
      proj(pp.x, 3.0, pp.z, this.player.speechText, 'player');
    }
    for (const p of this.pedestrians) {
      if (p.active && p.speechTimer > 0 && p.speechText) {
        if (Math.hypot(p.x - this.camera.position.x, p.z - this.camera.position.z) < 42) {
          proj(p.x, 2.7, p.z, p.isFriend ? `${p.friendName}: ${p.speechText}` : p.speechText, p.isFriend ? 'friend' : '');
        }
      }
    }
    for (const w of this.wardens) {
      if (w.active && w.speechTimer > 0 && w.speechText) {
        proj(w.x, w.vehicle ? 3.2 : 2.8, w.z, w.speechText, 'warden');
      }
    }
    this.bubbleLayer.innerHTML = items.join('');
  }

  render() {
    this.renderer.render(this.scene, this.camera);
    this._updateSpeechBubbles();
  }
}

new GeulaCity3D();
