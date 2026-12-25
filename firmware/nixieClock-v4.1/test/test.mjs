// Runs the compiled firmware on a simulated v4.1 board and checks what it does.
//
//   node test.mjs path/to/nixieClock-v4.1.ino.elf [scenario name]
//
// The board model follows the PCB netlist (decoder, tubes, pins), not the tables
// in the firmware. The 200 V supply, the clock chip and the radio are simple
// models. This finds software mistakes. It says nothing about the real hardware.
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { fileURLToPath } from 'node:url';
import { availableParallelism } from 'node:os';
import { Avr, MS, SEC } from './avr.mjs';

let seed = 1;                                               // same "random" numbers in every run
function random() { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }

// ---------------------------------- time ---------------------------------
const Y2K = Date.UTC(2000, 0, 1) / 1000;
const london = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', hourCycle: 'h23', weekday: 'short',
  year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
function uk(t) {                                            // UK civil time, from the system's time zone database
  const p = Object.fromEntries(london.formatToParts(new Date((t + Y2K) * 1000)).map(x => [x.type, x.value]));
  const civil = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) / 1000 - Y2K;
  return { ...p, dow: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), summer: civil !== t,
    hhmm: p.hour + p.minute, text: `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}:${p.second}` };
}
const utc = s => Date.parse(s + 'Z') / 1000 - Y2K;
const bcd = v => Math.floor(v / 10) << 4 | v % 10, unbcd = v => (v >> 4) * 10 + (v & 15);

// ------------------------------- clock chip ------------------------------
class Rtc {
  constructor(rig, { time, ms = 0, lostPower = false, missing = false, counts = true, holdClocks = 0, ppm = 0 }) {
    Object.assign(this, { rig, missing, counts, hold: holdClocks, second: SEC * (1 + ppm * 1e-6) });
    this.r = new Uint8Array(16); this.ptr = 0; this.stopped = false; this.epoch = 0;
    this.r[0x0D] = 0x80;
    this.set(time ?? 0); if (lostPower) this.r[2] |= 0x80;
    this.start(SEC - ms * MS);
  }
  get holding() { return this.hold > 0; }
  set(t) {
    const d = new Date((t + Y2K) * 1000);
    this.r.set([bcd(d.getUTCSeconds()), bcd(d.getUTCMinutes()), bcd(d.getUTCHours()), bcd(d.getUTCDate()), d.getUTCDay(), bcd(d.getUTCMonth() + 1), bcd(d.getUTCFullYear() - 2000)], 2);
  }
  get time() { const r = this.r; return Date.UTC(2000 + unbcd(r[8]), unbcd(r[7] & 31) - 1, unbcd(r[5]), unbcd(r[4]), unbcd(r[3]), unbcd(r[2] & 127)) / 1000 - Y2K; }
  start(first) { const e = ++this.epoch; const tick = () => { if (e !== this.epoch) return; if (this.counts) { const vl = this.r[2] & 128; this.set(this.time + 1); this.r[2] |= vl; } this.lastTick = this.rig.avr?.cyc ?? 0; this.rig.after(this.second, tick); }; this.rig.after(first, tick); }
  address(avr, b) { this.reads = (this.reads ?? 0) + 1; if (this.missing || b >> 1 !== 0x51) return false; this.first = true; this.latch = this.r.slice(); return true; }
  put(avr, v) {
    if (this.first) { this.ptr = v & 15; this.first = false; return; }
    if (this.ptr === 0) {
      if ((v & 0x20) && !this.stopped) { this.stopped = true; this.epoch++; }
      if (!(v & 0x20) && this.stopped) { this.stopped = false; this.start(0.5078 * SEC); }   // from the data sheet
    }
    this.r[this.ptr] = v; this.ptr = (this.ptr + 1) & 15;
  }
  get() { const v = this.latch[this.ptr]; this.ptr = (this.ptr + 1) & 15; return v; }
  stop() {}
}

// --------------------------------- board ---------------------------------
const CATHODE = [1, 4, 8, 0, 7, 6, 5, 3, 2, 9];            // K155ID1 code -> tube digit, traced from the PCB
const TUBE_BIT = [3, 5, 6, 2];                              // N1..N4: PD3 PD5 PD6 PD2
const BUTTON = 1, GREEN = 2, RX_OFF = 4, MSF = 8;

class Rig {
  constructor({ rtc = { lostPower: true }, hv = {}, radio = null, now = utc('2026-12-24T18:29:15'), rail = 5, sag = 0, calibrated = false } = {}) {
    this.queue = []; this.nextAt = Infinity; this.problems = new Set(); this.seen = 0;
    this.hv = { volts: 0, adc: 0, on: false, at: 0, readyAt: 0, adcAt: 0, mode: 'ok', set: 200, peak: 0, starts: [], ...hv };
    this.rxReady = (radio?.slowStart ?? 0) * SEC;           // without a fast start the receiver needs minutes
    this.sampled = 0; this.unplugged = null;
    this.usb = rail; this.sag = sag; this.reference = 1.07;      // 5 V rail, how far the converter pulls it down, and the chip's "1.1 V"
    this.start = now; this.radio = radio; this.msfLevel = 0; this.button = false; this.red = []; this.anode = -1; this.anodeAt = 0; this.anodeOff = -1e9; this.code = 15;
    this.lit = this.noLit(); this.everLit = false; this.watchdogs = 0;
    this.rtc = new Rtc(this, rtc.time === undefined && !rtc.lostPower ? { time: now, ...rtc } : rtc);
    this.avr = new Avr(workerData.elf, this);
    if (calibrated) this.avr.eeprom.set([1070 & 255, 1070 >> 8], 18);
    if (radio) this.transmit(Math.floor(now) + 1);
    if (radio?.noise || radio?.bursts) this.noisy();
  }
  noLit() { return [0, 1, 2, 3].map(() => new Float64Array(11)); }
  log() { this.watchdogs++; this.anode = -1; }
  now() { return this.start + this.avr.cyc / SEC; }         // true UTC

  after(cycles, fn) { this.at((this.avr?.cyc ?? 0) + cycles, fn); }
  at(when, fn) {
    let i = this.queue.length; while (i && this.queue[i - 1][0] > when) i--;
    this.queue.splice(i, 0, [when, fn]); this.nextAt = this.queue[0][0]; if (this.avr) this.avr.next = 0;
  }
  event(avr) { while (this.queue.length && this.queue[0][0] <= avr.cyc) this.queue.shift()[1](); this.nextAt = this.queue[0]?.[0] ?? Infinity; }

