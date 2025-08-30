import os
from datetime import timedelta

from cryptography.hazmat.primitives import serialization
from fastapi_jwt import (JwtAccessBearer,
                         JwtRefreshBearer)

from main.config import ALGORITHM

private_path = os.path.join(os.path.dirname(__file__), 'private_key.pem')
public_path = os.path.join(os.path.dirname(__file__), 'public_key.pem')

with open(private_path, "rb") as file:
    private_key = serialization.load_pem_private_key(file.read(), password=None,)
    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    ).decode('utf-8')

with open(public_path, "rb") as file:
    public_key = serialization.load_pem_public_key(file.read())
    public_key_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode('utf-8')


access_security = JwtAccessBearer(secret_key=private_key_pem,
                                  algorithm=ALGORITHM,
                                  auto_error=True,
                                  access_expires_delta=timedelta(days=7))

refresh_security = JwtRefreshBearer(secret_key=private_key_pem,
                                    algorithm=ALGORITHM,
                                    auto_error=True,
                                    refresh_expires_delta=timedelta(days=30))
