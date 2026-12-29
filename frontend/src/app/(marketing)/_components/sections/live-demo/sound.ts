import type { GiftId } from '../../data/gifts';

/** Tiny 8-bit synth for the demo gift sounds (no assets, Web Audio only). */

type Pattern = {
  notes: number[];
  step: number;
  length: number;
  type: OscillatorType;
};

const PATTERNS: Record<GiftId, Pattern> = {
  rose: { notes: [76, 79, 84], step: 0.11, length: 0.18, type: 'triangle' },
  lollipop: {
    notes: [72, 76, 79, 84, 88],
    step: 0.085,
    length: 0.12,
    type: 'square',
  },
  guitar: {
    notes: [52, 59, 64, 67, 71, 67, 64],
    step: 0.075,
    length: 0.15,
    type: 'sawtooth',
  },
  rocket: {
    notes: [55, 62, 67, 74, 79, 86],
    step: 0.06,
    length: 0.12,
    type: 'square',
  },
  crown: {
    notes: [60, 64, 67, 72, 76, 79, 84],
    step: 0.09,
    length: 0.19,
    type: 'triangle',
  },
};

let audioContext: AudioContext | null = null;

function midiToFrequency(note: number) {
  return 440 * 2 ** ((note - 69) / 12);
}

export function playGiftSound(id: GiftId) {
  if (typeof window === 'undefined') return;
  try {
    const Ctor =
      window.AudioContext ??
      (window as unknown as { webkitAudioContext?: typeof AudioContext })
        .webkitAudioContext;
    if (!Ctor) return;

    audioContext ??= new Ctor();
    if (audioContext.state === 'suspended') void audioContext.resume();

    const ctx = audioContext;
    const pattern = PATTERNS[id];
    const master = ctx.createGain();
    master.gain.value = 0.5;
    master.connect(ctx.destination);

    const start = ctx.currentTime + 0.01;
    pattern.notes.forEach((note, index) => {
      const oscillator = ctx.createOscillator();
      const gain = ctx.createGain();
      const t0 = start + index * pattern.step;
      oscillator.type = pattern.type;
      oscillator.frequency.value = midiToFrequency(note);
      gain.gain.setValueAtTime(0.0001, t0);
      gain.gain.exponentialRampToValueAtTime(0.06, t0 + 0.012);
      gain.gain.exponentialRampToValueAtTime(0.0001, t0 + pattern.length);
      oscillator.connect(gain);
      gain.connect(master);
      oscillator.start(t0);
      oscillator.stop(t0 + pattern.length + 0.03);
    });
  } catch {
    // Sound is a nice-to-have; ignore blocked or unsupported audio contexts.
  }
}