  input(avr, port, out) {
    if (port === 1) return (this.button ? 0 : out & BUTTON) | (this.msfLevel ? MSF : 0) | (this.rtc.holding ? 0 : 0x10) | 0x20;
    return port === 2 ? 3 : 0xFF;
  }

  pins(avr) {
    const m = avr.m, d = m[0x2B] & m[0x2A], c = avr.cyc;
    if ((m[0x2B] & ~m[0x2A]) & 0x7C) this.problems.add('pull-up on a high-voltage pin');
    // I2C clock driven by hand, to free a stuck bus
    const scl = !(m[0x27] & 0x20); if (this.scl === false && scl && this.rtc.hold > 0) this.rtc.hold--; this.scl = scl;
    // 200 V supply
    const on = !!(d & 0x10);
    if (on !== this.hv.on) { this.supply(); this.hv.on = on; if (on) { this.hv.readyAt = c + 8 * MS; this.hv.starts.push(c); } }
    if (!!(d & 0x80) !== !!this.red.at(-1)?.on) this.red.push({ on: !!(d & 0x80), c });
    if (m[0x28] & m[0x27] & GREEN) this.greenSeen = true; if (d & 0x80) this.redSeen = true; const off = !!(m[0x28] & m[0x27] & RX_OFF);
    if (off && !this.rxOff) this.rxOffAt = c;
    if (!off && this.rxOff && c - this.rxOffAt > 50 * MS) this.rxReady = Math.min(this.rxReady, c + 4 * SEC);     // fast start, MAS6180C data sheet
    this.rxOff = off;
    // tubes
    const b = m[0x25] & m[0x24] & 15, code = (b >> 3 & 1) | (b & 2) | (b & 1) << 2 | (b & 4) << 1;
    const lit = TUBE_BIT.map((p, i) => d >> p & 1 ? i : -1).filter(i => i >= 0);
    if (lit.length > 1) this.problems.add('two tubes on at once');
    const a = lit[0] ?? -1;
    if (a === this.anode && a >= 0 && code !== this.code) this.problems.add('digit changed while a tube was on');
    if (code !== this.code && c - this.anodeOff < 0.05 * MS) this.problems.add('ghosting: digit changed before the last tube was dark');
    if (a !== this.anode) {
      if (this.anode >= 0) { const t = c - this.anodeAt; this.lit[this.anode][CATHODE[this.code] ?? 10] += t; this.longest = Math.max(this.longest ?? 0, t); this.anodeOff = c; }
      if (a >= 0) { if (c - this.anodeOff < 0.15 * MS) this.problems.add(`only ${((c - this.anodeOff) / 16).toFixed(0)} us dark between tubes`); this.everLit = true; }
      this.anode = a; this.anodeAt = c;
    }
    this.code = code;
  }

  // 0.44 uF charged by a 2 W supply after an 8 ms soft start. Without it, the two dividers
  // (2.02 M and 1.25 M) drain it with a time constant of 0.34 s
  supply() {
    const h = this.hv, c = this.avr?.cyc ?? 0;
    const driven = h.on || (h.mode === 'stuck' && h.starts.length), target = h.mode === 'runaway' ? 400 : h.mode === 'dead' ? 5 : h.set;
    if (driven) {
      const dt = c - Math.max(h.at, h.readyAt);
      if (h.volts > target) h.volts = Math.max(target, h.volts * Math.exp(-(c - h.at) / SEC / 0.3));
      else if (dt > 0) h.volts = Math.min(target, Math.sqrt(h.volts ** 2 + 9.1e6 * dt / SEC));
    } else h.volts *= Math.exp(-(c - h.at) / SEC / 0.34);
    h.at = c; h.peak = Math.max(h.peak, h.volts);
  }
  // The 5 V rail is the reference of all measurements. It falls when the clock is unplugged
  rail() {
    const v = this.usb - (this.hv.on ? this.sag : 0);
    return this.unplugged ? Math.max(2.7, v - (v - 2.7) * (this.avr.cyc - this.unplugged.at) / this.unplugged.time) : v;
  }
  analog(avr, channel) {
    const h = this.hv, c = avr.cyc; this.supply();
    h.adc += (h.volts - h.adc) * (1 - Math.exp(-(c - (h.adcAt ?? 0)) / MS / 0.22)); h.adcAt = c;        // R49 and C27
    const pin = h.adc * 22 / 2022, target = channel === 6 ? pin : channel === 14 ? this.reference : 0;
    // The chip's reference is a weak source, so it takes a while to settle after a change of channel
    this.sampled = channel === 14 ? target + ((this.sampled ?? 0) - target) * Math.exp(-0.104 / 0.05) : target;
    return Math.max(0, Math.min(1023, Math.round(this.sampled / this.rail() * 1024 + (random() - 0.5) * 2)));
  }

