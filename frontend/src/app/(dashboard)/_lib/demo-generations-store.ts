import { GENERATION_COSTS, GENERATION_TIMING } from './config';
import type { Generation, GenerationInput } from './types';

const STORAGE_KEY = 'donaraid_demo_generations_v1';

interface DemoGenerationsState {
  readonly generations: Generation[];
  readonly pendingCompletions: string[];
}

const SERVER_STATE: DemoGenerationsState = {
  generations: [],
  pendingCompletions: [],
};

const ACTIVE_STATUSES = new Set<Generation['status']>([
  'pending',
  'queued',
  'processing',
]);

let state: DemoGenerationsState = SERVER_STATE;
let hydrated = false;
let storageAttached = false;
const listeners = new Set<() => void>();

function makeId(prefix: string): string {
  const random =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  return `${prefix}_${random}`;
}

function iso(now: number): string {
  return new Date(now).toISOString();
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object'
    ? (value as Record<string, unknown>)
    : null;
}

function readStoredState(): DemoGenerationsState {
  if (typeof window === 'undefined') return SERVER_STATE;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return SERVER_STATE;
    const parsed = asRecord(JSON.parse(raw));
    if (!parsed) return SERVER_STATE;
    const generations = Array.isArray(parsed.generations)
      ? (parsed.generations as Generation[])
      : [];
    const pendingCompletions = Array.isArray(parsed.pendingCompletions)
      ? (parsed.pendingCompletions as string[])
      : [];
    return { generations, pendingCompletions };
  } catch {
    return SERVER_STATE;
  }
}

function persist(): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Keep in-memory state if storage is blocked or full.
  }
}

function notify(): void {
  for (const listener of listeners) listener();
}

function ensureHydrated(): void {
  if (hydrated || typeof window === 'undefined') return;
  hydrated = true;
  state = readStoredState();
  if (!storageAttached) {
    storageAttached = true;
    window.addEventListener('storage', (event: StorageEvent) => {
      if (event.key !== STORAGE_KEY) return;
      state = readStoredState();
      notify();
    });
  }
}

function commit(next: DemoGenerationsState): void {
  state = next;
  persist();
  notify();
}

