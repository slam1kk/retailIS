SET NAMES utf8mb4;

DROP DATABASE IF EXISTS retail_db;
CREATE DATABASE retail_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE retail_db;

CREATE TABLE role (
    role_id    INT         NOT NULL AUTO_INCREMENT,
    role_name  VARCHAR(30) NOT NULL,
    CONSTRAINT pk_role      PRIMARY KEY (role_id),
    CONSTRAINT uq_role_name UNIQUE (role_name)
) ENGINE = InnoDB;

CREATE TABLE category (
    category_id    INT          NOT NULL AUTO_INCREMENT,
    category_name  VARCHAR(100) NOT NULL,
    okpd2_code     VARCHAR(12)  NULL,
    CONSTRAINT pk_category      PRIMARY KEY (category_id),
    CONSTRAINT uq_category_name UNIQUE (category_name)
) ENGINE = InnoDB;

CREATE TABLE unit (
    unit_id      INT         NOT NULL AUTO_INCREMENT,
    unit_name    VARCHAR(50) NOT NULL,
    unit_symbol  VARCHAR(10) NOT NULL,
    okei_code    VARCHAR(4)  NULL,
    CONSTRAINT pk_unit       PRIMARY KEY (unit_id),
    CONSTRAINT uq_unit_name  UNIQUE (unit_name),
    CONSTRAINT uq_unit_okei  UNIQUE (okei_code)
) ENGINE = InnoDB;

CREATE TABLE delivery_status (
    status_id    INT         NOT NULL AUTO_INCREMENT,
    status_name  VARCHAR(30) NOT NULL,
    CONSTRAINT pk_delivery_status      PRIMARY KEY (status_id),
    CONSTRAINT uq_delivery_status_name UNIQUE (status_name)
) ENGINE = InnoDB;

CREATE TABLE payment_type (
    payment_type_id  INT         NOT NULL AUTO_INCREMENT,
    payment_name     VARCHAR(30) NOT NULL,
    CONSTRAINT pk_payment_type      PRIMARY KEY (payment_type_id),
    CONSTRAINT uq_payment_type_name UNIQUE (payment_name)
) ENGINE = InnoDB;

CREATE TABLE supplier (
    supplier_id    INT          NOT NULL AUTO_INCREMENT,
    supplier_name  VARCHAR(150) NOT NULL,
    inn            VARCHAR(12)  NULL,
    phone          VARCHAR(20)  NULL,
    address        VARCHAR(255) NULL,
    CONSTRAINT pk_supplier     PRIMARY KEY (supplier_id),
    CONSTRAINT uq_supplier_inn UNIQUE (inn),
    CONSTRAINT ck_supplier_inn CHECK (inn IS NULL OR inn REGEXP '^[0-9]{10}([0-9]{2})?$')
) ENGINE = InnoDB;

