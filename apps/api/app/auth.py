from dataclasses import dataclass
from fastapi import Header, HTTPException, status
import jwt

from app.config import settings


@dataclass(frozen=True)
class AuthContext:
    user_id: str


def authenticate(authorization: str | None = Header(default=None)) -> AuthContext:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")

    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") == "ES256":
            signing_key = jwt.PyJWKClient(
                f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
            ).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["ES256"],
                audience="authenticated",
            )
        else:
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
            )
        user_id = payload.get("sub")
        if not isinstance(user_id, str) or not user_id:
            raise ValueError("missing subject")
        return AuthContext(user_id=user_id)
    except (jwt.PyJWTError, jwt.PyJWKClientError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
