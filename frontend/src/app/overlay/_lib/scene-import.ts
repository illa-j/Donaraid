import { z } from 'zod';
import { normalizeOverlaySettings, type OverlaySettings } from './scene-config';

/** Imported scene configs must be plain JSON objects. */
export const overlaySceneImportSchema = z.looseObject({});

export type SceneImportResult =
  { ok: true; settings: OverlaySettings } | { ok: false; error: string };

export function parseImportedOverlayScene(raw: string): SceneImportResult {
  let parsedJson: unknown;
  try {
    parsedJson = JSON.parse(raw);
  } catch {
    return { ok: false, error: 'That file is not valid JSON.' };
  }
  const parsed = overlaySceneImportSchema.safeParse(parsedJson);
  if (!parsed.success) {
    return { ok: false, error: 'Scene config must be a JSON object.' };
  }
  return { ok: true, settings: normalizeOverlaySettings(parsed.data) };
}
