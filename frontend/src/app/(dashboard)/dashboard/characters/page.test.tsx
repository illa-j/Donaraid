import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import {
  makeAnimation,
  makeCharacter,
  makeCollection,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import CharactersPage from './page';

const { characterCardSpy } = vi.hoisted(() => ({
  characterCardSpy: vi.fn(),
}));

vi.mock('@/app/(dashboard)/_components/CharacterModelPreview', () => ({
  CharacterModelPreview: () => <div data-testid="character-preview" />,
}));

vi.mock('./_components/CharacterCard', async (importOriginal) => {
  const actual =
    await importOriginal<typeof import('./_components/CharacterCard')>();
  const { memo } = await import('react');
  const CharacterCardSpy = memo(function CharacterCardSpy(
    props: React.ComponentProps<typeof actual.CharacterCard>,
  ) {
    characterCardSpy(props.character.id);
    return <actual.CharacterCard {...props} />;
  });
  return { ...actual, CharacterCard: CharacterCardSpy };
});

describe('CharactersPage', () => {
  it('shows per-character counts and keeps unchanged cards memoized while searching', async () => {
    server.use(
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json([
          makeCharacter({ id: 'char-1', name: 'Bolt' }),
          makeCharacter({ id: 'char-2', name: 'Nova' }),
        ]),
      ),
      http.get('*/api/v1/users/me/animations', () =>
        HttpResponse.json([
          makeAnimation({ id: 'anim-1', character_id: 'char-1' }),
          makeAnimation({ id: 'anim-2', character_id: 'char-1' }),
          makeAnimation({ id: 'anim-3', character_id: 'char-2' }),
        ]),
      ),
      http.get('*/api/v1/users/me/collections', () =>
        HttpResponse.json([
          makeCollection({
            id: 'col-1',
            character_ids: ['char-1', 'char-2'],
          }),
          makeCollection({ id: 'col-2', character_ids: ['char-1'] }),
        ]),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<CharactersPage />);

    expect(
      await screen.findByRole('heading', { name: 'Bolt', level: 2 }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: 'Nova', level: 2 }),
    ).toBeInTheDocument();
    const cards = screen.getAllByRole('article');
    const boltCard = cards.find((card) =>
      within(card).queryByRole('heading', { name: 'Bolt', level: 2 }),
    );
    const novaCard = cards.find((card) =>
      within(card).queryByRole('heading', { name: 'Nova', level: 2 }),
    );
    expect(boltCard).toBeDefined();
    expect(novaCard).toBeDefined();
    expect(within(boltCard!).getAllByText('2')).toHaveLength(2);
    expect(within(novaCard!).getAllByText('1')).toHaveLength(2);

    characterCardSpy.mockClear();
    await user.type(screen.getByLabelText('Search characters'), 'nova');
    await waitFor(() =>
      expect(
        screen.queryByRole('heading', { name: 'Bolt', level: 2 }),
      ).toBeNull(),
    );
    expect(
      screen.getByRole('heading', { name: 'Nova', level: 2 }),
    ).toBeInTheDocument();
    expect(characterCardSpy).not.toHaveBeenCalledWith('char-2');
  });
});
