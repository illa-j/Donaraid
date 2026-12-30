'use client';

export function BackgroundUrlField({
  id,
  label,
  value,
  maxLength,
  placeholder,
  invalid,
  errorText,
  hint,
  onChange,
}: {
  readonly id: string;
  readonly label: string;
  readonly value: string;
  readonly maxLength: number;
  readonly placeholder: string;
  readonly invalid: boolean;
  readonly errorText: string;
  readonly hint: string;
  readonly onChange: (value: string) => void;
}) {
  return (
    <div>
      <label htmlFor={id} className="dash-label">
        {label}
      </label>
      <input
        id={id}
        className="dash-input"
        value={value}
        maxLength={maxLength}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
      />
      {invalid ? (
        <p className="mt-1.5 border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2 text-[12px] font-semibold text-[#92400e]">
          {errorText}
        </p>
      ) : (
        <p className="mt-1.5 text-[13px] leading-relaxed text-ink/65">{hint}</p>
      )}
    </div>
  );
}
