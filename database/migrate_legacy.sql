BEGIN;

-- Serializa a atualização do catálogo em volumes existentes.
LOCK TABLE products IN ACCESS EXCLUSIVE MODE;
CREATE EXTENSION IF NOT EXISTS unaccent;

ALTER TABLE products ADD COLUMN IF NOT EXISTS image VARCHAR(100);

CREATE TABLE IF NOT EXISTS users (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS user_products (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    price      DECIMAL(10, 2) NOT NULL,
    stock      INTEGER NOT NULL,
    UNIQUE (user_id, product_id)
);

DO $$
DECLARE
    legacy_seller_id INTEGER;
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'products'
          AND column_name IN ('price', 'stock')
        GROUP BY table_schema, table_name
        HAVING count(*) = 2
    ) THEN
        UPDATE products
        SET image = catalog.image
        FROM (VALUES
            ('Salmão', 'salmao.png'),
            ('Pirarara', 'pirara.png'),
            ('Tilápia', 'tilapa.png'),
            ('Piranha', 'piranha.jpeg'),
            ('Pacu', 'pacu.jpeg'),
            ('Traíra', 'traira.jpeg')
        ) AS catalog(name, image)
        WHERE products.name = catalog.name AND products.image IS NULL;

        IF EXISTS (SELECT 1 FROM products WHERE price IS NOT NULL AND stock IS NOT NULL) THEN
            SELECT id INTO legacy_seller_id
            FROM users
            WHERE name = 'Catálogo legado'
            ORDER BY id
            LIMIT 1;

            IF legacy_seller_id IS NULL THEN
                INSERT INTO users (name) VALUES ('Catálogo legado')
                RETURNING id INTO legacy_seller_id;
            END IF;

            INSERT INTO user_products (user_id, product_id, price, stock)
            SELECT legacy_seller_id, id, price, stock
            FROM products
            WHERE price IS NOT NULL AND stock IS NOT NULL
            ON CONFLICT (user_id, product_id) DO NOTHING;
        END IF;

        -- Mantém os valores originais e permite novos produtos no formato MVC.
        ALTER TABLE products
            ALTER COLUMN price DROP NOT NULL,
            ALTER COLUMN stock DROP NOT NULL;
    END IF;
END;
$$;

COMMIT;
