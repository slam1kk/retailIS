SET NAMES utf8mb4;
USE retail_db;

INSERT INTO role (role_name) VALUES
    ('Администратор'),
    ('Продавец');

INSERT INTO category (category_name, okpd2_code) VALUES
    ('Бакалея', '10.61'),
    ('Молочная продукция', '10.51'),
    ('Напитки', '11.07'),
    ('Бытовая химия', '20.41'),
    ('Канцелярия', '17.23');

INSERT INTO unit (unit_name, unit_symbol, okei_code) VALUES
    ('Штука', 'шт', '796'),
    ('Килограмм', 'кг', '166'),
    ('Литр', 'л', '112'),
    ('Упаковка', 'уп', '778');

INSERT INTO delivery_status (status_name) VALUES
    ('В обработке'),
    ('Проведена'),
    ('Отменена');

INSERT INTO payment_type (payment_name) VALUES
    ('Наличные'),
    ('Банковская карта');

INSERT INTO supplier (supplier_name, inn, phone, address) VALUES
    ('ООО «Вятский продукт»', '4345012345', '+79001002030', 'г. Киров, ул. Ленина, 15'),
    ('ИП Соколов А. В.', '434501234567', '+79002003040', 'г. Киров, ул. Московская, 42'),
    ('ООО «СеверТрейд»', '4345098765', '+79003004050', 'г. Киров, Октябрьский пр-т, 88');

INSERT INTO employee (full_name, position, phone, login, password_hash, role_id) VALUES
    ('Иванова Мария Петровна', 'Администратор', '+79001112233', 'admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', (SELECT role_id FROM role WHERE role_name = 'Администратор')),
    ('Смирнов Олег Игоревич', 'Продавец-кассир', '+79004445566', 'seller', '2a76110d06bcc4fd437337b984131cfa82db9f792e3e2340acef9f3066b264e0', (SELECT role_id FROM role WHERE role_name = 'Продавец')),
    ('Кузнецова Анна Сергеевна', 'Продавец-кассир', '+79007778899', 'kuznetsova', '2a76110d06bcc4fd437337b984131cfa82db9f792e3e2340acef9f3066b264e0', (SELECT role_id FROM role WHERE role_name = 'Продавец'));

