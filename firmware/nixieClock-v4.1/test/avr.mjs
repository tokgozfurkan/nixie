// A small ATmega328P simulator: the CPU and the peripherals this firmware uses.
// Used by test.mjs.
import { readFileSync } from 'node:fs';

export const MHZ = 16, SEC = 16e6, MS = 16e3;

const names = `NOP MOVW MULS MULSU CPC SBC ADD CPSE CP SUB ADC AND EOR OR MOV CPI SBCI SUBI ORI ANDI LDDY LDDZ STDY STDZ
LDS STS LDZP LDMZ LPM LPMP LDYP LDMY LDX LDXP LDMX POP PUSH STZP STMZ STYP STMY STX STXP STMX COM NEG SWAP INC ASR LSR ROR DEC
BSET BCLR RET RETI SLEEP WDR LPM0 IJMP ICALL JMP CALL ADIW SBIW CBI SBI SBIC SBIS MUL IN OUT RJMP RCALL LDI BRBS BRBC BLD BST SBRC SBRS BAD`.split(/\s+/);
const O = Object.fromEntries(names.map((n, i) => [n, i]));

function decode(w, next) {
  const d5 = (w >> 4) & 31, r5 = (w & 15) | ((w >> 5) & 16), d4 = 16 + ((w >> 4) & 15), k8 = ((w >> 4) & 0xF0) | (w & 15);
  const hi = w >> 10;
  if (w === 0) return [O.NOP, 0, 0];
  if ((w & 0xFF00) === 0x0100) return [O.MOVW, ((w >> 4) & 15) * 2, (w & 15) * 2];
  if ((w & 0xFF00) === 0x0200) return [O.MULS, d4, 16 + (w & 15)];
  if ((w & 0xFF88) === 0x0300) return [O.MULSU, 16 + ((w >> 4) & 7), 16 + (w & 7)];
  const two = { 1: O.CPC, 2: O.SBC, 3: O.ADD, 4: O.CPSE, 5: O.CP, 6: O.SUB, 7: O.ADC, 8: O.AND, 9: O.EOR, 10: O.OR, 11: O.MOV, 39: O.MUL }[hi];
  if (two !== undefined) return [two, d5, r5];
  const imm = { 3: O.CPI, 4: O.SBCI, 5: O.SUBI, 6: O.ORI, 7: O.ANDI, 14: O.LDI }[w >> 12];
  if (imm !== undefined) return [imm, d4, k8];
  if ((w & 0xD000) === 0x8000) {
    const q = (w & 7) | ((w >> 7) & 0x18) | ((w >> 8) & 0x20);
    return [w & 0x200 ? (w & 8 ? O.STDY : O.STDZ) : (w & 8 ? O.LDDY : O.LDDZ), d5, q];
  }
  if ((w & 0xFE00) === 0x9000) {
    const op = { 0: O.LDS, 1: O.LDZP, 2: O.LDMZ, 4: O.LPM, 5: O.LPMP, 9: O.LDYP, 10: O.LDMY, 12: O.LDX, 13: O.LDXP, 14: O.LDMX, 15: O.POP }[w & 15];
    return [op ?? O.BAD, d5, next];
  }
  if ((w & 0xFE00) === 0x9200) {
    const op = { 0: O.STS, 1: O.STZP, 2: O.STMZ, 9: O.STYP, 10: O.STMY, 12: O.STX, 13: O.STXP, 14: O.STMX, 15: O.PUSH }[w & 15];
    return [op ?? O.BAD, d5, next];
  }
  const fixed = { 0x9508: O.RET, 0x9518: O.RETI, 0x9588: O.SLEEP, 0x95A8: O.WDR, 0x95C8: O.LPM0, 0x9409: O.IJMP, 0x9509: O.ICALL }[w];
  if (fixed !== undefined) return [fixed, 0, 0];
  if ((w & 0xFF8F) === 0x9408) return [O.BSET, (w >> 4) & 7, 0];
  if ((w & 0xFF8F) === 0x9488) return [O.BCLR, (w >> 4) & 7, 0];
  if ((w & 0xFE0E) === 0x940C) return [O.JMP, 0, next];
  if ((w & 0xFE0E) === 0x940E) return [O.CALL, 0, next];
  if ((w & 0xFE00) === 0x9400) {
    const op = { 0: O.COM, 1: O.NEG, 2: O.SWAP, 3: O.INC, 5: O.ASR, 6: O.LSR, 7: O.ROR, 10: O.DEC }[w & 15];
    return [op ?? O.BAD, d5, 0];
  }
  if ((w & 0xFE00) === 0x9600) return [w & 0x100 ? O.SBIW : O.ADIW, 24 + ((w >> 4) & 3) * 2, (w & 15) | ((w >> 2) & 0x30)];
  if ((w & 0xFC00) === 0x9800) return [[O.CBI, O.SBIC, O.SBI, O.SBIS][(w >> 8) & 3], ((w >> 3) & 31) + 32, 1 << (w & 7)];
  if ((w & 0xF000) === 0xB000) return [w & 0x800 ? O.OUT : O.IN, d5, ((w & 15) | ((w >> 5) & 0x30)) + 32];
  if ((w & 0xF000) === 0xC000) return [O.RJMP, 0, ((w & 0xFFF) << 20) >> 20];
  if ((w & 0xF000) === 0xD000) return [O.RCALL, 0, ((w & 0xFFF) << 20) >> 20];
  if ((w & 0xF800) === 0xF000) return [w & 0x400 ? O.BRBC : O.BRBS, w & 7, ((w & 0x3F8) << 22) >> 25];
  if ((w & 0xF808) === 0xF800) return [[O.BLD, O.BST, O.SBRC, O.SBRS][(w >> 9) & 3], d5, 1 << (w & 7)];
  return [O.BAD, 0, w];
}

