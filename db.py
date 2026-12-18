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
        SELECT e.employee_id,
               e.full_name,
               e.position,
               e.login,
               e.password_hash,
               e.role_id,
               r.role_name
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
            cur.execute("SELECT category_id, category_name, okpd2_code FROM category ORDER BY category_name")
            return list(cur.fetchall())
    finally:
        conn.close()

def create_category(user_id: int, name: str, okpd2_code: str | None) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO category (category_name, okpd2_code) VALUES (%s, %s)",
                (name, okpd2_code or None),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def update_category(user_id: int, category_id: int, name: str, okpd2_code: str | None) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE category SET category_name = %s, okpd2_code = %s WHERE category_id = %s",
                (name, okpd2_code or None, category_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def delete_category(user_id: int, category_id: int) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM category WHERE category_id = %s", (category_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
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

def get_roles() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT role_id, role_name FROM role ORDER BY role_name")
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

def get_suppliers() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT supplier_id, supplier_name, inn, phone, address FROM supplier ORDER BY supplier_name"
            )
            return list(cur.fetchall())
    finally:
        conn.close()

def create_supplier(user_id: int, data: dict) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO supplier (supplier_name, inn, phone, address) VALUES (%s, %s, %s, %s)",
                (data["supplier_name"], data["inn"] or None, data["phone"] or None, data["address"] or None),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def update_supplier(user_id: int, supplier_id: int, data: dict) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE supplier
                   SET supplier_name = %s,
                       inn = %s,
                       phone = %s,
                       address = %s
                 WHERE supplier_id = %s
                """,
                (
                    data["supplier_name"],
                    data["inn"] or None,
                    data["phone"] or None,
                    data["address"] or None,
                    supplier_id,
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def delete_supplier(user_id: int, supplier_id: int) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM supplier WHERE supplier_id = %s", (supplier_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_employees() -> list[dict]:
    sql = """
        SELECT e.employee_id,
               e.full_name,
               e.position,
               e.phone,
               e.login,
               e.role_id,
               r.role_name
          FROM employee e
          JOIN role r ON r.role_id = e.role_id
         ORDER BY e.full_name
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            return list(cur.fetchall())
    finally:
        conn.close()

