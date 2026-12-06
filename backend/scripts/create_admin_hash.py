"""Print an Argon2 password hash for ADMIN_PASSWORD_HASH in the local .env."""

from getpass import getpass

from pwdlib import PasswordHash


def main() -> None:
    first = getpass("New admin password: ")
    second = getpass("Confirm password: ")
    if not first or first != second:
        raise SystemExit("Passwords were empty or did not match.")
    print(PasswordHash.recommended().hash(first))


if __name__ == "__main__":
    main()
