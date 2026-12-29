import { ButtonLink } from '../../ui/ButtonLink';

interface HeaderActionsProps {
  readonly base?: string;
}

export function HeaderActions({ base = '' }: HeaderActionsProps) {
  return (
    <div className="hidden items-center gap-2 sm:flex">
      <ButtonLink href={`${base}#early-access`} variant="primary" size="sm">
        Get early access
      </ButtonLink>
    </div>
  );
}
