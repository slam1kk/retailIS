import hashlib
from datetime import datetime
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

def get_payment_types() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT payment_type_id, payment_name FROM payment_type ORDER BY payment_type_id")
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
        sql += " AND (p.product_name LIKE %s OR p.article LIKE %s OR p.barcode = %s)"
        like_value = f"%{search_text}%"
        params.extend([like_value, like_value, search_text])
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

def find_product_for_sale(query: str) -> dict | None:
    text = query.strip()
    if not text:
        return None
    sql_exact = """
        SELECT p.product_id, p.article, p.barcode, p.product_name,
               p.retail_price, p.stock_qty, u.unit_symbol
          FROM product p
          JOIN unit u ON u.unit_id = p.unit_id
         WHERE p.barcode = %s OR LOWER(p.article) = LOWER(%s)
         LIMIT 1
    """
    sql_like = """
        SELECT p.product_id, p.article, p.barcode, p.product_name,
               p.retail_price, p.stock_qty, u.unit_symbol
          FROM product p
          JOIN unit u ON u.unit_id = p.unit_id
         WHERE p.product_name LIKE %s OR p.article LIKE %s
         ORDER BY p.product_name
         LIMIT 1
    """

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql_exact, (text, text))
            row = cur.fetchone()
            if row:
                return row
            like_val = f"%{text}%"
            cur.execute(sql_like, (like_val, like_val))
            return cur.fetchone()
        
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

def create_sale(user_id: int, payment_type_id: int, items: list[dict]) -> str:
    receipt_number = f"ЧК-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id)
                VALUES (%s, %s, 0, 0, %s, %s)
                """,
                (receipt_number, now_str, payment_type_id, user_id),
            )
            sale_id = cur.lastrowid
            for item in items:
                cur.execute(
                    """
                    INSERT INTO sale_item (sale_id, product_id, quantity, sale_price)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (sale_id, item["product_id"], item["quantity"], item["retail_price"]),
                )
        conn.commit()
        return receipt_number
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_sales(search: str = "") -> list[dict]:
    sql = """
        SELECT s.sale_id, s.receipt_number, s.sold_at, e.full_name AS cashier_name,
               pt.payment_name, s.total_amount, s.is_cancelled
          FROM sale s
          JOIN employee e ON e.employee_id = s.employee_id
          JOIN payment_type pt ON pt.payment_type_id = s.payment_type_id
         WHERE 1 = 1
    """
    params: list = []
    text = search.strip()
    if text:
        sql += " AND (s.receipt_number LIKE %s OR e.full_name LIKE %s)"
        like_val = f"%{text}%"
        params.extend([like_val, like_val])
    sql += " ORDER BY s.sold_at DESC, s.sale_id DESC"
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return list(cur.fetchall())
    finally:
        conn.close()
def get_sale_items(sale_id: int) -> list[dict]:
    sql = """
        SELECT p.product_name, si.quantity, u.unit_symbol, si.sale_price
          FROM sale_item si
          JOIN product p ON p.product_id = si.product_id
          JOIN unit u    ON u.unit_id    = p.unit_id
         WHERE si.sale_id = %s
         ORDER BY p.product_name
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (sale_id,))
            return list(cur.fetchall())
    finally:
        conn.close()
def cancel_sale(user_id: int, sale_id: int) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE sale SET is_cancelled = 1 WHERE sale_id = %s", (sale_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
