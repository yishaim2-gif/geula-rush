// Rich multi-part 3D model builders for vehicles, respectful Haredi characters, furniture & props

import * as THREE from '../vendor/three.module.min.js';
import { VEHICLE_SPECS } from './config.js';
import { createBusSignTexture, createTaxiSignTexture } from './textures.js';

let _taxiTex = null;
let _busTex = null;

function getTaxiTex() {
  if (!_taxiTex) _taxiTex = createTaxiSignTexture();
  return _taxiTex;
}
function getBusTex() {
  if (!_busTex) _busTex = createBusSignTexture();
  return _busTex;
}

function shadowOn(mesh, cast = true, receive = true) {
  mesh.castShadow = cast;
  mesh.receiveShadow = receive;
  return mesh;
}

export function buildVehicleMesh(kind, colorHex) {
  const spec = VEHICLE_SPECS[kind];
  const group = new THREE.Group();
  const wheels = [];
  const frontWheelPivots = [];
  const brakeLights = [];
  let lightbarLeft = null;
  let lightbarRight = null;
  let megaphoneRings = [];
  const roofCargoGroup = new THREE.Group();
  let challahCrate = null;

  const paintMat = new THREE.MeshStandardMaterial({
    color: colorHex,
    roughness: kind === 'bus' ? 0.42 : 0.28,
    metalness: kind === 'ebike' ? 0.45 : 0.28,
  });
  const darkMat = new THREE.MeshStandardMaterial({ color: 0x1d2026, roughness: 0.75 });
  const rubberMat = new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.92 });
  const rimMat = new THREE.MeshStandardMaterial({ color: 0xc8cdd4, roughness: 0.35, metalness: 0.75 });
  const glassMat = new THREE.MeshStandardMaterial({
    color: 0x1c2f44,
    roughness: 0.12,
    metalness: 0.65,
  });
  const headlightMat = new THREE.MeshStandardMaterial({
    color: 0xfff8cf,
    emissive: 0xffe896,
    emissiveIntensity: 1.0,
  });
  const brakeMatBase = new THREE.MeshStandardMaterial({
    color: 0x991c1c,
    emissive: 0x550000,
    emissiveIntensity: 0.4,
  });

  function addWheel(x, y, z, radius, width, isFront = false) {
    const pivot = new THREE.Group();
    pivot.position.set(x, y, z);
    const wheel = new THREE.Group();
    const tire = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, width, 14), rubberMat);
    tire.rotation.z = Math.PI / 2;
    shadowOn(tire, true, false);
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.56, radius * 0.56, width + 0.02, 10), rimMat);
    rim.rotation.z = Math.PI / 2;
    wheel.add(tire, rim);
    pivot.add(wheel);
    group.add(pivot);
    wheels.push(wheel);
    if (isFront) frontWheelPivots.push(pivot);
  }

  // Forward direction is -Z (Three.js standard forward convention so rotation.y=0 faces North/-Z)
  if (kind === 'ebike') {
    // Sleek electric bike/scooter with visible seated Haredi rider!
    addWheel(0, 0.36, -0.78, 0.36, 0.14, true);
    addWheel(0, 0.36, 0.78, 0.36, 0.14, false);

    const frame = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.24, 1.55), paintMat));
    frame.position.set(0, 0.58, 0);
    group.add(frame);

    const battery = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.32, 0.48), darkMat));
    battery.position.set(0, 0.72, 0.05);
    group.add(battery);

    const fork = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.78, 0.12), darkMat));
    fork.position.set(0, 0.78, -0.62);
    fork.rotation.x = 0.22;
    group.add(fork);

    const handleBar = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.06, 0.06), darkMat);
    handleBar.position.set(0, 1.14, -0.52);
    group.add(handleBar);

    const hl = new THREE.Mesh(new THREE.SphereGeometry(0.08, 8, 8), headlightMat);
    hl.position.set(0, 1.0, -0.72);
    group.add(hl);

    // Seated Haredi rider (modest suit + white collar + black fedora!)
    const rider = new THREE.Group();
    rider.position.set(0, 0.76, 0.22);
    const legs = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.45, 0.46), new THREE.MeshStandardMaterial({ color: 0x1a1c22 })));
    legs.position.set(0, 0.18, -0.14);
    const torso = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.58, 0.28), new THREE.MeshStandardMaterial({ color: 0x181b21 })));
    torso.position.set(0, 0.55, 0.02);
    torso.rotation.x = -0.18;
    const shirt = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.22, 0.06), new THREE.MeshStandardMaterial({ color: 0xf6f4ef }));
    shirt.position.set(0, 0.68, -0.12);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 10), new THREE.MeshStandardMaterial({ color: 0xe3ba96 }));
    head.position.set(0, 0.98, -0.04);
    const hatBrim = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.03, 14), darkMat);
    hatBrim.position.set(0, 1.08, -0.04);
    const hatTop = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.18, 0.16, 12), darkMat);
    hatTop.position.set(0, 1.16, -0.04);
    rider.add(legs, torso, shirt, head, hatBrim, hatTop);
    group.add(rider);
  } else {
    const L = spec.length;
    const W = spec.width;
    const H = spec.height;
    const wheelR = kind === 'bus' ? 0.52 : kind === 'van' ? 0.42 : 0.36;
    const wheelW = kind === 'bus' ? 0.34 : 0.24;
    const axleZ = L * 0.31;

    addWheel(-W / 2 + 0.04, wheelR, -axleZ, wheelR, wheelW, true);
    addWheel(W / 2 - 0.04, wheelR, -axleZ, wheelR, wheelW, true);
    addWheel(-W / 2 + 0.04, wheelR, axleZ, wheelR, wheelW, false);
    addWheel(W / 2 - 0.04, wheelR, axleZ, wheelR, wheelW, false);

    if (kind === 'bus') {
      // Classic Egged/Dan Line 402 City Bus
      const creamMat = new THREE.MeshStandardMaterial({ color: 0xf4eee0, roughness: 0.45 });
      const lower = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(W, H * 0.42, L), paintMat));
      lower.position.y = wheelR + H * 0.20;
      const upper = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(W - 0.04, H * 0.52, L - 0.1), creamMat));
      upper.position.y = wheelR + H * 0.66;
      const stripe = new THREE.Mesh(new THREE.BoxGeometry(W + 0.03, 0.18, L - 0.04), paintMat);
      stripe.position.y = wheelR + H * 0.90;
      const winBand = new THREE.Mesh(new THREE.BoxGeometry(W + 0.02, H * 0.28, L - 0.8), glassMat);
      winBand.position.y = wheelR + H * 0.65;
      const windshield = new THREE.Mesh(new THREE.BoxGeometry(W - 0.24, H * 0.40, 0.12), glassMat);
      windshield.position.set(0, wheelR + H * 0.62, -L / 2 - 0.02);
      // AC roof pods
      for (const az of [-2.8, 0, 2.8]) {
        const ac = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.34, 1.8), new THREE.MeshStandardMaterial({ color: 0xdfe4e8, roughness: 0.5 })));
        ac.position.set(0, wheelR + H * 0.95 + 0.14, az);
        group.add(ac);
      }
      // Route LED board
      const signMat = new THREE.MeshBasicMaterial({ map: getBusTex() });
      const led = new THREE.Mesh(new THREE.PlaneGeometry(1.55, 0.46), signMat);
      led.position.set(0, wheelR + H * 0.86, -L / 2 - 0.09);
      led.rotation.y = Math.PI;
      group.add(lower, upper, stripe, winBand, windshield, led);
    } else if (kind === 'van') {
      // Boxy bakery delivery van
      const chassis = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(W, 0.72, L), paintMat));
      chassis.position.y = wheelR + 0.36;
      const cargo = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(W - 0.04, H - 0.92, L * 0.72), paintMat));
      cargo.position.set(0, wheelR + 0.72 + (H - 0.92) / 2, L * 0.13);
      const stripe = new THREE.Mesh(new THREE.BoxGeometry(W + 0.02, 0.28, L * 0.68), new THREE.MeshStandardMaterial({ color: 0xe89624, roughness: 0.4 }));
      stripe.position.set(0, wheelR + 1.05, L * 0.13);
      const cab = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(W - 0.1, H * 0.52, L * 0.28), paintMat));
      cab.position.set(0, wheelR + 0.98, -L * 0.32);
      const ws = new THREE.Mesh(new THREE.BoxGeometry(W - 0.24, 0.72, 0.12), glassMat);
      ws.position.set(0, wheelR + 1.18, -L * 0.46);
      ws.rotation.x = 0.28;
      group.add(chassis, cargo, stripe, cab, ws);
    } else {
      // Minivan (Mazda 5 style), Taxi, or Municipal Inspector Car
      const bodyH = kind === 'minivan' ? 0.78 : 0.62;
      const chassis = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(W, bodyH, L), paintMat));
      chassis.position.y = wheelR + bodyH * 0.48;

      const cabinLen = kind === 'minivan' ? L * 0.68 : L * 0.52;
      const cabinH = kind === 'minivan' ? 0.74 : 0.56;
      const cabinZ = kind === 'minivan' ? 0.28 : 0.22;
      const cabin = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(W - 0.16, cabinH, cabinLen), paintMat));
      cabin.position.set(0, wheelR + bodyH + cabinH * 0.42, cabinZ);

      // Tinted wrap-around windows (front, sides & REAR windshield visible from chase cam!)
      const sideGlass = new THREE.Mesh(new THREE.BoxGeometry(W - 0.12, cabinH * 0.68, cabinLen - 0.22), glassMat);
      sideGlass.position.set(0, cabin.position.y + 0.02, cabinZ);
      const frontGlass = new THREE.Mesh(new THREE.BoxGeometry(W - 0.26, cabinH * 0.78, 0.1), glassMat);
      frontGlass.position.set(0, cabin.position.y + 0.02, cabinZ - cabinLen / 2 - 0.02);
      frontGlass.rotation.x = 0.42;
      const rearGlass = new THREE.Mesh(new THREE.BoxGeometry(W - 0.34, cabinH * 0.68, 0.08), glassMat);
      rearGlass.position.set(0, cabin.position.y + 0.04, cabinZ + cabinLen / 2 + 0.02);
      // Slight roof lip spoiler
      const spoiler = new THREE.Mesh(new THREE.BoxGeometry(W - 0.22, 0.09, 0.34), paintMat);
      spoiler.position.set(0, wheelR + bodyH + cabinH - 0.02, cabinZ + cabinLen / 2 + 0.08);
      // Yellow Israeli rear license plate + emblem bar!
      const plateMat = new THREE.MeshBasicMaterial({ color: 0xf4c828 });
      const plateRear = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.20, 0.06), plateMat);
      plateRear.position.set(0, wheelR + 0.40, L / 2 + 0.04);
      const plateFront = plateRear.clone();
      plateFront.position.z = -L / 2 - 0.04;
      const plateStrip = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.20, 0.07), new THREE.MeshBasicMaterial({ color: 0x1d5bbf }));
      plateStrip.position.set(-0.29, wheelR + 0.40, L / 2 + 0.045);
      // Side mirrors
      const mirL = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.15, 0.18), paintMat);
      mirL.position.set(-W / 2 - 0.08, wheelR + bodyH + 0.18, -L * 0.16);
      const mirR = mirL.clone();
      mirR.position.x = W / 2 + 0.08;
      // Bumpers
      const fBumper = new THREE.Mesh(new THREE.BoxGeometry(W + 0.05, 0.26, 0.24), darkMat);
      fBumper.position.set(0, wheelR + 0.18, -L / 2 + 0.06);
      const rBumper = new THREE.Mesh(new THREE.BoxGeometry(W + 0.05, 0.26, 0.24), darkMat);
      rBumper.position.set(0, wheelR + 0.18, L / 2 - 0.06);
      // Rear window frame trim & wiper
      const rearFrame = new THREE.Mesh(new THREE.BoxGeometry(W - 0.28, 0.08, 0.08), darkMat);
      rearFrame.position.set(0, cabin.position.y - cabinH * 0.30, cabinZ + cabinLen / 2 + 0.03);
      const wiper = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.04, 0.05), darkMat);
      wiper.position.set(0.15, cabin.position.y - 0.12, cabinZ + cabinLen / 2 + 0.07);
      wiper.rotation.z = 0.2;

      group.add(chassis, cabin, sideGlass, frontGlass, rearGlass, spoiler, plateRear, plateFront, plateStrip, mirL, mirR, fBumper, rBumper, rearFrame, wiper);

      if (kind === 'minivan') {
        // Roof luggage rack rails (where Gemach chairs sit!)
        const railL = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.08, cabinLen * 0.8), darkMat);
        railL.position.set(-W * 0.34, wheelR + bodyH + cabinH + 0.02, cabinZ);
        const railR = railL.clone();
        railR.position.x = W * 0.34;
        group.add(railL, railR);
      } else if (kind === 'taxi') {
        // Iconic glowing yellow TAXI / מונית roof box + side checkered band!
        const signMat = new THREE.MeshStandardMaterial({
          map: getTaxiTex(),
          emissive: 0xffd028,
          emissiveIntensity: 0.45,
        });
        const roofSign = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.34, 0.38), signMat);
        roofSign.position.set(0, wheelR + bodyH + cabinH + 0.12, 0.18);
        const band = new THREE.Mesh(new THREE.BoxGeometry(W + 0.03, 0.16, L * 0.78), new THREE.MeshStandardMaterial({ color: 0xf4c424 }));
        band.position.set(0, wheelR + bodyH * 0.62, 0);
        group.add(roofSign, band);
      } else if (kind === 'inspector') {
        // Orange municipal side stripe + flashing orange/blue lightbar + megaphone cone!
        const stripe = new THREE.Mesh(new THREE.BoxGeometry(W + 0.03, 0.22, L * 0.88), new THREE.MeshStandardMaterial({ color: 0xf28c22 }));
        stripe.position.set(0, wheelR + bodyH * 0.52, 0);
        const barBase = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.12, 0.36), darkMat);
        barBase.position.set(0, wheelR + bodyH + cabinH + 0.02, 0.05);
        lightbarLeft = new THREE.Mesh(
          new THREE.BoxGeometry(0.56, 0.20, 0.28),
          new THREE.MeshStandardMaterial({ color: 0xffaa22, emissive: 0xff8800, emissiveIntensity: 1.5 })
        );
        lightbarLeft.position.set(-0.34, wheelR + bodyH + cabinH + 0.12, 0.05);
        lightbarRight = new THREE.Mesh(
          new THREE.BoxGeometry(0.56, 0.20, 0.28),
          new THREE.MeshStandardMaterial({ color: 0x3399ff, emissive: 0x1166ff, emissiveIntensity: 1.5 })
        );
        lightbarRight.position.set(0.34, wheelR + bodyH + cabinH + 0.12, 0.05);
        // Megaphone speaker cone on roof
        const cone = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.42, 10), new THREE.MeshStandardMaterial({ color: 0xf2d146 }));
        cone.position.set(0, wheelR + bodyH + cabinH + 0.22, -0.45);
        cone.rotation.x = Math.PI / 2;
        group.add(stripe, barBase, lightbarLeft, lightbarRight, cone);

        // Pulsing 3D megaphone sound waves
        for (let i = 0; i < 2; i++) {
          const ring = new THREE.Mesh(
            new THREE.RingGeometry(0.5, 0.68, 20),
            new THREE.MeshBasicMaterial({ color: 0xffcc33, transparent: true, opacity: 0.0, side: THREE.DoubleSide })
          );
          ring.position.set(0, 2.2, -1.6 - i * 1.1);
          group.add(ring);
          megaphoneRings.push(ring);
        }
      }
    }

    // Headlights & brake lights
    const hlY = wheelR + (kind === 'bus' ? 0.6 : 0.46);
    for (const side of [-1, 1]) {
      const hl = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.18, 0.08), headlightMat);
      hl.position.set(side * (W * 0.34), hlY, -L / 2 - 0.02);
      group.add(hl);

      const bm = brakeMatBase.clone();
      const bl = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.18, 0.08), bm);
      bl.position.set(side * (W * 0.34), hlY, L / 2 + 0.02);
      group.add(bl);
      brakeLights.push(bm);
    }

    // Roof rack cargo anchor (for Gemach chairs/tables & warm challah crates)
    const roofY = wheelR + (kind === 'bus' ? H * 0.96 : kind === 'van' ? H * 0.99 : kind === 'minivan' ? 1.50 : 1.18);
    roofCargoGroup.position.set(0, roofY, kind === 'van' ? 0.8 : 0.25);
    group.add(roofCargoGroup);

    // Optional warm Challah crate marker shown during Erev Shabbat Rush
    challahCrate = new THREE.Group();
    const crateBox = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.42, 0.82), new THREE.MeshStandardMaterial({ color: 0xba7d32, roughness: 0.7 })));
    const loafMat = new THREE.MeshStandardMaterial({ color: 0xe6a63e, roughness: 0.6 });
    const l1 = new THREE.Mesh(new THREE.CapsuleGeometry(0.16, 0.36, 6, 8), loafMat);
    l1.position.set(-0.24, 0.22, 0);
    l1.rotation.x = Math.PI / 2;
    const l2 = l1.clone();
    l2.position.x = 0.24;
    challahCrate.add(crateBox, l1, l2);
    challahCrate.position.set(0, 0.22, 0);
    challahCrate.visible = false;
    roofCargoGroup.add(challahCrate);
  }

  return {
    group,
    wheels,
    frontWheelPivots,
    brakeLights,
    roofCargoGroup,
    challahCrate,
    lightbarLeft,
    lightbarRight,
    megaphoneRings,
  };
}

