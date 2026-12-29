import type { StepVisualId } from '../../data/how-it-works';
import { CharacterStepVisual } from './CharacterStepVisual';
import { GiftMappingStepVisual } from './GiftMappingStepVisual';
import { LiveStepVisual } from './LiveStepVisual';

interface StepVisualProps {
  readonly visual: StepVisualId;
}

export function StepVisual({ visual }: StepVisualProps) {
  if (visual === 'character') return <CharacterStepVisual />;
  if (visual === 'gifts') return <GiftMappingStepVisual />;
  return <LiveStepVisual />;
}