export class Avr {
  constructor(elfFile, board) {
    this.board = board;
    const f = readFileSync(elfFile), flash = new Uint8Array(32768).fill(0xFF);
    if (f.readUInt32BE(0) !== 0x7F454C46) throw new Error('Not an ELF file');
    for (let i = 0, p = f.readUInt32LE(28); i < f.readUInt16LE(44); i++, p += 32) {      // program segments
      const [type, from, , to, size] = [0, 4, 8, 12, 16].map(o => f.readUInt32LE(p + o));
      if (type === 1 && to + size <= 32768) flash.set(f.subarray(from, from + size), to);
    }
    this.symbols = {};
    const sect = i => { const p = f.readUInt32LE(32) + 40 * i; return { type: f.readUInt32LE(p + 4), at: f.readUInt32LE(p + 16), size: f.readUInt32LE(p + 20), link: f.readUInt32LE(p + 24) }; };
    for (let i = 0; i < f.readUInt16LE(48); i++) {
      const s = sect(i); if (s.type !== 2) continue;
      const text = sect(s.link).at;
      for (let p = s.at; p < s.at + s.size; p += 16) {
        const n = text + f.readUInt32LE(p); this.symbols[f.toString('latin1', n, f.indexOf(0, n))] = f.readUInt32LE(p + 4) & 0xFFFF;
      }
    }
    this.flash = flash;
    this.op = new Uint8Array(16384); this.a = new Uint8Array(16384); this.b = new Int32Array(16384); this.len = new Uint8Array(16384);
    for (let i = 0; i < 16384; i++) {
      const w = flash[2 * i] | flash[2 * i + 1] << 8, n = flash[(2 * i + 2) & 32767] | flash[(2 * i + 3) & 32767] << 8;
      const [op, a, b] = decode(w, n);
      this.op[i] = op; this.a[i] = a; this.b[i] = b;
      this.len[i] = op === O.LDS || op === O.STS || op === O.JMP || op === O.CALL ? 2 : 1;
    }
    this.eeprom = new Uint8Array(1024).fill(0xFF); this.eeWrites = 0; this.eeBusy = 0;    // keeps its contents without power
    this.cyc = 0; this.lowSp = 0x8FF; this.resets = 0; this.uart = ''; this.rx = [];
    this.reset(1);
  }