export function buildFurnitureItem(kind) {
  const g = new THREE.Group();
  const whiteMat = new THREE.MeshStandardMaterial({ color: 0xf4f5f7, roughness: 0.55 });
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x5c6873, roughness: 0.45, metalness: 0.35 });
  if (kind === 'table') {
    const top = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(1.45, 0.1, 0.92), whiteMat));
    const rim = new THREE.Mesh(new THREE.BoxGeometry(1.49, 0.06, 0.96), frameMat);
    rim.position.y = -0.04;
    g.add(top, rim);
  } else {
    const seat = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.08, 0.46), whiteMat));
    const back = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.48, 0.08), whiteMat));
    back.position.set(0, 0.24, 0.19);
    g.add(seat, back);
  }
  return g;
}

export function buildCharacterMesh(style, opts = {}) {
  const group = new THREE.Group();
  const skinCol = opts.skin || 0xe3ba96;
  const clothCol = opts.cloth || 0x1a1d24;
  const headCol = opts.head || 0x14151a;
  const isWoman = style === 'woman_tichel' || style === 'woman_sheitel' || style === 'woman_beret' || style === 'girl';
  const isChild = style === 'boy' || style === 'girl';
  const isWarden = style === 'warden';
  const s = isChild ? 0.68 : 1.0;

  const skinMat = new THREE.MeshStandardMaterial({ color: skinCol, roughness: 0.72 });
  const clothMat = new THREE.MeshStandardMaterial({ color: clothCol, roughness: 0.8 });
  const darkMat = new THREE.MeshStandardMaterial({ color: 0x15171c, roughness: 0.85 });
  const shirtMat = new THREE.MeshStandardMaterial({ color: 0xf6f4ef, roughness: 0.75 });
  const headCovMat = new THREE.MeshStandardMaterial({ color: headCol, roughness: 0.75 });

  // Articulated legs / skirt
  const leftLeg = new THREE.Group();
  const rightLeg = new THREE.Group();
  leftLeg.position.set(-0.14 * s, 0.78 * s, 0);
  rightLeg.position.set(0.14 * s, 0.78 * s, 0);

  if (isWoman) {
    // Strictly modest ankle-length flared skirt
    const skirt = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.24 * s, 0.42 * s, 0.94 * s, 12), clothMat));
    skirt.position.set(0, 0.56 * s, 0);
    group.add(skirt);
    // Modest flat shoes peeking beneath ankle hem
    const shoeL = new THREE.Mesh(new THREE.BoxGeometry(0.12 * s, 0.1 * s, 0.2 * s), darkMat);
    shoeL.position.set(-0.12 * s, 0.05 * s, -0.05 * s);
    const shoeR = shoeL.clone();
    shoeR.position.x = 0.12 * s;
    group.add(shoeL, shoeR);
  } else {
    const legGeo = new THREE.BoxGeometry(0.19 * s, 0.76 * s, 0.2 * s);
    const lMesh = shadowOn(new THREE.Mesh(legGeo, darkMat));
    lMesh.position.y = -0.38 * s;
    const rMesh = shadowOn(new THREE.Mesh(legGeo, darkMat));
    rMesh.position.y = -0.38 * s;
    leftLeg.add(lMesh);
    rightLeg.add(rMesh);
    group.add(leftLeg, rightLeg);
  }

  // Torso (long-sleeved modest top / black suit jacket / high-vis warden vest)
  const torsoCol = isWarden ? 0xd9e834 : clothCol;
  const torso = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.54 * s, 0.68 * s, 0.32 * s), new THREE.MeshStandardMaterial({ color: torsoCol, roughness: 0.75 })));
  torso.position.y = (isWoman ? 1.24 : 1.12) * s;
  group.add(torso);

  if (!isWoman && !isWarden) {
    // Crisp white shirt triangle / front visible under suit jacket
    const shirtFront = new THREE.Mesh(new THREE.BoxGeometry(0.20 * s, 0.44 * s, 0.04 * s), shirtMat);
    shirtFront.position.set(0, 1.22 * s, -0.16 * s);
    group.add(shirtFront);
  } else if (isWarden) {
    // Reflective white stripe on high-vis vest
    const band = new THREE.Mesh(new THREE.BoxGeometry(0.56 * s, 0.09 * s, 0.34 * s), shirtMat);
    band.position.set(0, 1.14 * s, 0);
    group.add(band);
  }

  // Arms (full modest long sleeves!)
  const leftArm = new THREE.Group();
  const rightArm = new THREE.Group();
  leftArm.position.set(-0.34 * s, (isWoman ? 1.48 : 1.40) * s, 0);
  rightArm.position.set(0.34 * s, (isWoman ? 1.48 : 1.40) * s, 0);
  const armMat = isWarden ? darkMat : clothMat;
  const armGeo = new THREE.BoxGeometry(0.15 * s, 0.56 * s, 0.16 * s);
  const la = shadowOn(new THREE.Mesh(armGeo, armMat));
  la.position.y = -0.25 * s;
  const ra = shadowOn(new THREE.Mesh(armGeo, armMat));
  ra.position.y = -0.25 * s;
  leftArm.add(la);
  rightArm.add(ra);
  group.add(leftArm, rightArm);

  // Head & respectful headwear
  const headGroup = new THREE.Group();
  headGroup.position.set(0, (isWoman ? 1.78 : 1.68) * s, 0);
  const head = shadowOn(new THREE.Mesh(new THREE.SphereGeometry(0.21 * s, 12, 12), skinMat));
  headGroup.add(head);

  if (style === 'man_hat' || style === 'player') {
    // Classic black Borsalino fedora with satin ribbon!
    const brim = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.38 * s, 0.38 * s, 0.04 * s, 16), darkMat));
    brim.position.y = 0.15 * s;
    const crown = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.21 * s, 0.24 * s, 0.23 * s, 14), darkMat));
    crown.position.y = 0.27 * s;
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.236 * s, 0.242 * s, 0.05 * s, 14), new THREE.MeshStandardMaterial({ color: style === 'player' ? 0xd9a838 : 0x3b3e47 }));
    band.position.y = 0.19 * s;
    // Neat beard
    const beard = new THREE.Mesh(new THREE.BoxGeometry(0.22 * s, 0.16 * s, 0.12 * s), new THREE.MeshStandardMaterial({ color: 0x38281c }));
    beard.position.set(0, -0.14 * s, -0.14 * s);
    headGroup.add(brim, crown, band, beard);
  } else if (style === 'man_shtreimel') {
    // Festive round fur shtreimel!
    const furMat = new THREE.MeshStandardMaterial({ color: 0x764c28, roughness: 0.96 });
    const furRing = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.38 * s, 0.36 * s, 0.24 * s, 18), furMat));
    furRing.position.y = 0.21 * s;
    const innerVelvet = new THREE.Mesh(new THREE.CylinderGeometry(0.22 * s, 0.22 * s, 0.26 * s, 14), new THREE.MeshStandardMaterial({ color: 0x261a12 }));
    innerVelvet.position.y = 0.22 * s;
    headGroup.add(furRing, innerVelvet);
  } else if (style === 'man_kippah' || style === 'boy') {
    const kippah = new THREE.Mesh(new THREE.SphereGeometry(0.16 * s, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.52), headCovMat);
    kippah.position.y = 0.09 * s;
    headGroup.add(kippah);
  } else if (style === 'woman_tichel') {
    // Wrapped headscarf covering full hair neatly + knot tail
    const scarf = new THREE.Mesh(new THREE.SphereGeometry(0.24 * s, 12, 12), headCovMat);
    scarf.position.set(0, 0.05 * s, 0.02 * s);
    const knot = new THREE.Mesh(new THREE.SphereGeometry(0.10 * s, 8, 8), headCovMat);
    knot.position.set(0, 0.04 * s, 0.24 * s);
    headGroup.add(scarf, knot);
  } else if (style === 'woman_beret') {
    const beret = new THREE.Mesh(new THREE.CylinderGeometry(0.25 * s, 0.22 * s, 0.14 * s, 14), headCovMat);
    beret.position.set(0, 0.16 * s, 0.02 * s);
    beret.rotation.x = 0.15;
    headGroup.add(beret);
  } else if (style === 'woman_sheitel' || style === 'girl') {
    const hair = new THREE.Mesh(new THREE.SphereGeometry(0.235 * s, 12, 12), headCovMat);
    hair.position.set(0, 0.04 * s, 0.04 * s);
    const back = new THREE.Mesh(new THREE.BoxGeometry(0.36 * s, 0.26 * s, 0.18 * s), headCovMat);
    back.position.set(0, -0.06 * s, 0.12 * s);
    headGroup.add(hair, back);
  } else if (style === 'warden') {
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.23, 0.16, 12), new THREE.MeshStandardMaterial({ color: 0x1e2c4d }));
    cap.position.y = 0.16;
    const visor = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.04, 0.18), new THREE.MeshStandardMaterial({ color: 0x141e36 }));
    visor.position.set(0, 0.11, -0.22);
    headGroup.add(cap, visor);
  }

  group.add(headGroup);

  // Accessories (challah bag, tallit bag, baby stroller, megaphone!)
  let megaphoneRings = [];
  if (opts.accessory === 'challah_bag') {
    const bag = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.28, 0.16), new THREE.MeshStandardMaterial({ color: 0xeba942 }));
    bag.position.set(0.0, -0.45, -0.05);
    rightArm.add(bag);
  } else if (opts.accessory === 'tallit_bag') {
    const bag = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.34, 0.28), new THREE.MeshStandardMaterial({ color: 0x243b6b }));
    bag.position.set(0.04, -0.42, -0.04);
    rightArm.add(bag);
  } else if (opts.accessory === 'stroller') {
    const stroller = new THREE.Group();
    stroller.position.set(0, 0, -0.92);
    const body = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.44, 0.72), new THREE.MeshStandardMaterial({ color: 0x3b5878 })));
    body.position.y = 0.48;
    const hood = new THREE.Mesh(new THREE.SphereGeometry(0.28, 10, 8, 0, Math.PI * 2, 0, Math.PI * 0.5), new THREE.MeshStandardMaterial({ color: 0x2c425c }));
    hood.position.set(0, 0.68, -0.1);
    const handle = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.05, 0.56), darkMat);
    handle.position.set(0, 0.88, 0.42);
    for (const wx of [-0.26, 0.26]) {
      for (const wz of [-0.26, 0.26]) {
        const w = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.06, 8), darkMat);
        w.rotation.z = Math.PI / 2;
        w.position.set(wx, 0.12, wz);
        stroller.add(w);
      }
    }
    stroller.add(body, hood, handle);
    group.add(stroller);
  } else if (style === 'warden') {
    const cone = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.34, 10), new THREE.MeshStandardMaterial({ color: 0xf4cc36 }));
    cone.position.set(0, -0.26, -0.28);
    cone.rotation.x = Math.PI / 2;
    rightArm.add(cone);
    rightArm.rotation.x = 1.25;
    for (let i = 0; i < 2; i++) {
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(0.32, 0.46, 18),
        new THREE.MeshBasicMaterial({ color: 0xffcc33, transparent: true, opacity: 0, side: THREE.DoubleSide })
      );
      ring.position.set(0.25, 1.45, -1.0 - i * 0.7);
      group.add(ring);
      megaphoneRings.push(ring);
    }
  }

  return { group, leftLeg, rightLeg, leftArm, rightArm, headGroup, megaphoneRings };
}

