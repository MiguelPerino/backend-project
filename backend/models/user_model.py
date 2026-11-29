import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import get_connection


LOGIN_PATTERN = re.compile(r"[a-z0-9][a-z0-9_.-]{2,49}")
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
_DUMMY_HASH = generate_password_hash("unused password for timing")


def normalize_login(value):
    if isinstance(value, str):
        login = value.strip().lower()
        if LOGIN_PATTERN.fullmatch(login):
            return login
    return None


def authenticate(login, password):
    query = "SELECT id, name, login, password_hash FROM users WHERE login = %s"
    with get_connection() as connection:
        user = connection.execute(query, (login,)).fetchone()

    password_hash = user["password_hash"] if user else _DUMMY_HASH
    if check_password_hash(password_hash, password) and user:
        return {"id": user["id"], "name": user["name"], "login": user["login"]}
    return None


def find_account(user_id):
    query = "SELECT id, name, login FROM users WHERE id = %s AND login IS NOT NULL"
    with get_connection() as connection:
        return connection.execute(query, (user_id,)).fetchone()


def update_credentials(user_id, login, password):
    password_hash = generate_password_hash(password)
    query = "UPDATE users SET login = %s, password_hash = %s WHERE id = %s"
    with get_connection() as connection:
        return connection.execute(query, (login, password_hash, user_id)).rowcount == 1


def list_sellers():
    """Lista os usuários e quantos peixes cada um vende."""
    query = """
        SELECT users.id,
               users.name,
               COUNT(user_products.id) AS products_count
        FROM users
        LEFT JOIN user_products ON user_products.user_id = users.id
        GROUP BY users.id, users.name
        ORDER BY users.name
    """

    with get_connection() as connection:
        return connection.execute(query).fetchall()
