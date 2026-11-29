BEGIN;

CREATE EXTENSION IF NOT EXISTS unaccent;

CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    login         VARCHAR(50) UNIQUE,
    password_hash TEXT,
    CONSTRAINT users_credentials_pair CHECK ((login IS NULL) = (password_hash IS NULL))
);

CREATE TABLE products (
    id  SERIAL PRIMARY KEY,
    name    VARCHAR(100) NOT NULL,
    description TEXT,
    image   VARCHAR(100)
);

-- USER_PRODUCTS (quem vende o quê)

CREATE TABLE user_products (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    price      DECIMAL(10, 2) NOT NULL,
    stock      INTEGER NOT NULL,
    UNIQUE (user_id, product_id)
);

INSERT INTO users (name)
VALUES
    ('João Pedro'),
    ('Maria'),
    ('Miguel'),
    ('Cleitin');

INSERT INTO products (name, description, image)
VALUES
    ('Salmão',   'Filé de salmão fresco, vindo diretamente dos alpes chilenos.',                                       'salmao.png'),
    ('Pirarara', 'Pirarara fresca, de carne saborosa e ótima para assados.',                                           'pirara.png'),
    ('Tilápia',  'Filé de tilápia fresco, pode comprar o tanto que quiser que tem de sobra, esse ai nasce de monte.', 'tilapa.png'),
    ('Piranha',  'Peixe piranha fresco',                                                                               'piranha.jpeg'),
    ('Pacu',     'Peixe pacu fresco',                                                                                  'pacu.jpeg'),
    ('Traíra',   'Peixe traíra fresco',                                                                                'traira.jpeg');

INSERT INTO user_products (user_id, product_id, price, stock)
SELECT users.id, products.id, offers.price, offers.stock
FROM (VALUES
    ('João Pedro', 'Salmão',   59.90, 10),
    ('João Pedro', 'Tilápia',  29.90, 15),
    ('João Pedro', 'Pacu',     45.00, 10),
    ('Maria',      'Salmão',   62.00,  6),
    ('Maria',      'Pirarara', 34.90,  8),
    ('Maria',      'Traíra',   40.00,  8),
    ('Miguel',     'Tilápia',  27.50, 20),
    ('Miguel',     'Piranha',  35.00, 12),
    ('Miguel',     'Pacu',     47.00,  7),
    ('Cleitin',    'Pirarara', 36.00,  5),
    ('Cleitin',    'Piranha',  33.00,  9),
    ('Cleitin',    'Traíra',   41.50,  4)
) AS offers(seller, product, price, stock)
JOIN users ON users.name = offers.seller
JOIN products ON products.name = offers.product;

COMMIT;
