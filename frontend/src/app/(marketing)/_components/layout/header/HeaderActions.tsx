import { ButtonLink } from '../../ui/ButtonLink';

export function HeaderActions() {
  return (
    <div className="hidden items-center gap-2 sm:flex">
      <ButtonLink href="/sign-in" variant="secondary" size="sm">
        Sign in
      </ButtonLink>
      <ButtonLink href="/sign-up" variant="primary" size="sm">
        Sign up
      </ButtonLink>
    </div>
  );
}
