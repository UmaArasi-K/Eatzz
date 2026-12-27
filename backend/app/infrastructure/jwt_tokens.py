from datetime import UTC, datetime, timedelta

import jwt

ALGORITHM = "HS256"


class JwtTokenService:
    def __init__(self, secret: str, ttl_minutes: int) -> None:
        self._secret = secret
        self._ttl = timedelta(minutes=ttl_minutes)

    def issue(self, user_id: str) -> str:
        issued_at = datetime.now(UTC)
        claims = {"sub": user_id, "iat": issued_at, "exp": issued_at + self._ttl}
        return jwt.encode(claims, self._secret, algorithm=ALGORITHM)

    def user_id_from(self, token: str) -> str | None:
        try:
            claims = jwt.decode(
                token, self._secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]}
            )
        except jwt.InvalidTokenError:
            return None
        return str(claims["sub"])
