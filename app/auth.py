import secrets
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.config import API_PASSWORD, API_USER

basic = HTTPBasic(realm="s-miras")


def require_login(credentials: Annotated[HTTPBasicCredentials, Depends(basic)]) -> str:
    user_ok = secrets.compare_digest(credentials.username.encode(), API_USER.encode())
    password_ok = secrets.compare_digest(
        credentials.password.encode(), API_PASSWORD.encode()
    )
    if not (API_PASSWORD and user_ok and password_ok):
        raise basic.make_not_authenticated_error()
    return credentials.username