  reset(cause) {
    const ram = this.m;
    this.m = new Uint8Array(0x900);
    if (ram) this.m.set(ram.subarray(0x100), 0x100);       // RAM survives a reset
    this.pc = 0; this.sreg = 0; this.m[0x5E] = 0x08; this.m[0x5D] = 0xFF;
    this.m[0x54] = cause; this.m[0xC0] = 0x20; this.m[0xB9] = 0xF8;
    this.t0 = this.cyc; this.t1 = this.cyc; this.t0next = this.cyc + 16384;
    this.t1a = this.t1b = Infinity; this.adcAt = Infinity; this.t2 = Infinity; this.twiAt = Infinity; this.txAt = Infinity;
    this.rxAt = this.rx.length ? this.cyc + 1400 : Infinity;
    this.wdtLen = 0; this.wdtAt = Infinity; this.udr = null; this.rxByte = 0;
    this.irq = false; this.hold = 0; this.next = 0; this.adc = 0; this.adcMux = 0; this.twi = 'idle';
    this.board.pins(this);
  }

  send(text) { for (const c of text) this.rx.push(c.charCodeAt(0)); if (this.rxAt === Infinity) this.rxAt = this.cyc + 1400; this.next = 0; }

  // ------------------------------- registers ------------------------------
  pin(port) {                                               // port: 0 = B, 1 = C, 2 = D
    const at = 0x23 + 3 * port, ddr = this.m[at + 1], out = this.m[at + 2];
    return (out & ddr) | (this.board.input(this, port, out) & ~ddr);
  }
  tcnt1() { return Math.floor((this.cyc - this.t1) / 8) % ((this.m[0x88] | this.m[0x89] << 8) + 1); }
  read(at) {
    const m = this.m;
    switch (at) {
      case 0x23: return this.pin(0); case 0x26: return this.pin(1); case 0x29: return this.pin(2);
      case 0x3F: return (m[at] & ~2) | (this.cyc < this.eeBusy ? 2 : 0);
      case 0x46: return Math.floor((this.cyc - this.t0) / 64) & 255;
      case 0x5F: return this.sreg;
      case 0x78: return this.adc & 255; case 0x79: return this.adc >> 8;
      case 0x84: { const t = this.tcnt1(); this.temp = t >> 8; return t & 255; } case 0x85: return this.temp;
      case 0xC6: m[0xC0] &= 0x7F; return this.rxByte;
      default: return m[at];
    }
  }
  write(at, v) {
    const m = this.m;
    switch (at) {
      case 0x23: case 0x26: case 0x29: m[at + 2] ^= v; this.board.pins(this); return;
      case 0x24: case 0x25: case 0x27: case 0x28: case 0x2A: case 0x2B:
        if (m[at] !== v) { m[at] = v; this.board.pins(this); } return;
      case 0x35: case 0x36: case 0x37: m[at] &= ~v; return;             // interrupt flags: write 1 to clear
      case 0x3F: {                                                      // EEPROM: 1 = read, 4 then 2 = write
        const cell = (m[0x41] | m[0x42] << 8) & 1023;
        if (v & 1) m[0x40] = this.eeprom[cell];
        if (v & 2 && m[at] & 4 && this.cyc >= this.eeBusy) { this.eeprom[cell] = m[0x40]; this.eeWrites++; this.eeBusy = this.cyc + 3.4 * MS; v &= ~4; }
        m[at] = v & ~3; return;
      }
      case 0x5F: this.sreg = v; this.irq = true; return;
      case 0x60:                                                        // watchdog
        if ((v & 0x18) === 0x18) { m[0x60] = v; return; }
        m[0x60] = v; this.wdtLen = v & 8 ? (2048 << ((v & 7) | (v & 32 ? 8 : 0))) * 128 : 0;    // 128 kHz clock
        this.wdtAt = this.wdtLen ? this.cyc + this.wdtLen : Infinity; this.next = 0; return;
      case 0x6E: case 0x6F: case 0x70: m[at] = v; this.irq = true; return;
      case 0x7A: {
        if (v & 0x10) v &= ~0x10; else v |= m[at] & 0x10;               // ADIF: write 1 to clear
        if ((v & 0xC0) === 0xC0 && this.adcAt === Infinity) { this.adcAt = this.cyc + 25 * 128; this.adcMux = m[0x7C] & 15; }
        if (!(v & 0x80)) this.adcAt = Infinity;
        m[at] = v; this.irq = true; this.next = 0; return;
      }
      case 0x81: case 0x88: case 0x8A: case 0x84: m[at] = v; if (at === 0x88 || at === 0x8A) m[at + 1] = this.temp; this.timer1(at === 0x84 || at === 0x81); return;
      case 0x85: case 0x89: case 0x8B: this.temp = v; return;
      case 0xB1: m[at] = v; this.t2 = (v & 7) === 5 ? this.cyc + 128 * (m[0xB3] + 1) : Infinity; this.next = 0; return;   // timer 2, clock / 128
      case 0xBC: {
        if (v & 0x80) { m[at] = v & 0x7F; this.twiGo(v); } else { m[at] = v | (m[at] & 0x80); if (!(v & 4)) { this.twiAt = Infinity; this.twi = 'idle'; } }
        return;
      }
      case 0xC0: m[at] = (m[at] & 0xBC) | (v & 3); return;
      case 0xC1: m[at] = v; this.irq = true; return;
      case 0xC6:
        if (this.txAt === Infinity) this.txStart(v); else { this.udr = v; m[0xC0] &= ~0x20; }
        return;
      default: m[at] = v;
    }
  }
  poke32(at, v) { for (let i = 0; i < 4; i++) this.m[at + i] = v >>> (8 * i); }
  peek32(at) { const m = this.m; return (m[at] | m[at + 1] << 8 | m[at + 2] << 16 | m[at + 3] << 24) >>> 0; }
  bitTime() { return (this.m[0xC0] & 2 ? 8 : 16) * ((this.m[0xC4] | this.m[0xC5] << 8) + 1); }
  txStart(v) { this.uart += String.fromCharCode(v); this.txAt = this.cyc + 10 * this.bitTime(); this.next = 0; }
  timer1(restart) {
    if (restart) this.t1 = this.cyc;
    if ((this.m[0x81] & 7) !== 2) { this.t1a = this.t1b = Infinity; return; }
    const top = (this.m[0x88] | this.m[0x89] << 8) + 1, b = this.m[0x8A] | this.m[0x8B] << 8, len = top * 8;
    const base = this.t1 + Math.floor((this.cyc - this.t1) / len) * len;
    this.t1 = base; this.t1a = base + len; this.t1b = b < top ? base + b * 8 : Infinity;
    if (this.t1b <= this.cyc) this.t1b += len;
    this.next = 0;
  }
  twiGo(v) {
    const m = this.m, bit = 160;
    if (!(v & 4)) return;
    if (v & 0x10) { this.board.rtc.stop(this); this.twi = 'idle'; m[0xBC] &= ~0x90; m[0xBC] |= 0x10; this.twiNext = ['stop']; this.twiAt = this.cyc + bit; }
    else if (v & 0x20) { this.twiNext = ['start']; this.twiAt = this.cyc + bit * 1.5; }
    else if (this.twi === 'addr') { this.twiNext = ['addr', m[0xBB]]; this.twiAt = this.cyc + 9 * bit; }
    else if (this.twi === 'tx') { this.twiNext = ['tx', m[0xBB]]; this.twiAt = this.cyc + 9 * bit; }
    else if (this.twi === 'rx') { this.twiNext = ['rx', v & 0x40]; this.twiAt = this.cyc + 9 * bit; }
    if (this.board.rtc.holding) this.twiAt = Infinity;                  // bus held low: nothing ever finishes
    this.next = 0;
  }
  twiDone() {
    const [what, x] = this.twiNext, m = this.m, rtc = this.board.rtc;
    this.twiAt = Infinity;
    if (what === 'stop') { m[0xBC] &= ~0x10; return; }
    let status = 0xF8;
    if (what === 'start') { status = this.twi === 'idle' ? 0x08 : 0x10; this.twi = 'addr'; }
    if (what === 'addr') {
      const ok = rtc.address(this, x);
      this.twi = !ok ? 'none' : x & 1 ? 'rx' : 'tx';
      status = x & 1 ? (ok ? 0x40 : 0x48) : (ok ? 0x18 : 0x20);
    }
    if (what === 'tx') { rtc.put(this, x); status = 0x28; }
    if (what === 'rx') { m[0xBB] = rtc.get(this); status = x ? 0x50 : 0x58; }
    m[0xB9] = status; m[0xBC] |= 0x80;
  }