export function buildTree(kind) {
  const g = new THREE.Group();
  const trunkMat = new THREE.MeshStandardMaterial({ color: 0x73563c, roughness: 0.9 });
  if (kind === 'palm') {
    const trunk = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.38, 6.2, 8), trunkMat));
    trunk.position.y = 3.1;
    g.add(trunk);
    const leafMat = new THREE.MeshStandardMaterial({ color: 0x4b8740, roughness: 0.75, side: THREE.DoubleSide });
    for (let i = 0; i < 7; i++) {
      const ang = (i / 7) * Math.PI * 2;
      const frond = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.65, 0.08, 3.1), leafMat));
      frond.position.set(Math.cos(ang) * 1.3, 6.1, Math.sin(ang) * 1.3);
      frond.rotation.y = -ang + Math.PI / 2;
      frond.rotation.x = 0.28;
      g.add(frond);
    }
  } else if (kind === 'cypress') {
    const trunk = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.28, 2.0, 7), trunkMat));
    trunk.position.y = 1.0;
    const crown = shadowOn(new THREE.Mesh(new THREE.ConeGeometry(1.35, 6.4, 9), new THREE.MeshStandardMaterial({ color: 0x356140, roughness: 0.85 })));
    crown.position.y = 4.6;
    g.add(trunk, crown);
  } else {
    const trunk = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.36, 2.6, 8), trunkMat));
    trunk.position.y = 1.3;
    const crownMat = new THREE.MeshStandardMaterial({ color: 0x678556, roughness: 0.85 });
    const c1 = shadowOn(new THREE.Mesh(new THREE.DodecahedronGeometry(2.0, 0), crownMat));
    c1.position.set(0, 3.7, 0);
    const c2 = shadowOn(new THREE.Mesh(new THREE.DodecahedronGeometry(1.4, 0), crownMat));
    c2.position.set(1.1, 3.1, 0.5);
    g.add(trunk, c1, c2);
  }
  return g;
}

