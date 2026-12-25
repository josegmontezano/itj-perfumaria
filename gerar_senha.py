"""Gera localmente o hash da senha para o cofre de variáveis da Vercel."""

import hashlib
import secrets
from getpass import getpass

if __name__ == "__main__":
    password = getpass("Nova senha administrativa (12 a 256 caracteres) > ")
    if not 12 <= len(password) <= 256 or password != getpass("Repita a senha > "):
        raise SystemExit("Confira a extensão e a confirmação da senha.")
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)
    print(salt.hex() + ":" + key.hex())
