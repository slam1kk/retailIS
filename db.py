import hashlib
import pymysql
from pymysql.cursors import DictCursor
import config

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def get_connection(user_id: int | None = None):
    conn = pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )
    if user_id is not None:
        with conn.cursor() as cur:
            cur.execute("SET @app_user_id = %s", (user_id,))
    return conn

def authenticate(login: str, password: str) -> dict | None:
    password_hash = hash_password(password)
    sql = """
        SELECT e.employee_id, e.full_name, e.position, e.login,
               e.password_hash, e.role_id, r.role_name
          FROM employee e
          JOIN role r ON r.role_id = e.role_id
         WHERE e.login = %s
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (login.strip(),))
            user = cur.fetchone()
    finally:
        conn.close()

    if not user:
        return None
    if user["password_hash"] != password_hash:
        return None

    user.pop("password_hash", None)
    return user

def get_products_count(user_id: int) -> int:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM product")
            row = cur.fetchone()
            return int(row["cnt"]) if row else 0
    finally:
        conn.close()
