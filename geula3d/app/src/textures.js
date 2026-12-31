// Procedural CanvasTextures for Jerusalem stone walls, windows, signs, awnings, curbs & asphalt

import * as THREE from '../vendor/three.module.min.js';

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return { c, ctx: c.getContext('2d') };
}

function finalizeTex(canvas, repeatX = 1, repeatY = 1) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  if (repeatX !== 1 || repeatY !== 1) {
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(repeatX, repeatY);
  }
  tex.anisotropy = 4;
  return tex;
}

export function createStoneFacadeTexture(baseHex, shutterHex, floors = 3, cols = 4) {
  const { c, ctx } = makeCanvas(512, 512);
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 512, 512);

  // Subtle Jerusalem ashlar stone block pattern
  const rows = 16;
  const bh = 512 / rows;
  for (let r = 0; r < rows; r++) {
    const offset = (r % 2) * 32;
    for (let x = -32; x < 544; x += 64) {
      const shade = ((r * 7 + x) % 19) - 9;
      ctx.fillStyle = `rgba(${shade > 0 ? 255 : 60}, ${shade > 0 ? 245 : 40}, ${shade > 0 ? 225 : 20}, ${Math.abs(shade) * 0.008})`;
      ctx.fillRect(x + offset + 1, r * bh + 1, 62, bh - 2);
      ctx.strokeStyle = 'rgba(130, 108, 76, 0.25)';
      ctx.lineWidth = 2;
      ctx.strokeRect(x + offset, r * bh, 64, bh);
    }
  }

  // Horizontal cornice band between floors
  const fh = 420 / Math.max(1, floors);
  for (let f = 0; f < floors; f++) {
    const fy = 26 + f * fh;
    ctx.fillStyle = 'rgba(165, 142, 104, 0.5)';
    ctx.fillRect(0, fy + fh - 10, 512, 8);

    const cw = 512 / cols;
    for (let i = 0; i < cols; i++) {
      const wx = i * cw + cw * 0.22;
      const ww = cw * 0.56;
      const wy = fy + 16;
      const wh = fh * 0.56;

      // Stone frame
      ctx.fillStyle = '#d4c09a';
      ctx.fillRect(wx - 6, wy - 6, ww + 12, wh + 14);
      // Window recess (warm subtle interior glass reflection!)
      const grad = ctx.createLinearGradient(wx, wy, wx, wy + wh);
      grad.addColorStop(0, '#2a3d56');
      grad.addColorStop(0.5, '#3b5778');
      grad.addColorStop(1, '#584e42');
      ctx.fillStyle = grad;
      ctx.fillRect(wx, wy, ww, wh);
      // Cross mullion
      ctx.fillStyle = '#e8dfc8';
      ctx.fillRect(wx + ww / 2 - 2, wy, 4, wh);
      ctx.fillRect(wx, wy + wh * 0.52, ww, 4);
      // Shutters on sides (iconic!)
      ctx.fillStyle = shutterHex;
      ctx.fillRect(wx - 12, wy, 10, wh);
      ctx.fillRect(wx + ww + 2, wy, 10, wh);
      // Window sill
      ctx.fillStyle = '#efe2c6';
      ctx.fillRect(wx - 10, wy + wh, ww + 20, 8);
    }
  }

  // Ground floor darker storefront shadow lip
  ctx.fillStyle = 'rgba(65, 52, 36, 0.22)';
  ctx.fillRect(0, 444, 512, 68);
  return finalizeTex(c);
}

export function createSignTexture(titleHe, titleEn, bgHex, borderHex, textHex = '#fff8eb') {
  const { c, ctx } = makeCanvas(512, 128);
  ctx.fillStyle = bgHex;
  ctx.fillRect(0, 0, 512, 128);
  ctx.strokeStyle = borderHex;
  ctx.lineWidth = 10;
  ctx.strokeRect(5, 5, 502, 118);

  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = textHex;
  ctx.font = 'bold 46px "Segoe UI", Arial, sans-serif';
  ctx.direction = 'rtl';
  ctx.fillText(titleHe, 256, 48);

  ctx.direction = 'ltr';
  ctx.fillStyle = borderHex;
  ctx.font = 'bold 22px "Segoe UI", Arial, sans-serif';
  ctx.fillText(titleEn, 256, 94);
  return finalizeTex(c);
}