def create_employee(user_id: int, data: dict) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO employee (full_name, position, phone, login, password_hash, role_id)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    data["full_name"],
                    data["position"],
                    data["phone"] or None,
                    data["login"],
                    hash_password(data["password"]),
                    data["role_id"],
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def update_employee(user_id: int, employee_id: int, data: dict) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            if data.get("password"):
                cur.execute(
                    """
                    UPDATE employee
                       SET full_name = %s,
                           position = %s,
                           phone = %s,
                           login = %s,
                           password_hash = %s,
                           role_id = %s
                     WHERE employee_id = %s
                    """,
                    (
                        data["full_name"],
                        data["position"],
                        data["phone"] or None,
                        data["login"],
                        hash_password(data["password"]),
                        data["role_id"],
                        employee_id,
                    ),
                )
            else:
                cur.execute(
                    """
                    UPDATE employee
                       SET full_name = %s,
                           position = %s,
                           phone = %s,
                           login = %s,
                           role_id = %s
                     WHERE employee_id = %s
                    """,
                    (
                        data["full_name"],
                        data["position"],
                        data["phone"] or None,
                        data["login"],
                        data["role_id"],
                        employee_id,
                    ),
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def delete_employee(user_id: int, employee_id: int) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM employee WHERE employee_id = %s", (employee_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_products(search: str = "", category_id: int | None = None) -> list[dict]:
    sql = """
        SELECT p.product_id,
               p.article,
               p.barcode,
               p.product_name,
               p.retail_price,
               p.stock_qty,
               p.min_stock,
               p.category_id,
               c.category_name,
               p.unit_id,
               u.unit_symbol
          FROM product p
          JOIN category c ON c.category_id = p.category_id
          JOIN unit u     ON u.unit_id     = p.unit_id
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

def get_sales(search: str = "", status: str | None = None) -> list[dict]:
    sql = """
        SELECT s.sale_id,
               s.receipt_number,
               s.sold_at,
               e.full_name AS cashier_name,
               pt.payment_name,
               s.total_amount,
               s.is_cancelled
          FROM sale s
          JOIN employee e      ON e.employee_id      = s.employee_id
          JOIN payment_type pt ON pt.payment_type_id = s.payment_type_id
         WHERE 1 = 1
    """
    params: list = []
    text = search.strip()
    if text:
        sql += " AND (s.receipt_number LIKE %s OR e.full_name LIKE %s)"
        like_val = f"%{text}%"
        params.extend([like_val, like_val])
    if status == "active":
        sql += " AND s.is_cancelled = 0"
    elif status == "cancelled":
        sql += " AND s.is_cancelled = 1"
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
        SELECT p.product_name,
               si.quantity,
               u.unit_symbol,
               si.sale_price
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

def get_deliveries() -> list[dict]:
    sql = """
        SELECT d.delivery_id,
               d.invoice_number,
               d.delivered_at,
               s.supplier_name,
               ds.status_name,
               COALESCE(SUM(ROUND(di.quantity * di.purchase_price, 2)), 0) AS total_amount
          FROM delivery d
          JOIN supplier s         ON s.supplier_id = d.supplier_id
          JOIN delivery_status ds ON ds.status_id  = d.status_id
          LEFT JOIN delivery_item di ON di.delivery_id = d.delivery_id
         GROUP BY d.delivery_id, d.invoice_number, d.delivered_at, s.supplier_name, ds.status_name
         ORDER BY d.delivered_at DESC, d.delivery_id DESC
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            return list(cur.fetchall())
    finally:
        conn.close()

def get_delivery_items(delivery_id: int) -> list[dict]:
    sql = """
        SELECT p.product_name,
               di.quantity,
               u.unit_symbol,
               di.purchase_price,
               ROUND(di.quantity * di.purchase_price, 2) AS line_sum
          FROM delivery_item di
          JOIN product p ON p.product_id = di.product_id
          JOIN unit u    ON u.unit_id    = p.unit_id
         WHERE di.delivery_id = %s
         ORDER BY p.product_name
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (delivery_id,))
            return list(cur.fetchall())
    finally:
        conn.close()

def create_delivery(user_id: int, invoice_number: str, supplier_id: int, items: list[dict]) -> None:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT status_id FROM delivery_status WHERE status_name = 'В обработке'")
            row = cur.fetchone()
            status_id = row["status_id"]

            cur.execute(
                """
                INSERT INTO delivery (invoice_number, delivered_at, status_id, supplier_id, employee_id)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (invoice_number, now_str, status_id, supplier_id, user_id),
            )
            delivery_id = cur.lastrowid

            for item in items:
                cur.execute(
                    """
                    INSERT INTO delivery_item (delivery_id, product_id, quantity, purchase_price)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (delivery_id, item["product_id"], item["quantity"], item["purchase_price"]),
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def set_delivery_status(user_id: int, delivery_id: int, status_name: str) -> None:
    conn = get_connection(user_id=user_id)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT status_id FROM delivery_status WHERE status_name = %s", (status_name,))
            row = cur.fetchone()
            cur.execute(
                "UPDATE delivery SET status_id = %s WHERE delivery_id = %s",
                (row["status_id"], delivery_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_revenue_report(date_from: str, date_to: str) -> list[dict]:
    sql = """
        SELECT DATE(sold_at) AS sale_date,
               COUNT(*) AS receipts_count,
               SUM(total_amount) AS revenue,
               ROUND(AVG(total_amount), 2) AS avg_receipt
          FROM sale
         WHERE is_cancelled = 0
           AND DATE(sold_at) BETWEEN %s AND %s
         GROUP BY DATE(sold_at)
         ORDER BY sale_date
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("START TRANSACTION READ ONLY")
            cur.execute(sql, (date_from, date_to))
            rows = list(cur.fetchall())
            conn.rollback()
            return rows
    finally:
        conn.close()

def get_top_products_report(date_from: str, date_to: str) -> list[dict]:
    sql = """
        SELECT p.article,
               p.product_name,
               SUM(si.quantity) AS sold_qty,
               u.unit_symbol,
               SUM(ROUND(si.quantity * si.sale_price, 2)) AS revenue
          FROM sale_item si
          JOIN sale s ON s.sale_id = si.sale_id AND s.is_cancelled = 0
          JOIN product p ON p.product_id = si.product_id
          JOIN unit u ON u.unit_id = p.unit_id
         WHERE DATE(s.sold_at) BETWEEN %s AND %s
         GROUP BY p.product_id, p.article, p.product_name, u.unit_symbol
         ORDER BY sold_qty DESC, revenue DESC
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("START TRANSACTION READ ONLY")
            cur.execute(sql, (date_from, date_to))
            rows = list(cur.fetchall())
            conn.rollback()
            return rows
    finally:
        conn.close()

def get_deficit_report() -> list[dict]:
    sql = """
        SELECT article,
               product_name,
               category_name,
               stock_qty,
               min_stock,
               unit_symbol
          FROM v_deficit_products
         ORDER BY stock_qty ASC, product_name
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("START TRANSACTION READ ONLY")
            cur.execute(sql)
            rows = list(cur.fetchall())
            conn.rollback()
            return rows
    finally:
        conn.close()