  // MSF, as described by NPL. Each minute carries the time of the next one.
  frame(minute) {
    const t = uk(minute + 60), a = new Uint8Array(60), b = new Uint8Array(60), r = this.radio;
    const put = (from, weights, v) => weights.forEach((w, i) => { if (v >= w) { a[from + i] = 1; v -= w; } });
    put(17, [80, 40, 20, 10, 8, 4, 2, 1], t.year % 100); put(25, [10, 8, 4, 2, 1], +t.month); put(30, [20, 10, 8, 4, 2, 1], +t.day);
    put(36, [4, 2, 1], r.wrongDay ? (t.dow + 1) % 7 : t.dow); put(39, [20, 10, 8, 4, 2, 1], +t.hour); put(45, [40, 20, 10, 8, 4, 2, 1], +t.minute);
    for (let i = 53; i < 59; i++) a[i] = 1;
    const odd = (from, to) => a.slice(from, to + 1).reduce((x, y) => x + y, 0) % 2 ? 0 : 1;
    b[54] = odd(17, 24); b[55] = odd(25, 35); b[56] = odd(36, 38); b[57] = odd(39, 51); b[58] = t.summer ? 1 : 0;
    b[53] = uk(minute + 3660).summer !== t.summer ? 1 : 0; b[3] = 1;                       // summer time warning, DUT1
    return { a, b };
  }
  transmit(second) {
    const r = this.radio, base = (second - this.start) * SEC, s = second % 60, minute = second - s;
    if (this.sent?.minute !== minute) this.sent = { minute, ...this.frame(minute) };
    const a = this.sent.a[s], b = this.sent.b[s];
    let off = s === 0 ? [[0, 500]] : a ? [[0, b ? 300 : 200]] : b ? [[0, 100], [200, 300]] : [[0, 100]];
    const wobble = () => (random() * 2 - 1) * (r.jitter ?? 0);
    if (r.random) off = [[random() * 300, 300 + random() * 300], [650, 650 + random() * 300]];
    if (r.spikes && random() < r.spikes) off.push([700, 712]);
    for (const [from, to] of off) {
      this.at(base + (from + (r.delay ?? 20) + wobble()) * MS, () => this.msf(1));
      this.at(base + (to + (r.delay ?? 20) + (r.stretch ?? 0) + wobble()) * MS, () => this.msf(0));
    }
    this.at(base + 0.99 * SEC, () => this.transmit(second + 1));
  }
  // Noise in the narrow band of the receiver, relative to the strength of the signal
  noisy() {
    const r = this.radio, gauss = () => { let u = -3; for (let i = 0; i < 6; i++) u += random(); return u * 1.414; };
    this.env = (this.env ?? 1) + ((this.carrierOff ? 0 : 1) - (this.env ?? 1)) * 0.154;
    this.n1 = (this.n1 ?? 0) * 0.895 + gauss() * 0.105; this.n2 = (this.n2 ?? 0) * 0.895 + this.n1 * 0.105;
    this.burst = this.burst > 0 ? this.burst - 2 : random() < (r.bursts ?? 0) * 0.002 ? 600 * random() : 0;
    const v = this.env + this.n2 * 6.1 * (r.noise ?? 0) + (this.burst > 0 ? Math.sin(this.avr.cyc / MS / 9) * 0.9 : 0);
    this.set(v < (this.msfLevel ? 0.55 : 0.45) ? 1 : 0); this.after(2 * MS, () => this.noisy());
  }
  msf(level) { this.carrierOff = level; if (!this.radio.noise && !this.radio.bursts) this.set(level); }
  set(level) {
    if ((this.avr?.cyc ?? 0) < this.rxReady) level = 1;
    if (this.rxOff || this.radio.off) level = 0;
    if (this.radio.needsQuiet && this.hv.volts > 60) level = random() < 0.5 ? 1 : 0;   // drowned by the converter
    this.msfLevel = level;
  }

  // -------------------------------- driving ------------------------------
  run(ms) { this.avr.run(this.avr.cyc + ms * MS); }
  until(test, ms) { const end = this.avr.cyc + ms * MS; while (this.avr.cyc < end) { if (test()) return true; this.run(5); } return test(); }
  type(text) { this.avr.send(text); }
  meter() { this.supply(); return Math.round(this.hv.volts); }                        // on TP1
  voltages() { this.text(); this.type('i'); this.run(300); const t = this.text(); return [+t.match(/High voltage (\d+)/)[1], +t.match(/5 V rail +(\S+) V/)?.[1]]; }     // as reported
  accurate([hv, rail], within = 0.04) { return Math.abs(hv - this.meter()) <= 3 && Math.abs(rail - this.rail()) <= within; }
  calibrate(volts = this.meter(), ms = 3000) { this.text(); this.type('v\r\n'); this.says('Type what', 3000); this.type(volts + '\r\n'); this.run(ms); return this.text(); }
  text() { const t = this.avr.uart.slice(this.seen); this.seen = this.avr.uart.length; return t; }
  status() { this.text(); this.type('i'); this.run(300); return this.text().match(/UK time\s+(\S+ \S+)/)?.[1] ?? ''; }
  says(what, ms) { const from = this.seen; const ok = this.until(() => this.avr.uart.indexOf(what, from) >= 0, ms); return ok; }
  shown(ms = 40) {                                          // what somebody looking at the tubes sees
    this.lit = this.noLit(); this.run(ms);
    return this.lit.map(t => { const all = t.reduce((x, y) => x + y, 0); if (all < 0.02 * ms * MS) return '-'; const d = t.findIndex(x => x > 0.9 * all); return d < 0 ? '?' : d === 10 ? 'x' : d; }).join('');
  }
  blinks() {                                                // error code on the red LED
    this.run(9000); const e = this.red.filter(x => x.on).map(x => x.c), groups = []; let n = 0;
    e.forEach((c, i) => { n++; if (i + 1 < e.length && e[i + 1] - c > 0.8 * SEC) { groups.push(n); n = 0; } });
    return this.avr.cyc - (e.at(-1) ?? -1e12) > 5 * SEC ? 0 : groups.at(-1) ?? 0;
  }
  unplug(ms) { this.unplugged = { at: this.avr.cyc, time: ms * MS }; this.run(ms); }     // until the brown-out reset at 2.7 V
  reset() { this.avr.uart = ''; this.seen = 0; this.anode = -1; this.avr.reset(2); }                      // what opening the serial monitor does
  powerCycle() { this.unplugged = null; this.supply(); this.hv.volts = 0; this.avr.m.fill(0); this.avr.uart = ''; this.seen = 0; this.anode = -1; this.avr.reset(1); }
  skip(seconds) {                                           // jump ahead: millis(), the clock chip and the real time
    while (!(this.avr.sreg & 128)) this.avr.run(this.avr.cyc + 1);
    const at = this.avr.symbols.timer0_millis; this.avr.poke32(at, this.avr.peek32(at) + seconds * 1000);
    const vl = this.rtc.r[2] & 128; this.rtc.set(this.rtc.time + seconds); this.rtc.r[2] |= vl;
    this.start += seconds; this.sent = null;
    if (this.radio) { this.queue = this.queue.filter(q => !/transmit|msf/.test(q[1])); this.transmit(Math.floor(this.now()) + 1); }
  }
  rtcError() { this.run(1100); const true_ = this.start + this.rtc.lastTick / SEC; return Math.round((this.rtc.time - true_) * 1000); }   // ms
}

// ------------------------------- scenarios -------------------------------
const from = (time, more = {}) => ({ now: utc(time), rtc: {}, ...more });   // clock chip already set

// Listens until the radio has set the clock, then compares everything with the true time
function sync(check, r, limit, note = '') {
  const t0 = r.now(); const ok = r.says('Radio: 20', limit * 1000);
  check(`synchronised within ${limit} s${note}`, ok, true, `${(r.now() - t0).toFixed(0)} s`); r.run(2500);
  const off = Math.abs((Date.parse(r.status().replace(' ', 'T') + 'Z') - Date.parse(uk(r.now()).text.replace(' ', 'T') + 'Z')) / 1000); check('right time and date', off <= 1);
  const e = r.rtcError(); check('clock chip set to UTC within 60 ms', Math.abs(e) <= 60, true, `${e} ms`);
}