export function buildStreetLamp() {
  const g = new THREE.Group();
  const pole = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.12, 5.4, 7), new THREE.MeshStandardMaterial({ color: 0x2c343d, roughness: 0.6 })));
  pole.position.y = 2.7;
  const arm = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 1.1), new THREE.MeshStandardMaterial({ color: 0x2c343d }));
  arm.position.set(0, 5.3, -0.45);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.22, 8, 8), new THREE.MeshBasicMaterial({ color: 0xffeba8 }));
  bulb.position.set(0, 5.18, -0.95);
  g.add(pole, arm, bulb);
  return { group: g, bulb };
}

export function buildFountain() {
  const g = new THREE.Group();
  const stoneMat = new THREE.MeshStandardMaterial({ color: 0xd9cbb0, roughness: 0.78 });
  const waterMat = new THREE.MeshStandardMaterial({ color: 0x4ba6d1, roughness: 0.15, metalness: 0.2, transparent: true, opacity: 0.85 });
  const rim = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(4.2, 4.5, 0.9, 18), stoneMat));
  rim.position.y = 0.45;
  const water = new THREE.Mesh(new THREE.CylinderGeometry(3.8, 3.8, 0.14, 18), waterMat);
  water.position.y = 0.82;
  const center = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.95, 2.2, 12), stoneMat));
  center.position.y = 1.1;
  const bowl = shadowOn(new THREE.Mesh(new THREE.CylinderGeometry(1.5, 0.8, 0.42, 12), stoneMat));
  bowl.position.y = 2.1;
  const jet = new THREE.Mesh(new THREE.ConeGeometry(0.42, 1.9, 10), new THREE.MeshBasicMaterial({ color: 0xd4f2ff, transparent: true, opacity: 0.75 }));
  jet.position.y = 3.1;
  g.add(rim, water, center, bowl, jet);
  return { group: g, jet };
}

export function buildBusShelter() {
  const g = new THREE.Group();
  const blueMat = new THREE.MeshStandardMaterial({ color: 0x2c68b0, roughness: 0.45, metalness: 0.35 });
  const glassMat = new THREE.MeshStandardMaterial({ color: 0x99d0f5, transparent: true, opacity: 0.42, roughness: 0.1 });
  const roof = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.18, 2.2), blueMat));
  roof.position.y = 2.65;
  const back = new THREE.Mesh(new THREE.BoxGeometry(5.4, 2.4, 0.1), glassMat);
  back.position.set(0, 1.35, 0.95);
  for (const x of [-2.55, 2.55]) {
    const p = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(0.14, 2.65, 0.14), blueMat));
    p.position.set(x, 1.32, 0.95);
    g.add(p);
  }
  const bench = shadowOn(new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.12, 0.56), new THREE.MeshStandardMaterial({ color: 0x805a36 })));
  bench.position.set(0, 0.52, 0.55);
  g.add(roof, back, bench);
  return g;
}