export function subscribeDemoGenerations(listener: () => void): () => void {
  ensureHydrated();
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function getDemoGenerationsSnapshot(): DemoGenerationsState {
  ensureHydrated();
  return state;
}

export function getDemoGenerationsServerSnapshot(): DemoGenerationsState {
  return SERVER_STATE;
}

export function resetDemoGenerationsStoreForTests(): void {
  state = SERVER_STATE;
  hydrated = false;
  storageAttached = false;
  listeners.clear();
}

export function createDemoGeneration(
  input: GenerationInput,
  userId: string,
  walletBalance: number,
  now = Date.now(),
): { ok: true; generation: Generation } | { ok: false; error: string } {
  ensureHydrated();
  const prompt = input.prompt.trim();
  if (!prompt) return { ok: false, error: 'Write a short prompt first.' };
  if (prompt.length > 1024) {
    return {
      ok: false,
      error: 'Prompt must be 1024 characters or fewer.',
    };
  }
  if (input.type === 'animation' && !input.character_id) {
    return { ok: false, error: 'Choose a character for this animation.' };
  }
  if (input.type === 'character' && !input.input_image_url) {
    return {
      ok: false,
      error: 'Upload a photo so the model knows what to build.',
    };
  }
  const cost = GENERATION_COSTS[input.type];
  if (walletBalance < cost) {
    return {
      ok: false,
      error: `Not enough credits. ${input.type === 'character' ? 'Character' : 'Animation'} generation costs ${cost} credits.`,
    };
  }
  const timestamp = iso(now);
  const generation: Generation = {
    id: makeId('gen'),
    user_id: userId,
    type: input.type,
    status: 'pending',
    prompt,
    input_image_url: input.input_image_url ?? null,
    character_id:
      input.type === 'animation' ? (input.character_id ?? null) : null,
    animation_id: null,
    credits_spent: cost,
    runpod_job_id: null,
    seed: input.seed ?? null,
    error: null,
    completed_at: null,
    created_at: timestamp,
    updated_at: timestamp,
  };
  commit({
    generations: [generation, ...state.generations],
    pendingCompletions: state.pendingCompletions,
  });
  return { ok: true, generation };
}

export function cancelDemoGeneration(
  id: string,
  now = Date.now(),
): { ok: true; generation: Generation } | { ok: false; error: string } {
  ensureHydrated();
  const existing = state.generations.find((item) => item.id === id);
  if (!existing) return { ok: false, error: 'Generation not found.' };
  if (!ACTIVE_STATUSES.has(existing.status)) {
    return { ok: false, error: 'This generation has already finished.' };
  }
  const timestamp = iso(now);
  const updated: Generation = {
    ...existing,
    status: 'cancelled',
    updated_at: timestamp,
  };
  commit({
    generations: state.generations.map((item) =>
      item.id === id ? updated : item,
    ),
    pendingCompletions: state.pendingCompletions.filter(
      (itemId) => itemId !== id,
    ),
  });
  return { ok: true, generation: updated };
}

export function retryDemoGeneration(
  id: string,
  userId: string,
  walletBalance: number,
  now = Date.now(),
): { ok: true; generation: Generation } | { ok: false; error: string } {
  ensureHydrated();
  const existing = state.generations.find((item) => item.id === id);
  if (!existing) return { ok: false, error: 'Generation not found.' };
  if (ACTIVE_STATUSES.has(existing.status)) {
    return { ok: false, error: 'This generation is still running.' };
  }
  return createDemoGeneration(
    {
      type: existing.type,
      prompt: existing.prompt,
      input_image_url: existing.input_image_url,
      character_id: existing.character_id,
      seed: existing.seed,
    },
    userId,
    walletBalance,
    now,
  );
}

export function advanceDemoGenerations(now = Date.now()): void {
  ensureHydrated();
  let changed = false;
  const timestamp = iso(now);
  const pending = new Set(state.pendingCompletions);
  const generations = state.generations.map((generation) => {
    if (!ACTIVE_STATUSES.has(generation.status)) return generation;
    const elapsed = now - Date.parse(generation.updated_at);
    if (
      generation.status === 'pending' &&
      elapsed >= GENERATION_TIMING.queueMs
    ) {
      changed = true;
      return {
        ...generation,
        status: 'queued' as const,
        updated_at: timestamp,
      };
    }
    if (
      generation.status === 'queued' &&
      elapsed >= GENERATION_TIMING.processMs
    ) {
      changed = true;
      return {
        ...generation,
        status: 'processing' as const,
        runpod_job_id: generation.runpod_job_id ?? `demo-${generation.id}`,
        updated_at: timestamp,
      };
    }
    if (
      generation.status === 'processing' &&
      elapsed >= GENERATION_TIMING.completeMs
    ) {
      changed = true;
      pending.add(generation.id);
      return {
        ...generation,
        status: 'completed' as const,
        completed_at: timestamp,
        updated_at: timestamp,
      };
    }
    return generation;
  });
  if (!changed) return;
  commit({
    generations,
    pendingCompletions: Array.from(pending),
  });
}

export function completeDemoGeneration(
  id: string,
  ids: { characterId?: string; animationId?: string },
): void {
  ensureHydrated();
  commit({
    generations: state.generations.map((generation) =>
      generation.id === id
        ? {
            ...generation,
            character_id: ids.characterId ?? generation.character_id,
            animation_id: ids.animationId ?? generation.animation_id,
          }
        : generation,
    ),
    pendingCompletions: state.pendingCompletions.filter((item) => item !== id),
  });
}

export function failDemoGeneration(id: string, error: string): void {
  ensureHydrated();
  const timestamp = new Date().toISOString();
  commit({
    generations: state.generations.map((generation) =>
      generation.id === id
        ? {
            ...generation,
            status: 'failed' as const,
            error,
            updated_at: timestamp,
          }
        : generation,
    ),
    pendingCompletions: state.pendingCompletions.filter((item) => item !== id),
  });
}