  // -------------------------------- events --------------------------------
  events() {
    const c = this.cyc, m = this.m;
    if (c >= this.t0next) { this.t0next += 16384; m[0x35] |= 1; }
    if (c >= this.t1a) { this.t1a += ((m[0x88] | m[0x89] << 8) + 1) * 8; m[0x36] |= 2; }
    if (c >= this.t1b) { this.t1b += ((m[0x88] | m[0x89] << 8) + 1) * 8; m[0x36] |= 4; }
    if (c >= this.adcAt) {                                              // free running: the next one starts now, with the channel selected now
      this.adc = this.board.analog(this, this.adcMux); this.adcMux = m[0x7C] & 15;
      m[0x7A] |= 0x10; this.adcAt = m[0x7A] & 0x20 ? this.adcAt + 1664 : Infinity;
    }
    if (c >= this.twiAt) this.twiDone();
    if (c >= this.txAt) { this.txAt = Infinity; if (this.udr !== null) { const v = this.udr; this.udr = null; m[0xC0] |= 0x20; this.txStart(v); } else m[0xC0] |= 0x40; }
    if (c >= this.rxAt) {
      if (!(m[0xC1] & 0x10)) this.rxAt = c + 1400;
      else { this.rxByte = this.rx.shift(); m[0xC0] |= 0x80; this.rxAt = this.rx.length ? c + 1400 : Infinity; }
    }
    if (c >= this.t2) { this.t2 += 128 * (m[0xB3] + 1); m[0x37] |= 2; }
    if (c >= this.wdtAt) { this.resets++; this.board.log?.('watchdog'); this.reset(8); }
    if (c >= this.board.nextAt) this.board.event(this);
    this.next = Math.min(this.t0next, this.t1a, this.t1b, this.adcAt, this.twiAt, this.txAt, this.rxAt, this.t2, this.wdtAt, this.board.nextAt);
    this.irq = true;
  }
  vector() {
    const m = this.m;
    if (m[0x37] & m[0x70] & 2) { m[0x37] &= ~2; return 7; }
    if (m[0x36] & m[0x6F] & 2) { m[0x36] &= ~2; return 11; }
    if (m[0x36] & m[0x6F] & 4) { m[0x36] &= ~4; return 12; }
    if (m[0x35] & m[0x6E] & 1) { m[0x35] &= ~1; return 16; }
    if ((m[0xC0] & 0x80) && (m[0xC1] & 0x80)) return 18;
    if ((m[0xC0] & 0x20) && (m[0xC1] & 0x20)) return 19;
    if ((m[0x7A] & 0x18) === 0x18) { m[0x7A] &= ~0x10; return 21; }
    return 0;
  }

