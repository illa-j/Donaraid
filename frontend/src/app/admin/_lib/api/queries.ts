import { queryOptions, useQueries, useQuery } from '@tanstack/react-query';
import { z } from 'zod';
import { adminApiGet } from './client';
import {
  ADMIN_RESOURCES,
  adminCountSchema,
  adminDtoSchema,
  adminListSchema,
  parseAdminRecord,
  parseAdminResource,
  paymentDtoSchema,
  transactionDtoSchema,
  userDtoSchema,
  walletDtoSchema,
  type AdminResourceKey,
} from './schemas';

const LIST_LIMIT = 500;

export const adminQueryKeys = {
  all: ['admin'] as const,
  me: ['admin', 'me'] as const,
  overview: ['admin', 'overview'] as const,
  admins: ['admin', 'admins'] as const,
  adminsCount: ['admin', 'admins', 'count'] as const,
  users: ['admin', 'users'] as const,
  usersCount: ['admin', 'users', 'count'] as const,
  user: (id: string) => ['admin', 'users', id] as const,
  resource: (resource: AdminResourceKey) =>
    ['admin', 'resource', resource] as const,
  resourceDetail: (resource: AdminResourceKey, id: string) =>
    ['admin', 'resource', resource, id] as const,
  wallets: ['admin', 'wallets'] as const,
  payments: ['admin', 'payments'] as const,
  transactions: ['admin', 'transactions'] as const,
} as const;

export const adminMeQueryOptions = queryOptions({
  queryKey: adminQueryKeys.me,
  queryFn: async () => adminDtoSchema.parse(await adminApiGet('/admins/me')),
  retry: false,
});

export const adminAdminsQueryOptions = queryOptions({
  queryKey: adminQueryKeys.admins,
  queryFn: async () =>
    adminListSchema.parse(
      await adminApiGet('/admins', { query: { limit: LIST_LIMIT } }),
    ),
});

export const adminAdminsCountQueryOptions = queryOptions({
  queryKey: adminQueryKeys.adminsCount,
  queryFn: async () =>
    adminCountSchema.parse(await adminApiGet('/admins/count')),
});

export const adminUsersQueryOptions = queryOptions({
  queryKey: adminQueryKeys.users,
  queryFn: async () =>
    z
      .array(userDtoSchema)
      .parse(await adminApiGet('/users', { query: { limit: LIST_LIMIT } })),
});

export const adminUsersCountQueryOptions = queryOptions({
  queryKey: adminQueryKeys.usersCount,
  queryFn: async () =>
    adminCountSchema.parse(await adminApiGet('/users/count')),
});

export function adminUserQueryOptions(id: string) {
  return queryOptions({
    queryKey: adminQueryKeys.user(id),
    queryFn: async () =>
      userDtoSchema.parse(
        await adminApiGet(`/users/${encodeURIComponent(id)}`),
      ),
    enabled: Boolean(id),
  });
}

export function adminResourceListQueryOptions(resource: AdminResourceKey) {
  const config = ADMIN_RESOURCES[resource];
  return queryOptions({
    queryKey: adminQueryKeys.resource(resource),
    queryFn: async () =>
      parseAdminResource(
        resource,
        await adminApiGet(config.path, { query: { limit: LIST_LIMIT } }),
      ),
  });
}

export function adminResourceCountQueryOptions(resource: AdminResourceKey) {
  const config = ADMIN_RESOURCES[resource];
  return queryOptions({
    queryKey: [...adminQueryKeys.resource(resource), 'count'] as const,
    queryFn: async () =>
      adminCountSchema.parse(await adminApiGet(`${config.path}/count`)),
  });
}

export function adminResourceDetailQueryOptions(
  resource: AdminResourceKey,
  id: string,
) {
  const config = ADMIN_RESOURCES[resource];
  return queryOptions({
    queryKey: adminQueryKeys.resourceDetail(resource, id),
    queryFn: async () =>
      parseAdminRecord(
        resource,
        await adminApiGet(`${config.path}/${encodeURIComponent(id)}`),
      ),
    enabled: Boolean(id),
  });
}

export const adminWalletsQueryOptions = queryOptions({
  queryKey: adminQueryKeys.wallets,
  queryFn: async () =>
    z
      .array(walletDtoSchema)
      .parse(await adminApiGet('/wallets', { query: { limit: LIST_LIMIT } })),
});

export const adminPaymentsQueryOptions = queryOptions({
  queryKey: adminQueryKeys.payments,
  queryFn: async () =>
    z
      .array(paymentDtoSchema)
      .parse(await adminApiGet('/payments', { query: { limit: LIST_LIMIT } })),
});

export const adminTransactionsQueryOptions = queryOptions({
  queryKey: adminQueryKeys.transactions,
  queryFn: async () =>
    z
      .array(transactionDtoSchema)
      .parse(
        await adminApiGet('/transactions', { query: { limit: LIST_LIMIT } }),
      ),
});

const OVERVIEW_COUNTS = [
  { key: 'users', label: 'Users', path: '/users/count' },
  { key: 'characters', label: 'Characters', path: '/characters/count' },
  { key: 'animations', label: 'Animations', path: '/animations/count' },
  { key: 'collections', label: 'Collections', path: '/collections/count' },
  { key: 'generations', label: 'Generations', path: '/generations/count' },
  { key: 'live-channels', label: 'Channels', path: '/live-channels/count' },
  { key: 'overlays', label: 'Overlays', path: '/overlays/count' },
  { key: 'live-triggers', label: 'Triggers', path: '/live-triggers/count' },
  { key: 'live-events', label: 'Live events', path: '/live-events/count' },
  { key: 'payments', label: 'Payments', path: '/payments/count' },
  { key: 'transactions', label: 'Transactions', path: '/transactions/count' },
  { key: 'wallets', label: 'Wallets', path: '/wallets/count' },
] as const;

export function useAdminMe() {
  return useQuery(adminMeQueryOptions);
}

export function useAdminOverviewCounts() {
  return useQueries({
    queries: OVERVIEW_COUNTS.map((item) => ({
      queryKey: [...adminQueryKeys.overview, item.key] as const,
      queryFn: async () => adminCountSchema.parse(await adminApiGet(item.path)),
    })),
    combine: (results) => ({
      counts: Object.fromEntries(
        results.map((result, index) => [
          OVERVIEW_COUNTS[index]!.key,
          result.data ?? null,
        ]),
      ) as Record<(typeof OVERVIEW_COUNTS)[number]['key'], number | null>,
      pending: results.some((result) => result.isPending),
      error: results.find((result) => result.isError)?.error ?? null,
      refetch: () => Promise.all(results.map((result) => result.refetch())),
    }),
  });
}

export { OVERVIEW_COUNTS };
