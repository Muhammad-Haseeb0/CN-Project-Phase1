import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()

jwt_secret = os.environ["JWT_SECRET_KEY"]
jwt_algo = "HS256"
# doc requirement 
token_expire_mins = 30

# setting up fernet cipher for encrypting phone numbers
fernet_key = os.environ["FERNET_KEY"].encode()
cipher = Fernet(fernet_key)


# hash plain password using bcrypt
def hash_password(plain_pw: str) -> str:
    pw_bytes = plain_pw.encode("utf-8")
    hashed = bcrypt.hashpw(pw_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


# check if entered password matches stored hash
def check_password(plain_pw: str, hashed_pw: str) -> bool:
    return bcrypt.checkpw(plain_pw.encode("utf-8"), hashed_pw.encode("utf-8"))


# generate jwt token for logged in user
def create_token(user_id: int, role: str) -> str:
    expire_time = datetime.now(timezone.utc) + timedelta(minutes=token_expire_mins)
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": expire_time,
    }
    return jwt.encode(payload, jwt_secret, algorithm=jwt_algo)


# decode and verify incoming jwt token
def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, jwt_secret, algorithms=[jwt_algo])
    except jwt.PyJWTError:
        return None


# encrypt contact number before saving to db (used by Bugs.py)
def encrypt_contact(raw_number: str) -> str:
    return cipher.encrypt(raw_number.encode("utf-8")).decode("utf-8")


# decrypt contact number when showing bug report (used by Bugs.py)
def decrypt_contact(enc_number: str) -> str:
    return cipher.decrypt(enc_number.encode("utf-8")).decode("utf-8")