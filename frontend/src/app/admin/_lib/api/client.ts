import { createApiClient } from '@/shared/api/client';

export const ADMIN_SESSION_EXPIRED_EVENT = 'donaraid:admin-session-expired';

export const adminApiClient = createApiClient({
  refreshPath: '/admins/refresh',
  sessionExpiredEvent: ADMIN_SESSION_EXPIRED_EVENT,
  skipRefreshPrefixes: ['/admins/login'],
});

export const adminApiGet = adminApiClient.get;
export const adminApiPost = adminApiClient.post;
export const adminApiPatch = adminApiClient.patch;
export const adminApiDelete = adminApiClient.delete;
