CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    price_cents INT NOT NULL CHECK (price_cents >= 0)
);

CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers (id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INT NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES products (id),
    qty INT NOT NULL CHECK (qty > 0)
);

CREATE TABLE IF NOT EXISTS access_log (
    id BIGSERIAL PRIMARY KEY,
    ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    table_name TEXT NOT NULL,
    entity_id INT NOT NULL,
    query_tag TEXT NOT NULL DEFAULT 'read'
);

CREATE INDEX IF NOT EXISTS idx_access_log_ts ON access_log (ts DESC);
CREATE INDEX IF NOT EXISTS idx_access_log_entity ON access_log (table_name, entity_id);

INSERT INTO products (sku, name, price_cents)
SELECT
    'SKU-' || LPAD(gs::TEXT, 4, '0'),
    'Product ' || gs,
    (100 + (gs * 37) % 5000)
FROM generate_series(1, 200) AS gs
ON CONFLICT (sku) DO NOTHING;

INSERT INTO customers (email, name)
SELECT
    'user' || gs || '@example.com',
    'Customer ' || gs
FROM generate_series(1, 50) AS gs
ON CONFLICT (email) DO NOTHING;

INSERT INTO orders (customer_id)
SELECT 1 + (random() * 49)::INT FROM generate_series(1, 80);

INSERT INTO order_items (order_id, product_id, qty)
SELECT
    1 + (random() * 79)::INT,
    1 + (random() * 199)::INT,
    1 + (random() * 4)::INT
FROM generate_series(1, 300);