// The supply runs away on a calibrated board. It has to be recognised whatever the 5 V rail does
function calibratedTrips(check, cases) {
  let r;
  for (const [name, more] of cases) {
    r = new Rig(from('2026-12-24T18:29:15', { calibrated: true, ...more })); r.run(4000); check(`${name}: running`, r.hv.on, true); r.text();
    r.supply(); r.hv.peak = 0; r.hv.mode = 'runaway'; if (more.drop) { r.until(() => r.meter() > 225, 50); r.usb = more.drop; }
    check(`${name}: shuts down`, r.until(() => !r.hv.on, 50)); check(`${name}: stays below 245 V`, r.hv.peak < 245, true, `${r.hv.peak.toFixed(0)} V peak`);
    r.run(1000); check(`${name}: recognised`, /too high/.test(r.text())); check(`${name}: saved`, r.avr.eeprom[16], 0xA5); r.run(11000); check(`${name}: no second try`, r.hv.starts.length, 1);
  }
  return r;
}
// The 5 V drops at 40 different moments. No waiting time may be cut short
function waits(check, calibrated) {
  let r, early = 0, late = 0;
  for (let i = 0; i < 40; i++) {
    r = new Rig(from('2026-12-24T18:29:15', { calibrated, rtc: { ms: 800 } })); r.run(600 + i * 1.37); if (!r.hv.on) check(`${i}: running`, false);
    r.usb = 4; r.run(400); if (r.hv.on || r.hv.starts.length > 1 || r.avr.eeWrites) early++; r.run(300); if (r.avr.eeWrites !== (calibrated ? 0 : 1)) late++;
  }
  check(calibrated ? 'no retry within 0.4 s' : 'not saved within 0.4 s', early, 0); check(calibrated ? 'nothing saved' : 'saved within 0.7 s', late, 0);
  return r;
}
function weak(more) { const r = new Rig(from('2026-12-24T18:29:15', { calibrated: true, ...more })); r.run(5000); return r; }

