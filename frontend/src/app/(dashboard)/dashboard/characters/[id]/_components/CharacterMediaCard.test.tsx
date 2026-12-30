import { screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { makeCharacter } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { toCharacter } from '../../../../_lib/api/adapters';
import { CharacterMediaCard } from './CharacterMediaCard';

vi.mock('../../../../_components/CharacterModelPreview', () => ({
  CharacterModelPreview: () => <div data-testid="preview" />,
}));

describe('CharacterMediaCard', () => {
  it('shows Rigged and Not rigged badges', () => {
    const { unmount } = renderWithProviders(
      <CharacterMediaCard
        character={toCharacter(makeCharacter({ is_rigged: true }))}
      />,
    );
    expect(screen.getByText('Rigged')).toBeInTheDocument();
    unmount();
    renderWithProviders(
      <CharacterMediaCard
        character={toCharacter(makeCharacter({ is_rigged: false }))}
      />,
    );
    expect(screen.getByText('Not rigged')).toBeInTheDocument();
  });
});
