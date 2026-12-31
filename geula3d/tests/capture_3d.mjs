import http from 'http';
import fs from 'fs';
import path from 'path';
import { spawn } from 'child_process';

const APP_DIR = path.resolve(process.cwd(), 'app');
const SHOT_DIR = process.env.SHOT_DIR || '/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/22231ab6-afa6-411f-9af2-ff6bb70de2ea/scratch/3d';
fs.mkdirSync(SHOT_DIR, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
};

const srv = http.createServer((req, res) => {
  const rel = decodeURIComponent((req.url || '/').split('?')[0]);
  const f = path.join(APP_DIR, rel === '/' ? 'index.html' : rel);
  if (!fs.existsSync(f)) { res.writeHead(404); res.end('404'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});

await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${srv.address().port}/`;

const chrome = spawn('google-chrome', [
  '--headless=new',
  '--no-sandbox',
  '--disable-dev-shm-usage',
  '--disable-gpu-sandbox',
  '--ignore-gpu-blocklist',
  '--enable-webgl',
  '--use-gl=angle',
  '--use-angle=swiftshader-webgl',
  '--enable-unsafe-swiftshader',
  '--window-size=1280,720',
  '--remote-debugging-port=9229',
  'about:blank',
], { stdio: 'ignore' });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets;
for (let i = 0; i < 40; i++) {
  try {
    targets = await (await fetch('http://127.0.0.1:9229/json')).json();
    if (targets.length) break;
  } catch {}
  await sleep(250);
}
const page = targets.find((t) => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));

let idSeq = 1;
const pending = new Map();
const errors = [];
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(msg.error);
    else resolve(msg.result);
  } else if (msg.method === 'Runtime.exceptionThrown') {
    errors.push(JSON.stringify(msg.params.exceptionDetails));
  } else if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') {
    errors.push(JSON.stringify(msg.params.args));
  }
};
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = idSeq++;
  pending.set(id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params }));
});

await send('Runtime.enable');
await send('Page.enable');
await send('Page.navigate', { url });

// Wait until __GEULA__ initializes
let ready = false;
for (let i = 0; i < 60; i++) {
  const r = await send('Runtime.evaluate', { expression: 'Boolean(window.__GEULA__)', returnByValue: true });
  if (r.result?.value) { ready = true; break; }
  await sleep(300);
}
if (!ready) {
  console.error('FAILED to initialize __GEULA__! Errors:', errors);
  chrome.kill(); srv.close(); process.exit(1);
}

const evalJS = async (expr) => {
  const r = await send('Runtime.evaluate', { expression: `(() => { ${expr} })()`, returnByValue: true });
  if (r.exceptionDetails) {
    errors.push('evalJS: ' + JSON.stringify(r.exceptionDetails));
  }
  return r;
};
const shot = async (name) => {
  await evalJS('window.__GEULA__._updateHUDLive(); window.__GEULA__._drawMinimap(); window.__GEULA__.render();');
  await sleep(250);
  const { data } = await send('Page.captureScreenshot', { format: 'png' });
  const fp = path.join(SHOT_DIR, name);
  fs.writeFileSync(fp, Buffer.from(data, 'base64'));
  console.log('Saved', fp);
};

// 1. Live 3D Main Menu
await evalJS('window.__GEULA__.timeNow = 2.0; window.__GEULA__.update(0.016);');
await shot('01_menu_3d.png');

// 2. Behind Mazda 5 outside Zalman's Bakery (GTA Chase Cam!)
await evalJS(`
  const g = window.__GEULA__;
  g.startFreeRoam();
  g.player.x = -41; g.player.z = -42.5;
  g.toggleVehicle();
  const v = g.player.inVehicle;
  v.x = -44; v.z = -45.5; v.yaw = -Math.PI/2; v.speed = 6;
  g._syncVehicleVisual(v, 0.016, false);
  g.camera.position.set(-56, 4.4, -45.5);
  g.camera.lookAt(-38, 2.0, -45.5);
  g.sun.position.set(-44 + 42, 72, -45.5 - 46);
  g.sun.target.position.set(-44, 0, -45.5);
  g.update = () => {};
`);
await shot('02_driving_bakery_3d.png');

// 3. Beit Midrash Or Shalom Dome & Kikar Shabbat Fountain
await evalJS(`
  const g = window.__GEULA__;
  const v = g.player.inVehicle;
  v.x = 16; v.z = -43; v.yaw = 0; v.speed = 0;
  g._syncVehicleVisual(v, 0.016, false);
  g.camera.position.set(16, 7.2, -21);
  g.camera.lookAt(16, 9.0, -64);
  g.sun.position.set(58, 72, -90);
  g.sun.target.position.set(16, 0, -52);
`);
await shot('03_synagogue_3d.png');

// 4. Driving under colorful hanging laundry in narrow Mea Shearim Alley!
await evalJS(`
  const g = window.__GEULA__;
  const v = g.player.inVehicle;
  v.x = -14; v.z = -34; v.yaw = 0; v.speed = 12;
  g._syncVehicleVisual(v, 0.016, false);
  g.camera.position.set(-14, 4.0, -21);
  g.camera.lookAt(-14, 4.6, -48);
`);
await shot('04_laundry_alley_3d.png');

// 5. Walking on foot as Shloime near Bakery & Haredi pedestrians
await evalJS(`
  const g = window.__GEULA__;
  g.toggleVehicle();
  g.player.x = -42; g.player.z = -39.5; g.player.yaw = Math.PI;
  g.player.rig.group.position.set(-42, 0.25, -39.5);
  g.player.rig.group.rotation.y = Math.PI;
  g.camera.position.set(-42, 3.3, -46.5);
  g.camera.lookAt(-42, 1.8, -36);
`);
await shot('05_on_foot_3d.png');

// 6. Gemach Delivery: 3D folding chairs & tables strapped onto Mazda 5 roof + stability bar!
await evalJS(`
  const g = window.__GEULA__;
  g.startMission('gemach');
  g.player.x = g.vehicles[0].x; g.player.z = g.vehicles[0].z;
  g.toggleVehicle();
  const v = g.player.inVehicle;
  g._loadGemach(v);
  v.x = 12; v.z = -48; v.yaw = -Math.PI/2; v.cargoStability = 0.65;
  g._syncVehicleVisual(v, 0.016, false);
  g.camera.position.set(1, 5.2, -41.5);
  g.camera.lookAt(14, 2.3, -48);
`);
await shot('06_gemach_roof_3d.png');

// 7. Warden & Inspector Car Chase with flashing lights & megaphone speech bubbles!
await evalJS(`
  const g = window.__GEULA__;
  g.startFreeRoam();
  const v = g.player.inVehicle;
  v.x = 16; v.z = -47; v.yaw = -Math.PI/2; v.speed = 0;
  g._syncVehicleVisual(v, 0.016, true);
  g._raiseShailah(2.5, 'אדום-לבן!');
  for (const w of g.wardens) {
    if (!w.vehicle) {
      w.x = 9; w.z = -42; w.yaw = -Math.PI/2;
      w.rig.group.position.set(w.x, 0.25, w.z);
      w.rig.group.rotation.y = w.yaw;
      w.rig.megaphoneRings.forEach((r,i)=>{r.scale.setScalar(1.4+i*0.9);r.material.opacity=0.72;});
      w.speechText = 'אדוני! הזז את המאזדה!'; w.speechTimer = 10;
    } else {
      w.vehicle.x = 24; w.vehicle.z = -48.5; w.vehicle.yaw = Math.PI/2;
      w.x = 24; w.z = -48.5;
      g._syncVehicleVisual(w.vehicle, 0.016, true);
      w.speechText = 'לא בתחנת אוטובוס!'; w.speechTimer = 10;
    }
  }
  g.camera.position.set(16, 6.2, -31);
  g.camera.lookAt(16, 1.8, -48);
`);
await shot('07_warden_chase_3d.png');

console.log('Runtime errors count:', errors.length);
if (errors.length) console.log('Errors:', errors);

ws.close();
chrome.kill();
srv.close();
process.exit(errors.length ? 1 : 0);