const scenarios = {
  'power-up, time and multiplexing'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.until(() => r.everLit, 4000);
    const sweep = []; for (let i = 0; i < 10; i++) { sweep.push(r.shown(60)); r.run(120); }
    check('sweep', sweep.join(' '), '0000 1111 2222 3333 4444 5555 6666 7777 8888 9999');
    r.run(500); check('time', r.shown(), '1829');
    r.lit = r.noLit(); r.run(5000);
    const duty = r.lit.map(t => t.reduce((x, y) => x + y, 0) / (5000 * MS) * 100);
    check('each tube lit 21-23 % of the time', duty.every(d => d > 21 && d < 23), true, duty.map(d => d.toFixed(1)).join(' '));
    check('never lit longer than 1.85 ms', r.longest / MS < 1.85, true, (r.longest / MS).toFixed(2));
    check('minute changes on time', r.until(() => uk(r.now()).hhmm === '1830', 60000)); r.run(60); check('next minute', r.shown(), '1830');
    check('red LED dark', r.blinks(), 0);
    return r;
  },
  'tube test: right digit on the right tube'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(5000); r.text(); r.type('t\r\n');
    let good = 0;
    for (let tube = 0; tube < 4; tube++) for (let d = 0; d < 10; d++) {
      r.says(`Tube ${tube + 1} shows ${d}`, 3000); r.run(20);
      const want = '----'.split('').map((x, i) => i === tube ? d : x).join(''), got = r.shown();
      if (got === want) good++; else check(`tube ${tube + 1} digit ${d}`, got, want);
      r.run(300);
    }
    check('all 40 digits right', good, 40);
    return r;
  },
  '200 V test'(check) {
    for (const [set, want] of [[140, 'never'], [172, 'NOT OK'], [226, 'NOT OK'], [200, '\nOK']]) {
      const r = new Rig(from('2026-12-24T18:29:15', { hv: { set } })); r.run(4000); r.text(); r.type('h\r\n'); r.run(1500); const dark = r.shown(); r.run(10500);
      check(`${set} V`, r.text().includes(want)); check('tubes dark', dark, '----');
      if (set === 200) { r.run(2500); check('the clock goes on', r.shown(), '1829'); return r; }
    }
  },
  'over-voltage'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(6000); check('running', r.hv.on, true);
    r.supply(); r.hv.peak = 0; r.hv.mode = 'runaway'; check('shuts down', r.until(() => !r.hv.on, 50));
    check('stays below 250 V', r.hv.peak < 250, true, `${r.hv.peak.toFixed(0)} V peak`);
    r.run(200); check('says so', /too high/.test(r.text())); check('tubes off', r.shown(), '----'); check('red LED blinks 3', r.blinks(), 3);
    r.run(15000); check('no second try', r.hv.starts.length, 1); check('saved with a single write', r.avr.eeWrites, 1);
    r.reset(); r.run(4000); check('serial monitor opened: stays off', r.hv.starts.length, 1); check('and says why', /too high\. It stays off/.test(r.text()));
    r.powerCycle(); r.run(4000); check('unplugged and back: stays off', r.hv.starts.length, 1); check('red LED still blinks 3', r.blinks(), 3);
    r.type('h\r\n'); r.run(12000); r.type('t\r\n'); r.run(3000); check('the tests cannot switch it on', r.hv.starts.length, 1); r.text();
    r.type('c\r\n'); r.run(1500); check('c alone is refused', /Type it like this/.test(r.text()) && r.hv.starts.length === 1);
    r.supply(); r.hv.peak = 0; r.type('clear\r\n'); r.run(3000); check('cleared too early: trips again', r.hv.starts.length === 2 && !r.hv.on && r.hv.peak < 250, true, `${r.hv.peak.toFixed(0)} V peak`);
    r.reset(); r.run(4000); check('and is saved again', r.hv.starts.length, 2);
    r.hv.mode = 'ok'; r.text(); r.type('clear\r\n'); r.run(4000); check('repaired and cleared: on', r.hv.on && /Cleared/.test(r.text()));
    r.powerCycle(); r.run(4000); check('on after a new plug', r.hv.on, true); r.text(); r.type('clear\r\n'); r.run(500); check('nothing left to clear', /no over-voltage/.test(r.text()) && r.hv.on);
    return r;
  },
  'over-voltage, calibrated'(check) { return calibratedTrips(check, [['5 V', {}], ['5.25 V', { rail: 5.25 }], ['4.6 V', { rail: 4.6 }]]); },
  'over-voltage while the 5 V drops'(check) { return calibratedTrips(check, [['to 4.2 V', { drop: 4.2 }], ['to 3.5 V', { drop: 3.5 }], ['back up when it is off', { sag: 0.6 }]]); },
  'over-voltage while the reference is measured'(check) {
    let worst = 0, r;
    for (let i = 0; i < 16; i++) {                          // starts at every moment around the 0.6 ms without a look at the 200 V
      r = new Rig(from('2026-12-24T18:29:15', { calibrated: true })); r.run(3000);
      const a = r.avr; while (a.m[0x7C] !== 0x46) a.run(a.cyc + 100); while (a.m[0x7C] !== 0x4E) a.run(a.cyc + 100);
      r.run(i * 0.1); r.supply(); r.hv.peak = 0; r.hv.mode = 'runaway'; r.until(() => !r.hv.on, 50); r.run(700); worst = Math.max(worst, r.hv.peak);
      if (!/too high/.test(r.text())) check(`${i}: recognised`, false);
    }
    check('below 250 V', worst < 250, true, `${worst.toFixed(0)} V peak`);
    return r;
  },
  'calibration'(check) {
    const r = new Rig(from('2026-12-24T18:29:15', { rail: 4.75 })); r.run(5000); check('not calibrated yet', /assuming 5\.00 V/.test(r.text())); r.type('i'); r.run(300);
    check('so it reads too high', +r.text().match(/High voltage (\d+)/)[1] > 208); check('calibrated', /Calibrated/.test(r.calibrate()));
    let v = r.voltages(); check('200 V and 5 V right', r.accurate(v), true, v.join(' V, ') + ' V'); check('two bytes written', r.avr.eeWrites, 2);
    for (const rail of [5.25, 5, 4.5, 4.2]) { r.usb = rail; r.run(3000); v = r.voltages(); check(`rail ${rail} V`, r.accurate(v) && r.hv.on, true, v.join(' V, ') + ' V'); }
    r.usb = 5; r.reset(); r.run(5000); v = r.voltages(); check('kept after a restart', r.accurate(v), true, v.join(' V, ') + ' V'); r.powerCycle(); r.run(5000); check('and without power', r.accurate(r.voltages()));
    r.calibrate('199.6'); v = r.voltages(); check('digits after the point do no harm', r.accurate(v, 0.06), true, v.join(' V, ') + ' V'); check('time', r.shown(), uk(r.now()).hhmm);
    return r;
  },
  'calibration: wrong or missing input'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(5000);
    for (const [name, text] of [['150 V', '150'], ['300 V', '300'], ['0 V', '000'], ['a letter', 'x']]) check(`${name} refused`, /Nothing changed/.test(r.calibrate(text, 300)));
    r.text(); r.type('v\r\n'); r.run(2700); check('tubes dark', r.shown(), '----'); r.run(61000); check('gives up after a minute', /Nothing changed/.test(r.text())); r.run(500); check('time', r.shown(), uk(r.now()).hhmm);
    check('nothing written', r.avr.eeWrites, 0);
    for (const bad of [0, 999, 1201, 0x04FF, 0xFF2E]) { r.avr.eeprom.set([bad & 255, bad >> 8], 18); r.reset(); r.run(2500); check(`${bad} mV in the EEPROM ignored`, /assuming 5\.00 V/.test(r.text())); }
    r.run(2000); r.type('q\r\n'); r.run(4000); check('works during quiet listening', /Calibrated/.test(r.calibrate('200')) && r.avr.eeprom[18] + 256 * r.avr.eeprom[19] > 1050);
    return r;
  },
  'weak 5 V supply: sudden drop'(check) {
    const r = weak(); check('running', r.hv.on, true); r.text(); r.usb = 4.1; r.run(200); check('drop to 4.1 V: off', r.hv.on, false);
    check('says why', /5 V rail drops/.test(r.text())); check('tubes dark', r.shown(), '----'); r.usb = 5; check('red LED blinks 6', r.blinks(), 6); r.run(3000); check('on again after 10 s', r.hv.on, true); r.run(2000); check('time', r.shown(), uk(r.now()).hhmm);
    r.run(30000); check('stays on', r.hv.starts.length, 2); check('not remembered', r.avr.eeWrites, 0);
    return r;
  },
  'weak 5 V supply: short drops'(check) {
    let r;
    for (const ms of [2, 10, 40, 300]) { r = weak(); r.usb = 4; r.run(ms); r.usb = 5; r.run(1000); const off = !r.hv.on; r.run(11000); check(`${ms} ms at 4 V: ${off ? 'short pause' : 'nothing happens'}`, r.hv.on && r.avr.eeWrites === 0); }
    r.type('q\r\n'); r.run(20); const n = r.hv.starts.length; r.usb = 4; r.run(500); r.usb = 5; r.run(11000); r.button = true; r.run(100); r.button = false; r.run(3000); check('drop while it is off: on afterwards', r.hv.on && r.hv.starts.length > n && r.avr.eeWrites === 0);
    return r;
  },
  'weak 5 V supply: slow drop'(check) {
    let r = weak(); for (let v = 5; v > 4.15; v -= 0.05) { r.usb = v; r.run(1000); } check('down to 4.2 V: stays on', r.hv.on && r.hv.starts.length === 1); check('time', r.shown(), uk(r.now()).hhmm);
    r = new Rig(from('2026-12-24T18:29:15')); r.run(6000); r.usb = 4.1; r.run(1000); check('not calibrated: treated as an over-voltage', /too high/.test(r.text()) && r.avr.eeprom[16] === 0xA5);
    return r;
  },
  'waiting times after a shutdown, calibrated'(check) { return waits(check, true); },
  'waiting times after a shutdown'(check) { return waits(check, false); },
  'weak 5 V supply: from the start'(check) {
    let r; for (const ms of [985, 975, 965, 500]) { r = weak({ rail: 4.2, rtc: { ms } }); check(`clock chip ${ms} ms into its second: on at once, no false alarm`, r.hv.on && r.hv.starts.length === 1 && !/FAULT/.test(r.text())); }
    return r;
  },
  'weak 5 V supply: under load'(check) {
    const r = weak({ sag: 1.2 }); r.run(36000); check('3.8 V: three starts in all', r.hv.starts.length, 3); check('red LED blinks 6', r.blinks(), 6); check('not remembered', r.avr.eeWrites, 0);
    r.sag = 0.2; r.reset(); r.run(5000); check('better supply: on', r.hv.on, true); const n = r.hv.starts.length; r.run(20000); check('and stays on', r.hv.on && r.hv.starts.length === n);
    return r;
  },
  'unplugging is not an over-voltage'(check) {
    let r;
    for (const calibrated of [false, true]) {
      r = new Rig(from('2026-12-24T18:29:15', { calibrated })); const is = calibrated ? 'calibrated, ' : '';
      for (const ms of [3, 10, 25, 60, 250]) {
        r.run(5000); check(`${is}${ms} ms: running`, r.hv.on, true); r.unplug(ms); if (ms > 3) check(`${is}${ms} ms: the falling 5 V does look like one`, r.hv.on, false);
        check(`${is}${ms} ms: nothing saved`, r.avr.eeWrites, 0); if (calibrated) check(`${ms} ms: not mistaken for one`, /too high/.test(r.avr.uart), false); r.powerCycle();
      }
      r.run(4000); check(`${is}on again`, r.hv.on, true); check(`${is}no alarm`, /FAULT/.test(r.text()), false);
    }
    return r;
  },
  'voltage measurement stops'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(5000); r.avr.m[0x7A] = 0; r.run(150); check('200 V off within 150 ms', r.hv.on, false); check('tubes dark', r.shown(), '----');
    check('restarts', r.until(() => r.watchdogs > 0, 3000)); r.run(5000); check('runs again', r.hv.on, true); check('time', r.shown(), '1829'); check('only once', r.watchdogs, 1);
    const n = r.hv.starts.length; r.until(() => { r.avr.m[0x7A] = 0; return false; }, 12000);
    check('dead for good: 200 V never switched on blindly', r.hv.starts.length, n); check('keeps restarting', r.watchdogs > 2); r.run(6000); check('on when it works again', r.hv.on, true);
    r.watchdogs = 0;
    return r;
  },
  'supply too weak'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(6000); r.hv.mode = 'dead'; r.run(1500);
    check('switched off', r.hv.on, false); check('tubes off', r.shown(), '----');
    check('red LED blinks 2', r.blinks(), 2); r.run(40000); check('three starts in all', r.hv.starts.length, 3);
    const gaps = r.hv.starts.slice(1).map((c, i) => (c - r.hv.starts[i]) / SEC); check('10 s apart', gaps.at(-1) > 10 && gaps.at(-1) < 11.5, true, gaps.map(g => g.toFixed(1)).join(' '));
    r.powerCycle(); r.hv.mode = 'ok'; r.run(4000); check('on after a restart', r.hv.on, true);
    r.hv.mode = 'dead'; r.run(2000); r.hv.mode = 'ok'; r.run(12000); check('recovers by itself', r.hv.on, true); r.run(2000); check('shows the time again', r.shown(), uk(r.now()).hhmm);
    return r;
  },
  'supply does not switch off'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(6000); r.hv.mode = 'stuck'; r.text(); r.type('q\r\n'); r.run(3000);
    check('no alarm yet', /FAULT/.test(r.text()), false); r.run(3000); check('alarm after 5 s', /still there/.test(r.text())); check('red LED blinks 4', r.blinks(), 4);
    return r;
  },
  'radio sets the time'(check) {
    const r = new Rig({ now: utc('2026-12-24T18:29:22'), radio: { needsQuiet: true } });
    r.run(3000); check('digits sweep first', r.everLit, true); check('then it goes quiet', r.until(() => !r.hv.on, 3000));
    sync(check, r, 75); check('tubes back on', r.hv.on, true); r.run(1500); check('time', r.shown(), uk(r.now()).hhmm); check('clock chip trusted', r.rtc.r[2] >> 7, 0);
    r.type('i'); r.run(400); const t = r.text(); check('status', /RTC chip     ok/.test(t) && /quality \d+ %/.test(t)); check('red LED dark', r.blinks(), 0);
    r.until(() => r.now() % 60 > 59.7, 61000); const before = r.shown(); r.run(400); check('minute changes with the real one', before + ' ' + r.shown(), uk(r.now() - 30).hhmm + ' ' + uk(r.now()).hhmm);
    return r;
  },
  'radio: receiver gets its fast start'(check) {
    const r = new Rig({ now: utc('2026-12-24T18:29:22'), radio: { needsQuiet: true, slowStart: 150 } }); sync(check, r, 75); return r;
  },
  'radio: summer, pulses 45 ms too long'(check) {
    const r = new Rig({ now: utc('2027-07-01T10:14:03.4'), radio: { stretch: 45, jitter: 12, delay: 30 } }); sync(check, r, 75); return r;
  },
  'radio: over midnight, pulses 25 ms too short'(check) {
    const r = new Rig({ now: utc('2027-02-28T23:59:12.7'), radio: { stretch: -25, jitter: 9, delay: 30 } }); sync(check, r, 140); return r;
  },
  'radio: exactly one minute is enough'(check) {
    const r = new Rig({ now: utc('2028-02-29T10:14:03.4'), radio: { stretch: 20, jitter: 5 } }); sync(check, r, 70); return r;
  },
  'radio: spring clock change'(check) {
    const r = new Rig({ now: utc('2027-03-28T00:59:21'), radio: {} }); sync(check, r, 125); return r;
  },
  'radio: bursts every 5 s'(check) {
    const r = new Rig({ now: utc('2027-05-09T21:07:33'), radio: { bursts: 0.2 } }); sync(check, r, 200); return r;
  },
  'radio: noise at 25 % of the signal'(check) {
    const r = new Rig({ now: utc('2027-11-19T05:41:48'), radio: { noise: 0.25 } }); sync(check, r, 260); return r;
  },
  'radio: listening through New Year'(check) {
    const r = new Rig(from('2026-12-31T23:56:40', { radio: {} })); r.run(300000);
    const errors = [...r.text().matchAll(/clock was (\S+)/g)].map(m => m[1]); check('compared every minute', errors.length >= 4, true, errors.join(' ') + ' ms');
    check('never out by more than 60 ms', errors.every(e => Math.abs(e) <= 60)); check('right time and date', r.status().slice(0, 16), uk(r.now()).text.slice(0, 16));
    return r;
  },
  'radio: monitor'(check) {
    const r = new Rig({ now: utc('2026-12-24T18:29:20'), radio: {} }); r.run(3000); r.text(); r.type('m\r\n'); r.run(60000); const t = r.text();
    check('minute mark', /\n(49|50|51)\d ms, quality (9\d|100) %, second 0,/.test(t)); check('a 1 and a 0', /\n(19|20|21)\d ms, .*bits 10/.test(t) && /\n(9|10)\d ms, .*bits 00/.test(t));
    return r;
  },
  'bad radio: wrong weekday'(check) {
    const r = new Rig({ now: utc('2026-12-24T18:29:50'), radio: { wrongDay: true } }); r.run(200000);
    check('never accepted', /Radio: /.test(r.text()), false); r.type('i'); r.run(300); check('though it was received well', /quality (9\d|100) %/.test(r.text()));
    return r;
  },
  'bad radio: only noise'(check) {
    const r = new Rig(from('2026-12-24T18:29:50', { radio: { noise: 30 } })); r.run(200000);
    check('nothing accepted', /Radio: /.test(r.text()), false); check('time still right', r.shown(), uk(r.now()).hhmm);
    return r;
  },
  'a big correction needs more evidence'(check) {
    const r = new Rig(from('2026-12-24T18:29:20', { rtc: { time: utc('2026-12-24T19:12:20') }, radio: {} })); r.run(90000); r.text();
    check('not after one minute', r.shown(), '1913'); sync(check, r, 60, ' more');
    return r;
  },
  'night silence: every night while the radio needs it'(check) {
    const r = new Rig(from('2027-01-10T02:50:00', { radio: { needsQuiet: true }, rtc: { time: utc('2027-01-10T02:50:05') } })); r.run(5000);
    for (const night of [1, 2]) {
      r.skip((10860 - r.rtc.time % 86400 + 86400) % 86400 - 8); r.run(3000);
      check(`night ${night}: on until 03:01`, r.hv.on, true); check(`night ${night}: 200 V off at 03:01`, r.until(() => !r.hv.on, 15000) && uk(r.now() + 5).hhmm === '0301'); r.run(500); r.text();
      const reads = r.rtc.reads; r.greenSeen = r.redSeen = false; const t0 = r.now(); check(`night ${night}: synchronised within 75 s`, r.says('Radio: ', 75000), true, `${(r.now() - t0).toFixed(0)} s`);
      check(`night ${night}: LEDs dark, clock chip left alone`, !r.greenSeen && !r.redSeen && r.rtc.reads === reads); r.run(4500);
      if (night === 1) check('5 s of drift corrected', /clock was (4[89]|50)\d\d ms out/.test(r.text()));
      check(`night ${night}: tubes back on`, r.shown(), uk(r.now()).hhmm);
    }
    const e = r.rtcError(); check('clock chip corrected', Math.abs(e) <= 60, true, `${e} ms`);
    return r;
  },
  'night silence: not after a sync during the day'(check) {
    const r = new Rig(from('2027-01-09T21:00:10', { radio: {} })); check('synchronised with the tubes on', r.says('Radio: ', 75000) && r.hv.on);
    r.skip(10860 - (r.rtc.time % 86400) + 86400 - 8); r.run(20000); check('03:01', uk(r.now()).hhmm, '0301'); check('tubes stay on', r.hv.on, true); check('time', r.shown(), '0301');
    return r;
  },
  'night silence: without a signal'(check) {
    const r = new Rig(from('2027-07-10T01:50:00')); r.run(5000); r.skip(655); check('starts at 03:01 summer time', r.until(() => !r.hv.on, 15000) && uk(r.now()).hhmm === '0301');
    r.run(85000); check('still off after 85 s', r.hv.on, false); r.run(7000); check('back after 90 s', r.hv.on, true); r.run(60000); check('only once', r.hv.on, true); check('time', r.shown(), uk(r.now()).hhmm);
    return r;
  },
  'night silence: noisy signal gets up to 10 minutes'(check) {
    const r = new Rig(from('2027-02-10T02:50:00', { radio: { noise: 0.35 } })); r.run(5000); r.skip(650); r.until(() => !r.hv.on, 15000); const t0 = r.now();
    r.run(100000); check('goes on after 100 s', r.hv.on, false); check('synchronised within 10 minutes', r.until(() => r.hv.on, 500000) && /Radio: /.test(r.text()), true, `${(r.now() - t0).toFixed(0)} s`); r.run(3000);
    r.until(() => r.now() % 60 > 1 && r.now() % 60 < 59, 3000); check('time', r.shown(), uk(r.now()).hhmm);       // not while the minute changes
    return r;
  },
  'no radio at all'(check) {
    const r = new Rig(); r.run(5500); check('quiet while the time is not set', r.hv.on, false); check('red LED blinks 1', r.blinks(), 1); r.run(60000); check('still quiet', r.hv.on, false);
    r.run(23000); check('gives up after 90 s', r.hv.on, true); r.run(3000); r.skip(290); r.run(8000); check('next try 5 minutes later', r.hv.on, false);
    return r;
  },
  'clock changes without the radio'(check) {
    for (const [name, t] of [['spring', '2027-03-28T00:59:53'], ['autumn', '2027-10-31T00:59:53'], ['new year', '2026-12-31T23:59:53'], ['leap day', '2028-02-28T23:59:53']]) {
      const r = new Rig(from(t)); r.run(5600); const a = r.shown(), want = uk(r.now()).hhmm; r.run(2500);
      check(name, a + ' ' + r.shown(), want + ' ' + uk(r.now()).hhmm);
      r.button = true; r.run(150); r.button = false; r.run(150); const p = uk(r.now()); check(`${name}, date on the button`, r.shown(), p.day + p.month);
      if (name === 'leap day') return r;
    }
  },
  'clock chip missing or stuck'(check) {
    for (const [name, rtc] of [['missing', { missing: true, lostPower: true }], ['bus stuck', { holdClocks: Infinity, lostPower: true }], ['not counting', { counts: false, time: utc('2026-12-24T18:00:00') }]]) {
      const r = new Rig({ now: utc('2026-12-24T18:29:15'), rtc }); r.run(3500);
      check(`${name}: starts anyway`, r.everLit && /no valid time/.test(r.text())); r.type('s20261224182920'); r.run(3000);
      check(`${name}: runs on its own crystal`, r.shown(), '1829'); r.run(3000); check(`${name}: red LED blinks 5`, r.blinks(), 5); check(`${name}: no restart`, r.watchdogs, 0);
    }
    const r = new Rig(from('2026-12-24T18:29:15', { rtc: { holdClocks: 5, time: utc('2026-12-24T18:29:15') } })); r.run(5000);
    check('half-finished read is cleared', r.shown(), '1829');
    return r;
  },
  'setting the time by hand'(check) {
    const r = new Rig(); r.run(2500); r.text();
    r.type('s20261324182920\r\n'); r.run(1200); check('month 13 refused', /Type it like this/.test(r.text())); r.type('s2026\r\n'); r.run(1500); check('too short refused', /Type it like this/.test(r.text()));
    let good = 0; const times = ['2026-12-24T18:30:00', '2027-06-15T00:20:00', '2028-02-29T12:00:00', '2027-03-28T01:30:00', '2031-10-25T22:59:59', '2099-12-31T23:59:50', '2027-01-01T00:00:00', '2036-08-31T23:30:30'];
    for (const t of times) {
      const p = uk(utc(t)); r.type('s' + p.text.replace(/\D/g, '') + '\r\n'); r.run(1300); const off = r.rtc.time - utc(t);
      if (r.text().includes('Set to ' + p.text) && (off === 0 || off === 1)) good++; else check(t, `${off} s off`, 'ok');
    }
    check('dates and summer time', good, times.length); r.run(3000); check('quiet time ends', r.hv.on, true);
    return r;
  },
  'button'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(5000);
    r.button = true; r.run(100); r.button = false; r.run(200); check('short: date', r.shown(), '2412'); r.run(4500); check('then the time', r.shown(), '1829');
    r.button = true; r.run(10); r.button = false; r.run(200); check('10 ms glitch ignored', r.shown(), '1829');
    r.button = true; r.run(2300); check('long: quiet', r.hv.on, false); r.button = false; r.run(500); check('still quiet when let go', r.hv.on, false); r.run(3000);
    r.button = true; r.run(100); r.button = false; r.run(3000); check('short press ends it', r.shown(), uk(r.now()).hhmm);
    return r;
  },
  'digit exercise at night'(check) {
    const r = new Rig(from('2026-12-24T00:58:50')); r.run(9000); check('time before', r.shown(), '0058'); r.until(() => uk(r.now()).hhmm === '0059' && r.now() % 60 > 45.2, 60000);
    r.lit = r.noLit(); r.run(12500); const share = r.lit.map(t => Math.min(...t.slice(0, 10)) / t.reduce((x, y) => x + y, 0)); check('every digit of every tube lit equally', share.every(s => s > 0.09), true);
    r.run(3000); check('back in time for the hour', r.shown(), '0100');
    r.skip(4 * 3600 + 59 * 60 + 40); r.run(5500); check('05:59: again', r.shown() !== '0559'); r.button = true; r.run(100); r.button = false; r.run(200); check('a button press stops it', r.shown(), '0559');
    return r;
  },
  'no digit exercise during the day'(check) {
    const r = new Rig(from('2026-12-24T06:58:50')); r.run(5000);
    for (const h of ['06', '07', '12', '18', '23']) { r.skip((h * 3600 + 3580 - r.rtc.time % 86400 + 86400) % 86400); let bad = 0; r.run(4000); for (let i = 0; i < 8; i++) { r.run(200); if (r.shown() !== uk(r.now()).hhmm) bad++; } r.run(500); check(`${h}:59`, r.shown() + ' ' + bad, `${h}59 0`); }
    return r;
  },
  'watchdog'(check) {
    const r = new Rig(from('2026-12-24T18:29:15')); r.run(5000); r.avr.m[0x6F] = 0; check('display interrupt lost: restarts', r.until(() => r.watchdogs > 0, 3000));
    check('high voltage off at the restart', r.hv.on, false); r.run(5000); check('runs again', r.shown(), '1829'); check('high voltage back on', r.hv.on, true); r.run(5000); check('only once', r.watchdogs, 1);
    r.watchdogs = 0;
    return r;
  },
  'after 49.7 days'(check) {
    const r = new Rig(from('2026-12-24T18:28:15')); r.run(5000);
    const at = r.avr.symbols.timer0_millis, hours = Math.floor((2 ** 32 - 4000 - r.avr.peek32(at)) / 3.6e6);
    for (let i = 0; i < hours; i++) { r.skip(3600); r.run(20); } r.button = true; r.run(100); r.button = false; r.run(200); r.skip(Math.floor((2 ** 32 - 4000 - r.avr.peek32(at)) / 1000));
    r.run(3000); check('before', r.shown(), uk(r.now()).hhmm); r.run(4000); check('millis() wrapped', r.avr.peek32(at) < 10000, true); check('after', r.shown(), uk(r.now()).hhmm);
    r.run(70000); check('a minute later', r.shown(), uk(r.now()).hhmm); check('high voltage still on', r.hv.on, true); check('red LED dark', r.blinks(), 0);
    return r;
  },
};

