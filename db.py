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

    if not user or user["password_hash"] != password_hash:
        return None

    user.pop("password_hash", None)
    return user

def get_categories() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT category_id, category_name FROM category ORDER BY category_name")
            return list(cur.fetchall())
    finally:
        conn.close()

def get_units() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT unit_id, unit_name, unit_symbol FROM unit ORDER BY unit_name")
            return list(cur.fetchall())
    finally:
        conn.close()

def get_products(search: str = "", category_id: int | None = None) -> list[dict]:
    sql = """
        SELECT p.product_id, p.article, p.barcode, p.product_name, p.retail_price, p.stock_qty,
               p.min_stock, p.category_id, c.category_name, p.unit_id, u.unit_symbol
          FROM product p
          JOIN category c ON c.category_id = p.category_id
          JOIN unit u ON u.unit_id = p.unit_id
         WHERE 1 = 1
    """
    params: list = []
    search_text = search.strip()
    if search_text:
        sql += " AND (p.product_name LIKE %s OR p.article LIKE %s)"
        like_value = f"%{search_text}%"
        params.extend([like_value, like_value])
    if category_id is not None:
        sql += " AND p.category_id = %s"
        params.append(category_id)
    sql += " ORDER BY p.product_name"

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return list(cur.fetchall())
    finally:
        conn.close()


def create_product(user_id: int, data: dict) -> None:
    sql = """
        INSERT INTO product
            (article, barcode, product_name, retail_price, stock_qty, min_stock, category_id, unit_id)
        VALUES
            (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    data["article"],
                    data["barcode"],
                    data["product_name"],
                    data["retail_price"],
                    data["stock_qty"],
                    data["min_stock"],
                    data["category_id"],
                    data["unit_id"],
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def update_product(user_id: int, product_id: int, data: dict) -> None:
    sql = """
        UPDATE product
           SET article = %s,
               barcode = %s,
               product_name = %s,
               retail_price = %s,
               stock_qty = %s,
               min_stock = %s,
               category_id = %s,
               unit_id = %s
         WHERE product_id = %s
    """
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    data["article"],
                    data["barcode"],
                    data["product_name"],
                    data["retail_price"],
                    data["stock_qty"],
                    data["min_stock"],
                    data["category_id"],
                    data["unit_id"],
                    product_id,
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_product(user_id: int, product_id: int) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM product WHERE product_id = %s", (product_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
