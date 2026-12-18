import os

DB_HOST = os.getenv("RETAIL_DB_HOST", "localhost")
DB_PORT = int(os.getenv("RETAIL_DB_PORT", "3306"))
DB_USER = os.getenv("RETAIL_DB_USER", "root")
DB_PASSWORD = os.getenv("RETAIL_DB_PASSWORD", "root")
DB_NAME = os.getenv("RETAIL_DB_NAME", "retail_db")

APP_TITLE = "ИС учета товаров в розничной торговле"
