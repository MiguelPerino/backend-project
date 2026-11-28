SET NAMES utf8mb4;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_ci;

CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL,
    user_id INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_ci;

INSERT INTO users (id, name) VALUES (1, 'MP Fish');

INSERT INTO products (name, description, price, stock, user_id)
VALUES
    ('Salmão', 'Filé de salmão fresco, vindo diretamente dos alpes chilenos.', 59.90, 10, 1),
    ('Pirarara', 'Pirarara fresca, de carne saborosa e ótima para assados.', 34.90, 8, 1),
    ('Tilápia', 'Filé de tilápia fresco, pode comprar o tanto que quiser que tem de sobra, esse ai nasce de monte.', 29.90, 15, 1),
    ('Piranha', 'Peixe piranha fresco', 35.00, 12, 1),
    ('Pacu', 'Peixe pacu fresco', 45.00, 10, 1),
    ('Traíra', 'Peixe traíra fresco', 40.00, 8, 1);