  // ---------------------------------- CPU ---------------------------------
  run(until) {
    const { op, a: A, b: B, len, flash } = this;
    while (this.cyc < until) {
      if (this.cyc >= this.next) this.events();
      const m = this.m;
      if (this.irq && (this.sreg & 128)) {
        if (this.hold) this.hold = 0;
        else {
          const v = this.vector();
          if (v) { this.push16(this.pc); this.pc = v * 2; this.sreg &= 127; this.cyc += 4; }
          else this.irq = false;
        }
      }
      const pc = this.pc, d = A[pc], k = B[pc];
      let s = this.sreg, t = 1, r;
      this.pc = pc + len[pc];
      switch (op[pc]) {
        case O.NOP: break;
        case O.MOVW: m[d] = m[k]; m[d + 1] = m[k + 1]; break;
        case O.MUL: r = m[d] * m[k]; m[0] = r; m[1] = r >> 8; s = (s & ~3) | (r >> 15) | (r ? 0 : 2); t = 2; break;
        case O.MULS: r = ((m[d] << 24) >> 24) * ((m[k] << 24) >> 24) & 0xFFFF; m[0] = r; m[1] = r >> 8; s = (s & ~3) | (r >> 15) | (r ? 0 : 2); t = 2; break;
        case O.MULSU: r = ((m[d] << 24) >> 24) * m[k] & 0xFFFF; m[0] = r; m[1] = r >> 8; s = (s & ~3) | (r >> 15) | (r ? 0 : 2); t = 2; break;
        case O.ADD: s = add(m, d, m[d], m[k], 0, s); break;
        case O.ADC: s = add(m, d, m[d], m[k], s & 1, s); break;
        case O.SUB: s = sub(m, d, m[d], m[k], 0, s, true, false); break;
        case O.SBC: s = sub(m, d, m[d], m[k], s & 1, s, true, true); break;
        case O.CP: s = sub(m, d, m[d], m[k], 0, s, false, false); break;
        case O.CPC: s = sub(m, d, m[d], m[k], s & 1, s, false, true); break;
        case O.SUBI: s = sub(m, d, m[d], k, 0, s, true, false); break;
        case O.SBCI: s = sub(m, d, m[d], k, s & 1, s, true, true); break;
        case O.CPI: s = sub(m, d, m[d], k, 0, s, false, false); break;
        case O.AND: s = logic(s, m[d] &= m[k]); break;
        case O.EOR: s = logic(s, m[d] ^= m[k]); break;
        case O.OR: s = logic(s, m[d] |= m[k]); break;
        case O.ANDI: s = logic(s, m[d] &= k); break;
        case O.ORI: s = logic(s, m[d] |= k); break;
        case O.MOV: m[d] = m[k]; break;
        case O.LDI: m[d] = k; break;
        case O.COM: m[d] = ~m[d]; s = logic(s, m[d]) | 1; break;
        case O.NEG: s = sub(m, d, 0, m[d], 0, s, true, false); break;
        case O.SWAP: m[d] = m[d] << 4 | m[d] >> 4; break;
        case O.INC: r = m[d] = m[d] + 1; r &= 255; s = nzv(s & ~0x1E, r, r === 0x80); break;
        case O.DEC: r = m[d] = m[d] - 1; r &= 255; s = nzv(s & ~0x1E, r, r === 0x7F); break;
        case O.ASR: { const c = m[d] & 1; r = m[d] = (m[d] & 128) | m[d] >> 1; s = nzv(s & ~0x1F, r, !!(r >> 7) !== !!c) | c; break; }
        case O.LSR: { const c = m[d] & 1; r = m[d] = m[d] >> 1; s = nzv(s & ~0x1F, r, !!c) | c; break; }
        case O.ROR: { const c = m[d] & 1; r = m[d] = m[d] >> 1 | (s & 1) << 7; s = nzv(s & ~0x1F, r, !!(r >> 7) !== !!c) | c; break; }
        case O.ADIW: { const x = m[d] | m[d + 1] << 8; r = (x + k) & 0xFFFF; m[d] = r; m[d + 1] = r >> 8; s = word(s, r, !(x & 0x8000) && (r & 0x8000), (x & 0x8000) && !(r & 0x8000)); t = 2; break; }
        case O.SBIW: { const x = m[d] | m[d + 1] << 8; r = (x - k) & 0xFFFF; m[d] = r; m[d + 1] = r >> 8; s = word(s, r, (x & 0x8000) && !(r & 0x8000), !(x & 0x8000) && (r & 0x8000)); t = 2; break; }
        case O.BSET: s |= 1 << d; if (d === 7) { this.irq = true; this.hold = 1; } break;
        case O.BCLR: s &= ~(1 << d); break;
        case O.BST: s = m[d] & k ? s | 64 : s & ~64; break;
        case O.BLD: m[d] = s & 64 ? m[d] | k : m[d] & ~k; break;
        case O.LDS: m[d] = this.get(k); t = 2; break;
        case O.STS: this.sreg = s; this.put(k, m[d]); t = 2; s = this.sreg; break;
        case O.LDDY: m[d] = this.get((m[28] | m[29] << 8) + k); t = 2; break;
        case O.LDDZ: m[d] = this.get((m[30] | m[31] << 8) + k); t = 2; break;
        case O.STDY: this.put((m[28] | m[29] << 8) + k, m[d]); t = 2; break;
        case O.STDZ: this.put((m[30] | m[31] << 8) + k, m[d]); t = 2; break;
        case O.LDX: m[d] = this.get(m[26] | m[27] << 8); t = 2; break;
        case O.STX: this.put(m[26] | m[27] << 8, m[d]); t = 2; break;
        case O.LDXP: case O.LDYP: case O.LDZP: case O.STXP: case O.STYP: case O.STZP: {
          const o = op[pc], p = o === O.LDXP || o === O.STXP ? 26 : o === O.LDYP || o === O.STYP ? 28 : 30, x = m[p] | m[p + 1] << 8;
          if (o === O.LDXP || o === O.LDYP || o === O.LDZP) m[d] = this.get(x); else this.put(x, m[d]);
          m[p] = x + 1; m[p + 1] = (x + 1) >> 8; t = 2; break;
        }
        case O.LDMX: case O.LDMY: case O.LDMZ: case O.STMX: case O.STMY: case O.STMZ: {
          const o = op[pc], p = o === O.LDMX || o === O.STMX ? 26 : o === O.LDMY || o === O.STMY ? 28 : 30, x = ((m[p] | m[p + 1] << 8) - 1) & 0xFFFF;
          m[p] = x; m[p + 1] = x >> 8;
          if (o === O.LDMX || o === O.LDMY || o === O.LDMZ) m[d] = this.get(x); else this.put(x, m[d]);
          t = 2; break;
        }
        case O.LPM0: m[0] = flash[m[30] | m[31] << 8]; t = 3; break;
        case O.LPM: m[d] = flash[m[30] | m[31] << 8]; t = 3; break;
        case O.LPMP: { const x = m[30] | m[31] << 8; m[d] = flash[x]; m[30] = x + 1; m[31] = (x + 1) >> 8; t = 3; break; }
        case O.PUSH: { const p = m[0x5D] | m[0x5E] << 8; m[p] = m[d]; if (p < this.lowSp) this.lowSp = p; m[0x5D] = p - 1; m[0x5E] = (p - 1) >> 8; t = 2; break; }
        case O.POP: { const p = (m[0x5D] | m[0x5E] << 8) + 1; m[d] = m[p]; m[0x5D] = p; m[0x5E] = p >> 8; t = 2; break; }
        case O.IN: m[d] = k === 0x5F ? s : this.read(k); break;
        case O.OUT: if (k === 0x5F) { if (!(s & 128) && (m[d] & 128)) this.hold = 1; s = m[d]; this.irq = true; } else this.write(k, m[d]); break;
        case O.SBI: this.write(d, d >= 0x35 && d <= 0x3D || d === 0x23 || d === 0x26 || d === 0x29 ? k : this.read(d) | k); t = 2; break;
        case O.CBI: this.write(d, this.read(d) & ~k); t = 2; break;
        case O.SBIC: if (!(this.read(d) & k)) t = this.skip(); break;
        case O.SBIS: if (this.read(d) & k) t = this.skip(); break;
        case O.SBRC: if (!(m[d] & k)) t = this.skip(); break;
        case O.SBRS: if (m[d] & k) t = this.skip(); break;
        case O.CPSE: if (m[d] === m[k]) t = this.skip(); break;
        case O.BRBS: if (s & (1 << d)) { this.pc += k; t = 2; } break;
        case O.BRBC: if (!(s & (1 << d))) { this.pc += k; t = 2; } break;
        case O.RJMP: this.pc = (this.pc + k) & 16383; t = 2; break;
        case O.JMP: this.pc = k; t = 3; break;
        case O.IJMP: this.pc = m[30] | m[31] << 8; t = 2; break;
        case O.RCALL: this.push16(this.pc); this.pc = (this.pc + k) & 16383; t = 3; break;
        case O.CALL: this.push16(this.pc); this.pc = k; t = 4; break;
        case O.ICALL: this.push16(this.pc); this.pc = m[30] | m[31] << 8; t = 3; break;
        case O.RET: this.pc = this.pop16(); t = 4; break;
        case O.RETI: this.pc = this.pop16(); s |= 128; this.irq = true; this.hold = 1; t = 4; break;
        case O.WDR: if (this.wdtLen) this.wdtAt = this.cyc + this.wdtLen; break;
        case O.SLEEP: break;
        default: throw new Error(`Unknown instruction at ${(pc * 2).toString(16)}`);
      }
      this.sreg = s;
      this.cyc += t;
    }
  }
  get(at) { return at >= 0x100 || at < 0x20 ? this.m[at] : this.read(at); }
  put(at, v) { if (at >= 0x100 || at < 0x20) { if (at >= 0x900) throw new Error('write outside RAM'); this.m[at] = v; } else this.write(at, v); }
  push16(v) { const m = this.m, p = m[0x5D] | m[0x5E] << 8; m[p] = v; m[p - 1] = v >> 8; m[0x5D] = p - 2; m[0x5E] = (p - 2) >> 8; if (p < this.lowSp) this.lowSp = p; }
  pop16() { const m = this.m, p = m[0x5D] | m[0x5E] << 8; m[0x5D] = p + 2; m[0x5E] = (p + 2) >> 8; return m[p + 1] << 8 | m[p + 2]; }
  skip() { const n = this.len[this.pc]; this.pc += n; return 1 + n; }
}

function nzv(s, r, v) { const n = r >> 7 & 1; return s | (r ? 0 : 2) | n << 2 | (v ? 8 : 0) | (n ^ (v ? 1 : 0)) << 4; }
function logic(s, r) { return nzv(s & ~0x1E, r & 255, false); }
function word(s, r, v, c) { const n = r >> 15; return (s & ~0x1F) | (c ? 1 : 0) | (r ? 0 : 2) | n << 2 | (v ? 8 : 0) | (n ^ (v ? 1 : 0)) << 4; }
function add(m, d, x, y, c, s) {
  const r = x + y + c, q = r & 255; m[d] = q;
  return nzv(s & ~0x3F, q, (~(x ^ y) & (x ^ q)) & 128) | (r >> 8) | ((x & 15) + (y & 15) + c > 15 ? 32 : 0);
}
function sub(m, d, x, y, c, s, store, keepZ) {
  const r = x - y - c, q = r & 255; if (store) m[d] = q;
  let f = nzv(s & ~0x3F, q, ((x ^ y) & (x ^ q)) & 128) | (r < 0 ? 1 : 0) | ((x & 15) - (y & 15) - c < 0 ? 32 : 0);
  if (keepZ && !(s & 2)) f &= ~2;
  return f;
}
