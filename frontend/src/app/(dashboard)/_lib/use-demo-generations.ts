'use client';

import {
  cancelDemoGeneration,
  createDemoGeneration,
  retryDemoGeneration,
} from './demo-generations-store';
import { useCharacters, useUser, useWallet } from './selectors';
import type { GenerationInput, GenerationResult, SimpleResult } from './types';

export interface DemoGenerationActions {
  readonly createGeneration: (input: GenerationInput) => GenerationResult;
  readonly cancelGeneration: (id: string) => SimpleResult;
  readonly retryGeneration: (id: string) => GenerationResult;
}

/**
 * Generations are still simulated in the browser until the RunPod worker is
 * connected. Other dashboard resources use TanStack Query + the REST API.
 */
export function useDemoGenerationActions(): DemoGenerationActions {
  const user = useUser();
  const wallet = useWallet();
  const characters = useCharacters();

  return {
    createGeneration: (input) => {
      if (
        input.type === 'animation' &&
        input.character_id &&
        !characters.some((character) => character.id === input.character_id)
      ) {
        return {
          ok: false,
          error: 'Choose a character for this animation.',
        };
      }
      const result = createDemoGeneration(input, user.id, wallet.balance);
      if (!result.ok) return result;
      return { ok: true, generation: result.generation };
    },
    cancelGeneration: (id) => {
      const result = cancelDemoGeneration(id);
      if (!result.ok) return result;
      return { ok: true };
    },
    retryGeneration: (id) => {
      const result = retryDemoGeneration(id, user.id, wallet.balance);
      if (!result.ok) return result;
      return { ok: true, generation: result.generation };
    },
  };
}
