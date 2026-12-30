'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { useUpdateProfileMutation } from '../../../_lib/api/mutations';
import { firstFormError } from '../../../_lib/forms';
import {
  profileFormSchema,
  type ProfileFormValues,
} from '../../../_lib/schemas';
import { useUser } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

export function ProfileForm() {
  const user = useUser();
  const updateProfile = useUpdateProfileMutation();
  const [notice, setNotice] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ProfileFormValues>({
    resolver: zodResolver(profileFormSchema),
    defaultValues: {
      first_name: user.first_name,
      last_name: user.last_name ?? '',
      username: user.username ?? '',
      language_code: user.language_code ?? 'en',
    },
  });

  const onSubmit = async (values: ProfileFormValues) => {
    setNotice(null);
    setServerError(null);
    try {
      await updateProfile.mutateAsync({
        first_name: values.first_name,
        last_name: values.last_name,
        username: values.username,
        language_code: values.language_code,
      });
      setNotice('Profile saved.');
    } catch (error) {
      setServerError(toApiErrorMessage(error));
    }
  };

  const error = firstFormError(errors, serverError);

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="dash-card h-fit p-5 sm:p-6"
      noValidate
    >
      <h2 className="text-[18px] font-extrabold text-ink">Creator profile</h2>
      <p className="mt-1 text-[13px] text-ink/60">
        This name is shown in the dashboard and will be used on public character
        pages later.
      </p>

      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="settings-first-name" className="dash-label">
            First name <span aria-hidden="true">*</span>
          </label>
          <input
            id="settings-first-name"
            className="dash-input"
            maxLength={255}
            autoComplete="given-name"
            aria-invalid={Boolean(errors.first_name)}
            aria-describedby={
              errors.first_name ? 'settings-profile-error' : undefined
            }
            {...register('first_name')}
          />
        </div>
        <div>
          <label htmlFor="settings-last-name" className="dash-label">
            Last name
          </label>
          <input
            id="settings-last-name"
            className="dash-input"
            maxLength={255}
            autoComplete="family-name"
            aria-invalid={Boolean(errors.last_name)}
            aria-describedby={
              errors.last_name ? 'settings-profile-error' : undefined
            }
            {...register('last_name')}
          />
        </div>
        <div>
          <label htmlFor="settings-username" className="dash-label">
            Username
          </label>
          <input
            id="settings-username"
            className="dash-input"
            maxLength={255}
            autoComplete="username"
            placeholder="your-handle"
            aria-invalid={Boolean(errors.username)}
            aria-describedby={
              errors.username ? 'settings-profile-error' : undefined
            }
            {...register('username')}
          />
        </div>
        <div>
          <label htmlFor="settings-language" className="dash-label">
            Language
          </label>
          <select
            id="settings-language"
            className="dash-select"
            {...register('language_code')}
          >
            <option value="en">English</option>
            <option value="uk">Українська</option>
          </select>
        </div>
      </div>

      {error ? (
        <p
          id="settings-profile-error"
          role="alert"
          className="mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-4">
        <p
          role={notice ? 'status' : undefined}
          className="text-[13px] font-semibold text-[#047857]"
        >
          {notice}
        </p>
        <button
          type="submit"
          className="dash-btn dash-btn--primary"
          disabled={updateProfile.isPending}
        >
          <DashIcon name="check" size={15} />
          {updateProfile.isPending ? 'Saving…' : 'Save profile'}
        </button>
      </div>
    </form>
  );
}