// --------------------------------- runner --------------------------------
if (isMainThread) {
  const [elf, only] = process.argv.slice(2);
  if (!elf) { console.log('Usage: node test.mjs path/to/nixieClock-v4.1.ino.elf [scenario name]'); process.exit(2); }
  const slow = n => /New Year|noisy|only noise|weekday/.test(n) ? 2 : /radio|night|weak|calibrat|reference|200|49|evidence/.test(n) ? 1 : 0;       // the longest first, so that the run ends sooner
  const todo = Object.keys(scenarios).filter(n => !only || n.includes(only)).sort((a, b) => slow(b) - slow(a)); let failed = 0, checks = 0, t0 = Date.now();
  const next = () => {
    const name = todo.shift(); if (!name) return Promise.resolve();
    return new Promise(done => {
      const w = new Worker(fileURLToPath(import.meta.url), { workerData: { elf, name } });
      w.on('message', m => { const bad = m.lines.filter(l => l.startsWith('  FAIL')); failed += bad.length; checks += m.lines.length; console.log(`${bad.length ? 'FAIL' : 'ok  '} ${name} (${m.seconds} s)`); if (only || bad.length) console.log(m.lines.join('\n')); if (bad.length) console.log(m.uart); });
      w.on('error', e => { failed++; console.log(`FAIL ${name}: ${e.stack}`); }); w.on('exit', done);
    }).then(next);
  };
  await Promise.all(Array.from({ length: Math.max(2, availableParallelism() - 4) }, next));
  console.log(`${checks} checks, ${failed} failed, ${((Date.now() - t0) / 1000).toFixed(0)} s`); process.exitCode = failed ? 1 : 0;
} else {
  const lines = [], t0 = Date.now();
  const check = (what, got, want = true, note = '') => lines.push(`  ${got === want ? 'ok  ' : 'FAIL'} ${what}${got === want ? '' : `: got ${got}, expected ${want}`}${note && ` (${note})`}`);
  const rig = scenarios[workerData.name](check);
  check('at least 200 bytes of memory never used', rig.avr.lowSp - rig.avr.symbols._end > 200, true, `${rig.avr.lowSp - rig.avr.symbols._end}`);
  check('no wiring rule broken', [...rig.problems].join(', '), ''); check('no unexpected restart', rig.watchdogs, 0);
  parentPort.postMessage({ lines, uart: rig.avr.uart.slice(-1500), seconds: Math.round((Date.now() - t0) / 1000) });
}
