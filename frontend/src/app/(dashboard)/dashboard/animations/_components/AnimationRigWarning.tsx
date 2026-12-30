export function AnimationRigWarning({
  rigged,
  rigError,
}: {
  readonly rigged: boolean;
  readonly rigError: string | null;
}) {
  if (!rigError) return null;
  return (
    <p
      role="alert"
      className="mt-3 border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2 text-[13px] font-semibold text-[#92400e]"
    >
      <strong className="block">
        {rigged ? 'Latest rigging issue' : 'This character is not rigged yet'}
      </strong>
      {rigError} Animation generation is blocked until the character is rigged.
    </p>
  );
}