INSERT INTO product (article, barcode, product_name, retail_price, stock_qty, min_stock, category_id, unit_id) VALUES
    ('A-1001', '4607001001001', 'Гречневая крупа 800 г', 89.90, 30.000, 10.000, (SELECT category_id FROM category WHERE category_name = 'Бакалея'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('A-1002', '4607001001002', 'Рис длиннозёрный 900 г', 94.50, 12.000, 10.000, (SELECT category_id FROM category WHERE category_name = 'Бакалея'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('A-1003', '4607001001003', 'Макароны спагетти 450 г', 62.00, 40.000, 10.000, (SELECT category_id FROM category WHERE category_name = 'Бакалея'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('A-1004', '4607001001004', 'Сахар-песок 1 кг', 78.00, 30.000, 10.000, (SELECT category_id FROM category WHERE category_name = 'Бакалея'), (SELECT unit_id FROM unit WHERE unit_symbol = 'кг')),
    ('D-3001', '4607001003001', 'Вода питьевая 1.5 л', 45.00, 50.000, 15.000, (SELECT category_id FROM category WHERE category_name = 'Напитки'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('D-3002', '4607001003002', 'Сок яблочный 1 л', 119.00, 20.000, 8.000, (SELECT category_id FROM category WHERE category_name = 'Напитки'), (SELECT unit_id FROM unit WHERE unit_symbol = 'л')),
    ('H-4002', '4607001004002', 'Порошок стиральный 3 кг', 549.00, 6.000, 8.000, (SELECT category_id FROM category WHERE category_name = 'Бытовая химия'), (SELECT unit_id FROM unit WHERE unit_symbol = 'уп')),
    ('M-2001', '4607001002001', 'Молоко 3.2% 1 л', 84.00, 25.000, 10.000, (SELECT category_id FROM category WHERE category_name = 'Молочная продукция'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('M-2002', '4607001002002', 'Кефир 1% 900 мл', 79.90, 10.000, 10.000, (SELECT category_id FROM category WHERE category_name = 'Молочная продукция'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('M-2003', '4607001002003', 'Сметана 20% 300 г', 92.00, 18.000, 8.000, (SELECT category_id FROM category WHERE category_name = 'Молочная продукция'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('S-5001', '4607001005001', 'Тетрадь 48 л. клетка', 32.00, 80.000, 20.000, (SELECT category_id FROM category WHERE category_name = 'Канцелярия'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт')),
    ('S-5002', '4607001005002', 'Ручка шариковая синяя', 18.00, 120.000, 30.000, (SELECT category_id FROM category WHERE category_name = 'Канцелярия'), (SELECT unit_id FROM unit WHERE unit_symbol = 'шт'));

SET @p_a1001 = (SELECT product_id FROM product WHERE article = 'A-1001');
SET @p_a1002 = (SELECT product_id FROM product WHERE article = 'A-1002');
SET @p_a1003 = (SELECT product_id FROM product WHERE article = 'A-1003');
SET @p_a1004 = (SELECT product_id FROM product WHERE article = 'A-1004');
SET @p_d3001 = (SELECT product_id FROM product WHERE article = 'D-3001');
SET @p_d3002 = (SELECT product_id FROM product WHERE article = 'D-3002');
SET @p_h4002 = (SELECT product_id FROM product WHERE article = 'H-4002');
SET @p_m2001 = (SELECT product_id FROM product WHERE article = 'M-2001');
SET @p_m2002 = (SELECT product_id FROM product WHERE article = 'M-2002');
SET @p_m2003 = (SELECT product_id FROM product WHERE article = 'M-2003');
SET @p_s5001 = (SELECT product_id FROM product WHERE article = 'S-5001');
SET @p_s5002 = (SELECT product_id FROM product WHERE article = 'S-5002');

INSERT INTO delivery (invoice_number, delivered_at, status_id, supplier_id, employee_id) VALUES
    ('ПН-0101', CONCAT(DATE_SUB(CURDATE(), INTERVAL 8 DAY), ' 11:00:00'), (SELECT status_id FROM delivery_status WHERE status_name = 'В обработке'), (SELECT supplier_id FROM supplier WHERE supplier_name = 'ООО «Вятский продукт»'), (SELECT employee_id FROM employee WHERE login = 'admin'));
SET @d_id = LAST_INSERT_ID();
INSERT INTO delivery_item (delivery_id, product_id, quantity, purchase_price) VALUES
    (@d_id, @p_m2001, 20.000, 61.00),
    (@d_id, @p_m2002, 12.000, 56.00),
    (@d_id, @p_a1001, 15.000, 64.00);
UPDATE delivery SET status_id = (SELECT status_id FROM delivery_status WHERE status_name = 'Проведена') WHERE delivery_id = @d_id;

INSERT INTO delivery (invoice_number, delivered_at, status_id, supplier_id, employee_id) VALUES
    ('ПН-0102', CONCAT(DATE_SUB(CURDATE(), INTERVAL 5 DAY), ' 11:00:00'), (SELECT status_id FROM delivery_status WHERE status_name = 'В обработке'), (SELECT supplier_id FROM supplier WHERE supplier_name = 'ИП Соколов А. В.'), (SELECT employee_id FROM employee WHERE login = 'admin'));
SET @d_id = LAST_INSERT_ID();
INSERT INTO delivery_item (delivery_id, product_id, quantity, purchase_price) VALUES
    (@d_id, @p_d3001, 25.000, 29.00),
    (@d_id, @p_d3002, 10.000, 84.00);
UPDATE delivery SET status_id = (SELECT status_id FROM delivery_status WHERE status_name = 'Проведена') WHERE delivery_id = @d_id;

INSERT INTO delivery (invoice_number, delivered_at, status_id, supplier_id, employee_id) VALUES
    ('ПН-0103', CONCAT(DATE_SUB(CURDATE(), INTERVAL 1 DAY), ' 11:00:00'), (SELECT status_id FROM delivery_status WHERE status_name = 'В обработке'), (SELECT supplier_id FROM supplier WHERE supplier_name = 'ООО «СеверТрейд»'), (SELECT employee_id FROM employee WHERE login = 'admin'));
SET @d_id = LAST_INSERT_ID();
INSERT INTO delivery_item (delivery_id, product_id, quantity, purchase_price) VALUES
    (@d_id, @p_a1002, 30.000, 68.00),
    (@d_id, @p_m2002, 24.000, 52.00),
    (@d_id, @p_h4002, 10.000, 410.00);

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1001', CONCAT(DATE_SUB(CURDATE(), INTERVAL 6 DAY), ' 10:15:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Наличные'), (SELECT employee_id FROM employee WHERE login = 'seller'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_m2001, 3.000, 84.00),
    (@s_id, @p_a1001, 2.000, 89.90),
    (@s_id, @p_s5001, 4.000, 32.00);

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1002', CONCAT(DATE_SUB(CURDATE(), INTERVAL 6 DAY), ' 15:20:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Банковская карта'), (SELECT employee_id FROM employee WHERE login = 'kuznetsova'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_d3001, 5.000, 45.00),
    (@s_id, @p_d3002, 2.000, 119.00);

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1003', CONCAT(DATE_SUB(CURDATE(), INTERVAL 5 DAY), ' 11:10:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Банковская карта'), (SELECT employee_id FROM employee WHERE login = 'seller'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_a1002, 3.000, 94.50),
    (@s_id, @p_a1003, 4.000, 62.00),
    (@s_id, @p_m2002, 4.000, 79.90);

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1004', CONCAT(DATE_SUB(CURDATE(), INTERVAL 4 DAY), ' 12:40:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Наличные'), (SELECT employee_id FROM employee WHERE login = 'kuznetsova'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_m2001, 4.000, 84.00),
    (@s_id, @p_m2003, 3.000, 92.00),
    (@s_id, @p_s5002, 5.000, 18.00);

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1005', CONCAT(DATE_SUB(CURDATE(), INTERVAL 3 DAY), ' 09:50:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Банковская карта'), (SELECT employee_id FROM employee WHERE login = 'seller'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_h4002, 2.000, 549.00),
    (@s_id, @p_a1004, 3.000, 78.00);

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1006', CONCAT(DATE_SUB(CURDATE(), INTERVAL 2 DAY), ' 14:15:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Наличные'), (SELECT employee_id FROM employee WHERE login = 'kuznetsova'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_d3001, 6.000, 45.00),
    (@s_id, @p_s5001, 10.000, 32.00);
UPDATE sale SET is_cancelled = 1 WHERE sale_id = @s_id;

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1007', CONCAT(DATE_SUB(CURDATE(), INTERVAL 2 DAY), ' 17:05:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Банковская карта'), (SELECT employee_id FROM employee WHERE login = 'seller'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_m2002, 8.000, 79.90),
    (@s_id, @p_m2001, 5.000, 84.00),
    (@s_id, @p_d3002, 3.000, 119.00);

INSERT INTO sale (receipt_number, sold_at, total_amount, is_cancelled, payment_type_id, employee_id) VALUES
    ('ЧК-1008', CONCAT(DATE_SUB(CURDATE(), INTERVAL 1 DAY), ' 13:30:00'), 0, 0, (SELECT payment_type_id FROM payment_type WHERE payment_name = 'Наличные'), (SELECT employee_id FROM employee WHERE login = 'admin'));
SET @s_id = LAST_INSERT_ID();
INSERT INTO sale_item (sale_id, product_id, quantity, sale_price) VALUES
    (@s_id, @p_a1001, 3.000, 89.90),
    (@s_id, @p_a1002, 2.000, 94.50),
    (@s_id, @p_m2002, 3.000, 79.90);
