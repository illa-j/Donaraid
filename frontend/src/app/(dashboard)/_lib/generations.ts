import type {
  Generation,
  GenerationOptions,
  GenerationProvider,
  GenerationRigResult,
  GenerationStatus,
} from './types';

export const ACTIVE_GENERATION_STATUSES: ReadonlySet<GenerationStatus> =
  new Set(['pending', 'queued', 'processing']);

export const TERMINAL_GENERATION_STATUSES: ReadonlySet<GenerationStatus> =
  new Set(['completed', 'failed', 'cancelled', 'timed_out']);

export function isActiveGenerationStatus(status: GenerationStatus): boolean {
  return ACTIVE_GENERATION_STATUSES.has(status);
}

export function isTerminalGenerationStatus(status: GenerationStatus): boolean {
  return TERMINAL_GENERATION_STATUSES.has(status);
}

export function parseCharacterRigResult(
  raw: unknown,
): GenerationRigResult | null {
  if (!raw || typeof raw !== 'object') return null;
  const record = raw as Record<string, unknown>;
  return {
    ok: record.ok === true,
    seed: typeof record.seed === 'number' ? record.seed : null,
    error:
      typeof record.error === 'string' && record.error.trim()
        ? record.error.trim()
        : null,
  };
}

export function readCharacterRigResult(
  generation: Generation,
): GenerationRigResult | null {
  return parseCharacterRigResult(generation.result?.rig);
}

export const RIG_FALLBACK_ADVICE =
  'Try a clear humanoid reference in a neutral A/T-pose, or retry the character generation with a different seed.';

export function generationProviderLabel(
  provider: GenerationProvider | null,
  options?: GenerationOptions,
): string | null {
  if (!provider) return null;
  if (provider === 'hymotion') return 'HyMotion';
  return (
    options?.character_providers.find((item) => item.id === provider)?.label ??
    provider
  );
}

export function slugifyClipName(value: string, maxLength = 40): string {
  const slug = value
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^[_-]+|[_-]+$/g, '');
  return slug.slice(0, maxLength).replace(/[_-]+$/g, '');
}
