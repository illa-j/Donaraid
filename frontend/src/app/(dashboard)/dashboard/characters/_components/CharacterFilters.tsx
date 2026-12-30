'use client';

export type VisibilityFilter = 'all' | 'public' | 'private';

export function CharacterFilters({
  query,
  visibility,
  shown,
  total,
  onQueryChange,
  onVisibilityChange,
}: {
  readonly query: string;
  readonly visibility: VisibilityFilter;
  readonly shown: number;
  readonly total: number;
  readonly onQueryChange: (value: string) => void;
  readonly onVisibilityChange: (value: VisibilityFilter) => void;
}) {
  return (
    <div className="dash-card mb-6 flex flex-col gap-3 p-4 sm:flex-row sm:items-end">
      <div className="min-w-0 flex-1">
        <label htmlFor="characters-search" className="dash-label">
          Search characters
        </label>
        <input
          id="characters-search"
          type="search"
          value={query}
          onChange={(event) => onQueryChange(event.target.value)}
          placeholder="Search by name or description…"
          className="dash-input"
        />
      </div>
      <div className="sm:w-[190px]">
        <label htmlFor="characters-visibility" className="dash-label">
          Visibility
        </label>
        <select
          id="characters-visibility"
          value={visibility}
          onChange={(event) =>
            onVisibilityChange(event.target.value as VisibilityFilter)
          }
          className="dash-select"
        >
          <option value="all">All characters</option>
          <option value="public">Public only</option>
          <option value="private">Private only</option>
        </select>
      </div>
      <p className="pb-2 text-[12px] font-bold whitespace-nowrap text-ink/65">
        {shown} of {total}
      </p>
    </div>
  );
}
