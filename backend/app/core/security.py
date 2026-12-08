from pwdlib import PasswordHash


# Initialize the recommended password hashing algorithm.
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Hash a plaintext password using Argon2.

    Returns:
        str: Secure password hash.
    """
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Verify a plaintext password against its stored hash.

    Returns:
        bool: True if the password matches, otherwise False.
    """
    return password_hash.verify(
        plain_password,
        hashed_password
    )