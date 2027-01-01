from fastapi import HTTPException


def extract_result_token(authorization: str | None, x_result_token: str | None) -> str:
    if x_result_token and x_result_token.strip():
        return x_result_token.strip()
    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer" and value.strip():
            return value.strip()
    raise HTTPException(status_code=401, detail="Result upload token is required")
