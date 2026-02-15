from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from uuid import uuid4


class TestPasswordHashing:
    def test_hash_password_returns_hash(self):
        password = "SecurePass123!"
        hashed = hash_password(password)
        assert hashed != password
        assert hashed.startswith("$2b$")

    def test_verify_password_correct(self):
        password = "SecurePass123!"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        hashed = hash_password("SecurePass123!")
        assert verify_password("WrongPassword", hashed) is False

    def test_different_passwords_different_hashes(self):
        hash1 = hash_password("Password1!")
        hash2 = hash_password("Password2!")
        assert hash1 != hash2


class TestJWT:
    def test_create_and_decode_token(self):
        user_id = uuid4()
        token = create_access_token(user_id)
        payload = decode_access_token(token)
        assert payload["sub"] == str(user_id)
        assert payload["type"] == "access"

    def test_decode_invalid_token(self):
        from jose import JWTError
        import pytest

        with pytest.raises(JWTError):
            decode_access_token("invalid.token.here")

    def test_token_contains_expiry(self):
        user_id = uuid4()
        token = create_access_token(user_id)
        payload = decode_access_token(token)
        assert "exp" in payload
