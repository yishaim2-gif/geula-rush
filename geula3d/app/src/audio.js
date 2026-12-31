// Procedural Web Audio API engine: horns, engine hum, skid, sirens, SFX & 3 live radio stations

import { RADIO_STATIONS } from './config.js';

export class AudioEngine {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.enabled = true;
    this.radioIndex = 0; // 0=klezmer, 1=niggun, 2=shabbat, 3=off
    this.radioTimer = null;
    this.beat = 0;
    this.engineOsc = null;
    this.engineGain = null;
    this.skidGain = null;
    this.unlocked = false;
  }

  unlock() {
    if (this.unlocked) {
      if (this.ctx && this.ctx.state === 'suspended') {
        this.ctx.resume().catch(() => {});
      }
      return;
    }
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      this.ctx = new AC();
      this.master = this.ctx.createGain();
      this.master.gain.value = this.enabled ? 0.52 : 0.0;
      this.master.connect(this.ctx.destination);

      // Continuous subtle engine hum
      this.engineOsc = this.ctx.createOscillator();
      this.engineOsc.type = 'sawtooth';
      const engFilter = this.ctx.createBiquadFilter();
      engFilter.type = 'lowpass';
      engFilter.frequency.value = 210;
      this.engineGain = this.ctx.createGain();
      this.engineGain.gain.value = 0.0;
      this.engineOsc.connect(engFilter);
      engFilter.connect(this.engineGain);
      this.engineGain.connect(this.master);
      this.engineOsc.start();

      // Continuous filtered noise for tire drift screech
      const bufSize = this.ctx.sampleRate * 1.5;
      const noiseBuf = this.ctx.createBuffer(1, bufSize, this.ctx.sampleRate);
      const data = noiseBuf.getChannelData(0);
      for (let i = 0; i < bufSize; i++) data[i] = Math.random() * 2 - 1;
      const noiseSrc = this.ctx.createBufferSource();
      noiseSrc.buffer = noiseBuf;
      noiseSrc.loop = true;
      const bp = this.ctx.createBiquadFilter();
      bp.type = 'bandpass';
      bp.frequency.value = 1150;
      bp.Q.value = 4.2;
      this.skidGain = this.ctx.createGain();
      this.skidGain.gain.value = 0.0;
      noiseSrc.connect(bp);
      bp.connect(this.skidGain);
      this.skidGain.connect(this.master);
      noiseSrc.start();

      this.unlocked = true;
      this._startRadioLoop();
    } catch {
      this.unlocked = false;
    }
  }

  setEnabled(on) {
    this.enabled = on;
    if (this.master && this.ctx) {
      this.master.gain.setTargetAtTime(on ? 0.52 : 0.0, this.ctx.currentTime, 0.05);
    }
    if (on && !this.unlocked) this.unlock();
    return this.enabled;
  }

  toggle() {
    return this.setEnabled(!this.enabled);
  }

  cycleRadio() {
    this.radioIndex = (this.radioIndex + 1) % RADIO_STATIONS.length;
    this.beat = 0;
    this.playClick();
    return RADIO_STATIONS[this.radioIndex];
  }

  getStation() {
    return RADIO_STATIONS[this.radioIndex];
  }

  updateDriving(speedNorm, inVehicle, vehicleKind, drifting) {
    if (!this.unlocked || !this.engineOsc || !this.engineGain) return;
    const now = this.ctx.currentTime;
    if (!inVehicle || !this.enabled) {
      this.engineGain.gain.setTargetAtTime(0, now, 0.08);
      this.skidGain.gain.setTargetAtTime(0, now, 0.08);
      return;
    }
    const baseFreq =
      vehicleKind === 'bus' ? 42 :
      vehicleKind === 'van' ? 56 :
      vehicleKind === 'ebike' ? 140 :
      vehicleKind === 'taxi' ? 68 : 62;
    const targetF = baseFreq + speedNorm * (vehicleKind === 'ebike' ? 180 : 115);
    this.engineOsc.frequency.setTargetAtTime(targetF, now, 0.06);
    const vol = vehicleKind === 'ebike' ? 0.025 + speedNorm * 0.04 : 0.055 + speedNorm * 0.09;
    this.engineGain.gain.setTargetAtTime(vol, now, 0.08);
    this.skidGain.gain.setTargetAtTime(drifting && speedNorm > 0.35 ? 0.075 : 0.0, now, 0.05);
  }

  _tone(freqStart, freqEnd, dur, vol, type = 'triangle', delay = 0) {
    if (!this.unlocked || !this.enabled) return;
    const now = this.ctx.currentTime + delay;
    const osc = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freqStart, now);
    if (freqEnd !== freqStart) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(20, freqEnd), now + dur);
    }
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(vol, now + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
    osc.connect(g);
    g.connect(this.master);
    osc.start(now);
    osc.stop(now + dur + 0.03);
  }

  playClick() {
    this._tone(640, 780, 0.06, 0.14, 'sine');
  }

  playHorn(type = 'minivan') {
    if (!this.unlocked || !this.enabled) return;
    if (type === 'ebike') {
      this._tone(1320, 1310, 0.18, 0.18, 'sine', 0);
      this._tone(2640, 2620, 0.16, 0.08, 'sine', 0);
      this._tone(1568, 1558, 0.22, 0.18, 'sine', 0.12);
    } else if (type === 'bus') {
      this._tone(175, 173, 0.42, 0.25, 'sawtooth', 0);
      this._tone(220, 218, 0.42, 0.20, 'sawtooth', 0);
    } else if (type === 'taxi') {
      this._tone(392, 398, 0.12, 0.18, 'sawtooth', 0);
      this._tone(494, 502, 0.12, 0.14, 'triangle', 0);
      this._tone(392, 395, 0.22, 0.18, 'sawtooth', 0.17);
      this._tone(494, 498, 0.22, 0.14, 'triangle', 0.17);
    } else if (type === 'van') {
      this._tone(300, 296, 0.28, 0.22, 'sawtooth', 0);
      this._tone(375, 370, 0.28, 0.14, 'triangle', 0);
    } else {
      this._tone(440, 440, 0.13, 0.18, 'triangle', 0);
      this._tone(554, 554, 0.13, 0.14, 'triangle', 0);
      this._tone(440, 440, 0.18, 0.18, 'triangle', 0.18);
      this._tone(554, 554, 0.18, 0.14, 'triangle', 0.18);
    }
  }

  playMegaphone() {
    this._tone(600, 760, 0.15, 0.16, 'square', 0);
    this._tone(760, 560, 0.18, 0.14, 'square', 0.17);
  }

  playBump() {
    this._tone(150, 48, 0.16, 0.28, 'triangle', 0);
  }

  playEnterExit(entering) {
    if (entering) {
      this._tone(180, 110, 0.08, 0.22, 'triangle', 0);
      this._tone(260, 190, 0.09, 0.16, 'sine', 0.07);
    } else {
      this._tone(240, 150, 0.08, 0.18, 'triangle', 0);
      this._tone(150, 95, 0.09, 0.14, 'sine', 0.06);
    }
  }

  playPickup() {
    this._tone(523.25, 523.25, 0.14, 0.2, 'triangle', 0);
    this._tone(659.25, 659.25, 0.16, 0.2, 'triangle', 0.08);
    this._tone(783.99, 783.99, 0.24, 0.22, 'triangle', 0.16);
  }

  playDeliver() {
    this._tone(440, 440, 0.13, 0.2, 'triangle', 0);
    this._tone(554.37, 554.37, 0.13, 0.2, 'triangle', 0.09);
    this._tone(659.25, 659.25, 0.14, 0.22, 'triangle', 0.18);
    this._tone(880, 880, 0.34, 0.24, 'triangle', 0.27);
  }

  playWin() {
    const notes = [293.66, 369.99, 392.0, 440.0, 587.33, 440.0, 587.33];
    const times = [0, 0.1, 0.2, 0.3, 0.42, 0.56, 0.68];
    notes.forEach((n, i) => this._tone(n, n, i === 6 ? 0.46 : 0.16, 0.24, 'triangle', times[i]));
  }

  playChairDrop() {
    this._tone(460, 180, 0.12, 0.22, 'square', 0);
    this._tone(310, 120, 0.14, 0.18, 'triangle', 0.09);
  }

  playSiren() {
    this._tone(240, 465, 1.3, 0.18, 'triangle', 0);
    this._tone(480, 930, 1.3, 0.06, 'sine', 0);
  }

  playPedHop() {
    this._tone(330, 520, 0.12, 0.12, 'sine', 0);
  }

  playTicket() {
    this._tone(392, 349, 0.16, 0.2, 'triangle', 0);
    this._tone(311, 293.66, 0.24, 0.2, 'triangle', 0.16);
  }

  _startRadioLoop() {
    if (this.radioTimer) clearInterval(this.radioTimer);
    // Step sequencer playing subtle warm Freygish / Chassidic melodies
    const klezmer = [293.66, 369.99, 392.0, 440.0, 392.0, 369.99, 311.13, 293.66, 440.0, 466.16, 440.0, 392.0, 369.99, 311.13, 293.66, 0];
    const niggun = [220.0, 261.63, 293.66, 329.63, 293.66, 261.63, 246.94, 220.0, 329.63, 392.0, 349.23, 329.63, 293.66, 261.63, 246.94, 220.0];
    const shabbat = [293.66, 293.66, 369.99, 440.0, 587.33, 440.0, 392.0, 369.99, 311.13, 369.99, 392.0, 440.0, 369.99, 311.13, 293.66, 0];
    const basses = [146.83, 185.0, 196.0, 220.0];

    const tick = () => {
      const st = this.getStation();
      if (this.enabled && this.unlocked && st.id !== 'off') {
        const seq = st.id === 'klezmer' ? klezmer : st.id === 'niggun' ? niggun : shabbat;
        const note = seq[this.beat % seq.length];
        if (note > 0) {
          this._tone(note, note, 0.24, st.id === 'niggun' ? 0.048 : 0.055, st.id === 'shabbat' ? 'sine' : 'triangle', 0);
        }
        if (this.beat % 2 === 0) {
          const b = basses[Math.floor(this.beat / 4) % basses.length];
          this._tone(b * (st.id === 'niggun' ? 0.75 : 1), b * (st.id === 'niggun' ? 0.75 : 1), 0.34, 0.042, 'triangle', 0);
        }
        this.beat++;
      }
      const ms = st.bpm > 0 ? Math.round((60000 / st.bpm) * 0.5) : 450;
      this.radioTimer = setTimeout(tick, ms);
    };
    tick();
  }
}
