// audio-worklet.js: the Electron's sound, as the page posts it (Float32Array chunks at the context's rate), played
// from a queue.  Too much queued (the page ran ahead): the oldest is dropped down to the target; too little: the last
// sample is held (no click) until more comes.
class ElkAudio extends AudioWorkletProcessor {
  constructor() {
    super(); this.q = []; this.off = 0; this.queued = 0; this.last = 0; this.vol = 0.5;
    this.target = sampleRate * 0.06; this.max = sampleRate * 0.2;
    this.port.onmessage = (e) => {
      const d = e.data; if (d.vol !== undefined) { this.vol = d.vol; return; }
      if (d.flush) { this.q = []; this.off = 0; this.queued = 0; return; }
      this.q.push(d); this.queued += d.length;
      while (this.queued > this.max && this.q.length > 1) { const x = this.q.shift(); this.queued -= x.length - this.off; this.off = 0; if (this.queued <= this.target) break; }
    };
  }
  process(_, outputs) {
    const out = outputs[0][0]; let i = 0;
    while (i < out.length && this.q.length) {
      const b = this.q[0]; const n = Math.min(out.length - i, b.length - this.off);
      for (let k = 0; k < n; k++) out[i + k] = b[this.off + k] * this.vol;
      i += n; this.off += n; this.queued -= n; this.last = b[this.off - 1] * this.vol;
      if (this.off >= b.length) { this.q.shift(); this.off = 0; }
    }
    for (; i < out.length; i++) { this.last *= 0.995; out[i] = this.last; }
    for (let c = 1; c < outputs[0].length; c++) outputs[0][c].set(out);
    return true;
  }
}
registerProcessor("elk-audio", ElkAudio);