export function createAwningTexture(colorA, colorB = '#faf2e1') {
  const { c, ctx } = makeCanvas(256, 64);
  const w = 32;
  for (let i = 0; i < 8; i++) {
    ctx.fillStyle = i % 2 === 0 ? colorA : colorB;
    ctx.fillRect(i * w, 0, w, 64);
  }
  ctx.fillStyle = 'rgba(0,0,0,0.12)';
  ctx.fillRect(0, 52, 256, 12);
  return finalizeTex(c, 2, 1);
}

export function createCurbTexture(colorA, colorB) {
  const { c, ctx } = makeCanvas(128, 32);
  for (let i = 0; i < 4; i++) {
    ctx.fillStyle = i % 2 === 0 ? colorA : colorB;
    ctx.fillRect(i * 32, 0, 32, 32);
  }
  return finalizeTex(c, 6, 1);
}

export function createAsphaltTexture() {
  const { c, ctx } = makeCanvas(256, 256);
  ctx.fillStyle = '#40444d';
  ctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 1600; i++) {
    const x = Math.random() * 256;
    const y = Math.random() * 256;
    const v = 54 + Math.floor(Math.random() * 32);
    ctx.fillStyle = `rgb(${v},${v + 2},${v + 6})`;
    ctx.fillRect(x, y, 2, 2);
  }
  return finalizeTex(c, 24, 24);
}

export function createPlazaTileTexture() {
  const { c, ctx } = makeCanvas(256, 256);
  const s = 32;
  for (let y = 0; y < 8; y++) {
    for (let x = 0; x < 8; x++) {
      ctx.fillStyle = (x + y) % 2 === 0 ? '#e6dac0' : '#d8c8a8';
      ctx.fillRect(x * s, y * s, s, s);
      ctx.strokeStyle = 'rgba(130, 112, 82, 0.28)';
      ctx.strokeRect(x * s, y * s, s, s);
    }
  }
  return finalizeTex(c, 4, 4);
}

export function createSidewalkTexture() {
  const { c, ctx } = makeCanvas(128, 128);
  ctx.fillStyle = '#dfd4bf';
  ctx.fillRect(0, 0, 128, 128);
  ctx.strokeStyle = 'rgba(140, 126, 102, 0.35)';
  ctx.lineWidth = 2;
  for (let x = 0; x <= 128; x += 32) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, 128);
    ctx.stroke();
  }
  for (let y = 0; y <= 128; y += 32) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(128, y);
    ctx.stroke();
  }
  return finalizeTex(c, 6, 6);
}

export function createSolarPanelTexture() {
  const { c, ctx } = makeCanvas(128, 128);
  ctx.fillStyle = '#1b2b44';
  ctx.fillRect(0, 0, 128, 128);
  ctx.strokeStyle = '#6c8fb8';
  ctx.lineWidth = 3;
  for (let x = 0; x <= 128; x += 32) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, 128);
    ctx.stroke();
  }
  for (let y = 0; y <= 128; y += 24) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(128, y);
    ctx.stroke();
  }
  return finalizeTex(c);
}

export function createTaxiSignTexture() {
  const { c, ctx } = makeCanvas(128, 64);
  ctx.fillStyle = '#f8c828';
  ctx.fillRect(0, 0, 128, 64);
  ctx.strokeStyle = '#242014';
  ctx.lineWidth = 4;
  ctx.strokeRect(2, 2, 124, 60);
  ctx.fillStyle = '#1b1812';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = 'bold 26px "Segoe UI", Arial, sans-serif';
  ctx.fillText('מונית', 64, 24);
  ctx.font = 'bold 16px "Segoe UI", Arial, sans-serif';
  ctx.fillText('TAXI', 64, 48);
  return finalizeTex(c);
}

export function createBusSignTexture() {
  const { c, ctx } = makeCanvas(128, 48);
  ctx.fillStyle = '#111618';
  ctx.fillRect(0, 0, 128, 48);
  ctx.fillStyle = '#ffb830';
  ctx.font = 'bold 30px monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('402 י-ם', 64, 25);
  return finalizeTex(c);
}

export function createRugTexture(mainHex) {
  const { c, ctx } = makeCanvas(128, 64);
  ctx.fillStyle = mainHex;
  ctx.fillRect(0, 0, 128, 64);
  ctx.strokeStyle = '#f0cc6c';
  ctx.lineWidth = 6;
  ctx.strokeRect(6, 6, 116, 52);
  ctx.fillStyle = '#263858';
  ctx.fillRect(46, 18, 36, 28);
  ctx.fillStyle = '#f4d67c';
  ctx.fillRect(58, 26, 12, 12);
  return finalizeTex(c);
}
