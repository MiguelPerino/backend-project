BEGIN;

ALTER TABLE users
    ADD COLUMN IF NOT EXISTS login VARCHAR(50),
    ADD COLUMN IF NOT EXISTS password_hash TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS users_login_key ON users (login);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'users'::regclass AND conname = 'users_credentials_pair'
    ) THEN
        ALTER TABLE users ADD CONSTRAINT users_credentials_pair
            CHECK ((login IS NULL) = (password_hash IS NULL));
    END IF;
END;
$$;

COMMIT;
