"""Run locally from webapp to provision the first account on a fresh database."""
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from .accounts import Credentials, provision_first_admin


def main():
    username = input('Administrator username: ').strip()
    password = getpass('Administrator password (10–128 characters): ')
    if password != getpass('Confirm password: '):
        raise SystemExit('Passwords do not match.')
    try:
        credentials = Credentials(username=username, password=password)
        provision_first_admin(credentials)
    except ValidationError:
        raise SystemExit('Use a valid username and a password of 10–128 characters.') from None
    except HTTPException as error:
        raise SystemExit(error.detail['message']) from None
    print('Administrator account created. Sign in at /login.')


if __name__ == '__main__':
    main()