CREATE TABLE employee (
    employee_id    INT          NOT NULL AUTO_INCREMENT,
    full_name      VARCHAR(100) NOT NULL,
    position       VARCHAR(50)  NOT NULL,
    phone          VARCHAR(20)  NULL,
    login          VARCHAR(50)  NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    role_id        INT          NOT NULL,
    CONSTRAINT pk_employee       PRIMARY KEY (employee_id),
    CONSTRAINT uq_employee_login UNIQUE (login),
    CONSTRAINT fk_employee_role  FOREIGN KEY (role_id)
        REFERENCES role (role_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

CREATE TABLE product (
    product_id    INT           NOT NULL AUTO_INCREMENT,
    article       VARCHAR(30)   NOT NULL,
    barcode       CHAR(13)      NOT NULL,
    product_name  VARCHAR(150)  NOT NULL,
    retail_price  DECIMAL(10,2) NOT NULL,
    stock_qty     DECIMAL(10,3) NOT NULL DEFAULT 0,
    min_stock     DECIMAL(10,3) NOT NULL DEFAULT 0,
    category_id   INT           NOT NULL,
    unit_id       INT           NOT NULL,
    CONSTRAINT pk_product          PRIMARY KEY (product_id),
    CONSTRAINT uq_product_article  UNIQUE (article),
    CONSTRAINT uq_product_barcode  UNIQUE (barcode),
    CONSTRAINT ck_product_barcode  CHECK (barcode REGEXP '^[0-9]{13}$'),
    CONSTRAINT ck_product_price    CHECK (retail_price >= 0),
    CONSTRAINT ck_product_stock    CHECK (stock_qty >= 0),
    CONSTRAINT ck_product_min      CHECK (min_stock >= 0),
    CONSTRAINT fk_product_category FOREIGN KEY (category_id)
        REFERENCES category (category_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_product_unit     FOREIGN KEY (unit_id)
        REFERENCES unit (unit_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

CREATE INDEX idx_product_name     ON product (product_name);
CREATE INDEX idx_product_category ON product (category_id);

CREATE TABLE delivery (
    delivery_id     INT         NOT NULL AUTO_INCREMENT,
    invoice_number  VARCHAR(30) NOT NULL,
    delivered_at    DATETIME    NOT NULL,
    status_id       INT         NOT NULL,
    supplier_id     INT         NOT NULL,
    employee_id     INT         NOT NULL,
    CONSTRAINT pk_delivery          PRIMARY KEY (delivery_id),
    CONSTRAINT uq_delivery_invoice  UNIQUE (invoice_number),
    CONSTRAINT fk_delivery_status   FOREIGN KEY (status_id)
        REFERENCES delivery_status (status_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_delivery_supplier FOREIGN KEY (supplier_id)
        REFERENCES supplier (supplier_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_delivery_employee FOREIGN KEY (employee_id)
        REFERENCES employee (employee_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

CREATE INDEX idx_delivery_date ON delivery (delivered_at);

CREATE TABLE delivery_item (
    delivery_id     INT           NOT NULL,
    product_id      INT           NOT NULL,
    quantity        DECIMAL(10,3) NOT NULL,
    purchase_price  DECIMAL(10,2) NOT NULL,
    CONSTRAINT pk_delivery_item     PRIMARY KEY (delivery_id, product_id),
    CONSTRAINT ck_delivery_item_qty CHECK (quantity > 0),
    CONSTRAINT ck_delivery_item_prc CHECK (purchase_price >= 0),
    CONSTRAINT fk_ditem_delivery    FOREIGN KEY (delivery_id)
        REFERENCES delivery (delivery_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_ditem_product     FOREIGN KEY (product_id)
        REFERENCES product (product_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

CREATE TABLE sale (
    sale_id          INT           NOT NULL AUTO_INCREMENT,
    receipt_number   VARCHAR(30)   NOT NULL,
    sold_at          DATETIME      NOT NULL,
    total_amount     DECIMAL(12,2) NOT NULL DEFAULT 0,
    is_cancelled     TINYINT(1)    NOT NULL DEFAULT 0,
    payment_type_id  INT           NOT NULL,
    employee_id      INT           NOT NULL,
    CONSTRAINT pk_sale           PRIMARY KEY (sale_id),
    CONSTRAINT uq_sale_receipt   UNIQUE (receipt_number),
    CONSTRAINT ck_sale_total     CHECK (total_amount >= 0),
    CONSTRAINT ck_sale_cancelled CHECK (is_cancelled IN (0, 1)),
    CONSTRAINT fk_sale_payment   FOREIGN KEY (payment_type_id)
        REFERENCES payment_type (payment_type_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_sale_employee  FOREIGN KEY (employee_id)
        REFERENCES employee (employee_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

CREATE INDEX idx_sale_date ON sale (sold_at);

CREATE TABLE sale_item (
    sale_id     INT           NOT NULL,
    product_id  INT           NOT NULL,
    quantity    DECIMAL(10,3) NOT NULL,
    sale_price  DECIMAL(10,2) NOT NULL,
    CONSTRAINT pk_sale_item      PRIMARY KEY (sale_id, product_id),
    CONSTRAINT ck_sale_item_qty  CHECK (quantity > 0),
    CONSTRAINT ck_sale_item_prc  CHECK (sale_price >= 0),
    CONSTRAINT fk_sitem_sale     FOREIGN KEY (sale_id)
        REFERENCES sale (sale_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_sitem_product  FOREIGN KEY (product_id)
        REFERENCES product (product_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

DELIMITER $$

CREATE FUNCTION fn_is_seller()
RETURNS TINYINT(1)
NOT DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_cnt INT DEFAULT 0;
    IF @app_user_id IS NULL THEN
        RETURN 0;
    END IF;
    SELECT COUNT(*) INTO v_cnt
      FROM employee e
      JOIN role r ON r.role_id = e.role_id
     WHERE e.employee_id = @app_user_id
       AND r.role_name = 'Продавец';
    RETURN v_cnt > 0;
END$$

CREATE PROCEDURE sp_deny_seller()
BEGIN
    IF fn_is_seller() THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Операция запрещена для роли «Продавец»';
    END IF;
END$$

DELIMITER ;

CREATE TRIGGER trg_employee_bi  BEFORE INSERT ON employee        FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_employee_bu  BEFORE UPDATE ON employee        FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_employee_bd  BEFORE DELETE ON employee        FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_role_bi      BEFORE INSERT ON role            FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_role_bu      BEFORE UPDATE ON role            FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_role_bd      BEFORE DELETE ON role            FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_supplier_bi  BEFORE INSERT ON supplier        FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_supplier_bu  BEFORE UPDATE ON supplier        FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_supplier_bd  BEFORE DELETE ON supplier        FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_category_bi  BEFORE INSERT ON category        FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_category_bu  BEFORE UPDATE ON category        FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_category_bd  BEFORE DELETE ON category        FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_unit_bi      BEFORE INSERT ON unit            FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_unit_bu      BEFORE UPDATE ON unit            FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_unit_bd      BEFORE DELETE ON unit            FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_dstatus_bi   BEFORE INSERT ON delivery_status FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_dstatus_bu   BEFORE UPDATE ON delivery_status FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_dstatus_bd   BEFORE DELETE ON delivery_status FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_ptype_bi     BEFORE INSERT ON payment_type    FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_ptype_bu     BEFORE UPDATE ON payment_type    FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_ptype_bd     BEFORE DELETE ON payment_type    FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_delivery_bi  BEFORE INSERT ON delivery        FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_delivery_bd  BEFORE DELETE ON delivery        FOR EACH ROW CALL sp_deny_seller();

CREATE TRIGGER trg_product_bi   BEFORE INSERT ON product         FOR EACH ROW CALL sp_deny_seller();
CREATE TRIGGER trg_product_bd   BEFORE DELETE ON product         FOR EACH ROW CALL sp_deny_seller();

DELIMITER $$

CREATE TRIGGER trg_delivery_bu
BEFORE UPDATE ON delivery
FOR EACH ROW
BEGIN
    CALL sp_deny_seller();
END$$

CREATE TRIGGER trg_product_bu
BEFORE UPDATE ON product
FOR EACH ROW
BEGIN
    IF fn_is_seller() AND NOT (
           NEW.article      <=> OLD.article
       AND NEW.barcode      <=> OLD.barcode
       AND NEW.product_name <=> OLD.product_name
       AND NEW.retail_price <=> OLD.retail_price
       AND NEW.min_stock    <=> OLD.min_stock
       AND NEW.category_id  <=> OLD.category_id
       AND NEW.unit_id      <=> OLD.unit_id) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Изменение карточки товара запрещено для роли «Продавец»';
    END IF;
END$$

CREATE TRIGGER trg_ditem_bi
BEFORE INSERT ON delivery_item
FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(30);
    CALL sp_deny_seller();
    SELECT s.status_name INTO v_status
      FROM delivery d JOIN delivery_status s ON s.status_id = d.status_id
     WHERE d.delivery_id = NEW.delivery_id;
    IF v_status = 'Проведена' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Накладная проведена: изменение состава запрещено';
    END IF;
END$$

CREATE TRIGGER trg_ditem_bu
BEFORE UPDATE ON delivery_item
FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(30);
    CALL sp_deny_seller();
    SELECT s.status_name INTO v_status
      FROM delivery d JOIN delivery_status s ON s.status_id = d.status_id
     WHERE d.delivery_id = OLD.delivery_id;
    IF v_status = 'Проведена' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Накладная проведена: изменение состава запрещено';
    END IF;
END$$

CREATE TRIGGER trg_ditem_bd
BEFORE DELETE ON delivery_item
FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(30);
    CALL sp_deny_seller();
    SELECT s.status_name INTO v_status
      FROM delivery d JOIN delivery_status s ON s.status_id = d.status_id
     WHERE d.delivery_id = OLD.delivery_id;
    IF v_status = 'Проведена' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Накладная проведена: изменение состава запрещено';
    END IF;
END$$

CREATE TRIGGER trg_delivery_au
AFTER UPDATE ON delivery
FOR EACH ROW
BEGIN
    DECLARE v_old VARCHAR(30);
    DECLARE v_new VARCHAR(30);
    IF OLD.status_id <> NEW.status_id THEN
        SELECT status_name INTO v_old FROM delivery_status WHERE status_id = OLD.status_id;
        SELECT status_name INTO v_new FROM delivery_status WHERE status_id = NEW.status_id;
        IF v_new = 'Проведена' AND v_old <> 'Проведена' THEN
            UPDATE product p
              JOIN delivery_item di ON di.product_id = p.product_id
               SET p.stock_qty = p.stock_qty + di.quantity
             WHERE di.delivery_id = NEW.delivery_id;
        ELSEIF v_old = 'Проведена' AND v_new <> 'Проведена' THEN
            UPDATE product p
              JOIN delivery_item di ON di.product_id = p.product_id
               SET p.stock_qty = p.stock_qty - di.quantity
             WHERE di.delivery_id = NEW.delivery_id;
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_sitem_bi
BEFORE INSERT ON sale_item
FOR EACH ROW
BEGIN
    DECLARE v_cancelled TINYINT(1);
    DECLARE v_stock     DECIMAL(10,3);

    SELECT is_cancelled INTO v_cancelled FROM sale WHERE sale_id = NEW.sale_id;
    IF v_cancelled = 1 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Чек отменён: добавление позиций запрещено';
    END IF;

    SELECT stock_qty INTO v_stock FROM product WHERE product_id = NEW.product_id FOR UPDATE;
    IF v_stock < NEW.quantity THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Недостаточно товара на складе';
    END IF;
END$$

CREATE TRIGGER trg_sitem_ai
AFTER INSERT ON sale_item
FOR EACH ROW
BEGIN
    UPDATE product
       SET stock_qty = stock_qty - NEW.quantity
     WHERE product_id = NEW.product_id;

    UPDATE sale
       SET total_amount = total_amount + ROUND(NEW.quantity * NEW.sale_price, 2)
     WHERE sale_id = NEW.sale_id;
END$$

CREATE TRIGGER trg_sitem_bu
BEFORE UPDATE ON sale_item
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Состав чека изменять нельзя: отмените чек и оформите новый';
END$$

CREATE TRIGGER trg_sitem_bd
BEFORE DELETE ON sale_item
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Состав чека изменять нельзя: отмените чек и оформите новый';
END$$

CREATE TRIGGER trg_sale_bu
BEFORE UPDATE ON sale
FOR EACH ROW
BEGIN
    IF OLD.is_cancelled <> NEW.is_cancelled THEN
        CALL sp_deny_seller();
        IF OLD.is_cancelled = 1 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Отменённый чек восстановить нельзя';
        END IF;
        UPDATE product p
          JOIN sale_item si ON si.product_id = p.product_id
           SET p.stock_qty = p.stock_qty + si.quantity
         WHERE si.sale_id = OLD.sale_id;
    END IF;
END$$

DELIMITER ;

CREATE VIEW v_deficit_products AS
SELECT p.product_id,
       p.article,
       p.product_name,
       c.category_name,
       p.stock_qty,
       p.min_stock,
       u.unit_symbol
  FROM product p
  JOIN category c ON c.category_id = p.category_id
  JOIN unit u     ON u.unit_id     = p.unit_id
 WHERE p.stock_qty <= p.min_stock;

CREATE VIEW v_daily_revenue AS
SELECT DATE(sold_at)  AS sale_date,
       COUNT(*)       AS receipts_count,
       SUM(total_amount) AS revenue
  FROM sale
 WHERE is_cancelled = 0
 GROUP BY DATE(sold_at);

CREATE VIEW v_top_products AS
SELECT p.product_id,
       p.product_name,
       SUM(si.quantity)                          AS sold_qty,
       SUM(ROUND(si.quantity * si.sale_price, 2)) AS revenue
  FROM sale_item si
  JOIN sale s    ON s.sale_id    = si.sale_id AND s.is_cancelled = 0
  JOIN product p ON p.product_id = si.product_id
 GROUP BY p.product_id, p.product_name;
