USER_ACCESS_COOKIE = "donaraid_access"
USER_REFRESH_COOKIE = "donaraid_refresh"
ADMIN_ACCESS_COOKIE = "donaraid_admin_access"
ADMIN_REFRESH_COOKIE = "donaraid_admin_refresh"
CSRF_COOKIE = "donaraid_csrf"
OAUTH_STATE_COOKIE = "donaraid_oauth_state"

AUTH_COOKIE_NAMES = (
    USER_ACCESS_COOKIE,
    USER_REFRESH_COOKIE,
    ADMIN_ACCESS_COOKIE,
    ADMIN_REFRESH_COOKIE,
)

API_COOKIE_PATH = "/api/v1"
USER_REFRESH_PATH = "/api/v1/users/auth"
ADMIN_REFRESH_PATH = "/api/v1/admins"
OAUTH_STATE_PATH = "/api/v1/users/auth"
OAUTH_STATE_MAX_AGE = 600

DEFAULT_CSRF_MAX_AGE = 7 * 24 * 60 * 60

CSRF_HEADER_NAME = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
DEFAULT_EXEMPT_PATHS = frozenset(
    {
        "/api/v1/admins/login",
        "/api/v1/users/auth/telegram",
        "/api/v1/users/auth/google",
    }
)

DEFAULT_ENDPOINT_RATE_LIMITS: dict[str, tuple[int, int]] = {
    "/api/v1/admins/login": (5, 60),
    "/api/v1/admins/refresh": (20, 60),
    "/api/v1/admins/logout": (30, 60),
    "/api/v1/admins/change-password": (5, 300),
    "/api/v1/users/auth/telegram": (10, 60),
    "/api/v1/users/auth/google": (10, 60),
    "/api/v1/users/auth/refresh": (30, 60),
    "/api/v1/users/auth/logout": (30, 60),
    "/api/v1/users/auth/google/start": (30, 60),
    "/api/v1/users/auth/google/callback": (30, 60),
    "/api/v1/users/auth/telegram/start": (30, 60),
    "/api/v1/users/auth/telegram/callback": (30, 60),
    "/api/v1/users/me/link/telegram": (10, 60),
    "/api/v1/users/me/link/google": (10, 60),
    "/api/v1/users/me/payments/stars": (10, 60),
    "/api/v1/users/me/generations/character": (10, 60),
    "/api/v1/users/me/generations": (20, 60),
    "/api/v1/live/extension/pair": (30, 60),
}
