SET NAMES utf8mb4;
USE retail_db;

INSERT INTO role (role_name) VALUES
    ('Администратор'),
    ('Продавец');

INSERT INTO category (category_name, okpd2_code) VALUES
    ('Молочная продукция', '10.51'),
    ('Хлебобулочные изделия', '10.71'),
    ('Напитки', '11.07');

INSERT INTO unit (unit_name, unit_symbol, okei_code) VALUES
    ('Штука', 'шт', '796'),
    ('Килограмм', 'кг', '166'),
    ('Литр', 'л', '112');

INSERT INTO delivery_status (status_name) VALUES
    ('В обработке'),
    ('Проведена'),
    ('Отменена');

INSERT INTO payment_type (payment_name) VALUES
    ('Наличные'),
    ('Банковская карта');

INSERT INTO employee (full_name, position, phone, login, password_hash, role_id) VALUES
    ('Покидкин Егор Сергеевич', 'Администратор магазина', '+79000000001', 'admin',
     '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
     (SELECT role_id FROM role WHERE role_name = 'Администратор')),
    ('Иванова Анна Петровна', 'Продавец-кассир', '+79000000002', 'seller',
     '2a76110d06bcc4fd437337b984131cfa82db9f792e3e2340acef9f3066b264e0',
     (SELECT role_id FROM role WHERE role_name = 'Продавец'));

INSERT INTO product (article, barcode, product_name, retail_price, stock_qty, min_stock, category_id, unit_id) VALUES
    ('MLK-001', '4607001234567', 'Молоко 3.2% 1 л', 89.90, 25.000, 10.000,
     (SELECT category_id FROM category WHERE category_name = 'Молочная продукция'),
     (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('BRD-001', '4607001234568', 'Батон нарезной 400 г', 48.50, 8.000, 10.000,
     (SELECT category_id FROM category WHERE category_name = 'Хлебобулочные изделия'),
     (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('DRK-001', '4607001234569', 'Вода минеральная 1.5 л', 55.00, 40.000, 12.000,
     (SELECT category_id FROM category WHERE category_name = 'Напитки'),
     (SELECT unit_id FROM unit WHERE unit_symbol = 'шт'));
