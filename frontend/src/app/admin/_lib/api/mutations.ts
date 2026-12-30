import { useMutation, useQueryClient } from '@tanstack/react-query';
import { adminApiClient } from './client';
import {
  adminDtoSchema,
  userDtoSchema,
  walletDtoSchema,
  type AdminCreateValues,
  type AdminDto,
  type AdminResourceKey,
  type UserUpdateValues,
  type WalletAdjustmentValues,
} from './schemas';
import {
  adminAdminsCountQueryOptions,
  adminAdminsQueryOptions,
  adminQueryKeys,
  adminResourceCountQueryOptions,
  adminResourceDetailQueryOptions,
  adminResourceListQueryOptions,
  adminUserQueryOptions,
  adminUsersCountQueryOptions,
  adminUsersQueryOptions,
  adminTransactionsQueryOptions,
  adminWalletsQueryOptions,
} from './queries';
import { ADMIN_RESOURCES } from './schemas';

function cleanOptional(value: string): string | null {
  const trimmed = value.trim();
  return trimmed ? trimmed : null;
}

export function useAdminLoginMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (values: { username: string; password: string }) => {
      await adminApiClient.post('/admins/login', values, {
        skipRefresh: true,
      });
    },
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: adminQueryKeys.all });
    },
  });
}

export function useAdminLogoutMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      await adminApiClient.post('/admins/logout');
    },
    onSettled: () => {
      queryClient.removeQueries({ queryKey: adminQueryKeys.all });
    },
  });
}

export function useChangePasswordMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (values: {
      current_password: string;
      new_password: string;
    }) => {
      await adminApiClient.post('/admins/change-password', values, {
        skipRefresh: true,
      });
    },
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: adminQueryKeys.all });
    },
  });
}

export function useCreateAdminMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (values: AdminCreateValues) =>
      adminDtoSchema.parse(await adminApiClient.post('/admins', values)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: adminQueryKeys.admins });
      void queryClient.invalidateQueries({
        queryKey: adminQueryKeys.adminsCount,
      });
    },
  });
}

export function useUpdateAdminMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      patch,
    }: {
      id: string;
      patch: Partial<AdminCreateValues>;
    }): Promise<AdminDto> => {
      const body = { ...patch };
      if (!body.password) delete body.password;
      return adminDtoSchema.parse(
        await adminApiClient.patch(`/admins/${encodeURIComponent(id)}`, body),
      );
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: adminQueryKeys.admins });
      void queryClient.invalidateQueries({
        queryKey: adminQueryKeys.adminsCount,
      });
    },
  });
}

export function useDeleteAdminMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await adminApiClient.delete(`/admins/${encodeURIComponent(id)}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: adminQueryKeys.admins });
      void queryClient.invalidateQueries({
        queryKey: adminQueryKeys.adminsCount,
      });
    },
  });
}

function invalidateUsers(
  queryClient: ReturnType<typeof useQueryClient>,
  id?: string,
) {
  void queryClient.invalidateQueries({ queryKey: adminQueryKeys.users });
  void queryClient.invalidateQueries({
    queryKey: adminUsersCountQueryOptions.queryKey,
  });
  void queryClient.invalidateQueries({
    queryKey: adminUsersQueryOptions.queryKey,
  });
  if (id) {
    void queryClient.invalidateQueries({
      queryKey: adminUserQueryOptions(id).queryKey,
    });
  }
}

export function useUpdateUserProfileMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      values,
    }: {
      id: string;
      values: UserUpdateValues;
    }) => {
      const body = {
        first_name: values.first_name.trim(),
        last_name: cleanOptional(values.last_name),
        username: cleanOptional(values.username),
        google_email: cleanOptional(values.google_email),
        photo_url: cleanOptional(values.photo_url),
      };
      const data = await adminApiClient.patch(
        `/users/${encodeURIComponent(id)}`,
        body,
      );
      return userDtoSchema.parse(data);
    },
    onSuccess: (_user, { id }) => invalidateUsers(queryClient, id),
  });
}

export function useSetUserBlockedMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, blocked }: { id: string; blocked: boolean }) => {
      const data = await adminApiClient.post(
        `/users/${encodeURIComponent(id)}/${blocked ? 'block' : 'unblock'}`,
      );
      return userDtoSchema.parse(data);
    },
    onSuccess: (_user, { id }) => invalidateUsers(queryClient, id),
  });
}

export function useDeleteUserMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await adminApiClient.delete(`/users/${encodeURIComponent(id)}`);
    },
    onSuccess: (_data, id) => {
      queryClient.removeQueries({
        queryKey: adminUserQueryOptions(id).queryKey,
      });
      invalidateUsers(queryClient);
    },
  });
}

export function useDeleteResourceMutation(resource: AdminResourceKey) {
  const queryClient = useQueryClient();
  const config = ADMIN_RESOURCES[resource];
  return useMutation({
    mutationFn: async (id: string) => {
      if (config.readOnly) {
        throw new Error(`${config.pluralLabel} are read-only in admin.`);
      }
      await adminApiClient.delete(`${config.path}/${encodeURIComponent(id)}`);
    },
    onSuccess: (_data, id) => {
      void queryClient.invalidateQueries({
        queryKey: adminResourceListQueryOptions(resource).queryKey,
      });
      void queryClient.invalidateQueries({
        queryKey: adminResourceCountQueryOptions(resource).queryKey,
      });
      queryClient.removeQueries({
        queryKey: adminResourceDetailQueryOptions(resource, id).queryKey,
      });
    },
  });
}

export function useAdjustWalletMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      userId,
      values,
    }: {
      userId: string;
      values: WalletAdjustmentValues;
    }) => {
      const data = await adminApiClient.post(
        `/wallets/${encodeURIComponent(userId)}/adjustments`,
        { amount: values.amount, reason: values.reason },
      );
      return walletDtoSchema.parse(data);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: adminWalletsQueryOptions.queryKey,
      });
      void queryClient.invalidateQueries({
        queryKey: adminTransactionsQueryOptions.queryKey,
      });
    },
  });
}

export function invalidateAdminAdmins(
  queryClient: ReturnType<typeof useQueryClient>,
) {
  void queryClient.invalidateQueries({
    queryKey: adminAdminsQueryOptions.queryKey,
  });
  void queryClient.invalidateQueries({
    queryKey: adminAdminsCountQueryOptions.queryKey,
  });
}
