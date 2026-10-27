CREATE TABLE services (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    business_id BIGINT NOT NULL REFERENCES businesses(id),
    name VARCHAR(100) NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK(duration_minutes > 0),
    price NUMERIC(10, 2) NOT NULL CHECK(price >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()

);