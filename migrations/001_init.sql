CREATE TABLE images (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_path text NOT NULL UNIQUE,
    mime_type text NOT NULL CHECK (mime_type IN ('image/jpeg', 'image/png')),
    size_bytes integer NOT NULL CHECK (size_bytes BETWEEN 1 AND 2097152)
);

CREATE TABLE users (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username varchar(20) UNIQUE NOT NULL CHECK (username ~ '^[A-Za-z0-9]{3,20}$'),
    phone varchar(12) UNIQUE NOT NULL CHECK (phone ~ '^[+][0-9]{11}$'),
    first_name varchar(20) NOT NULL CHECK (length(trim(first_name)) >= 3),
    last_name varchar(20) NOT NULL CHECK (length(trim(last_name)) >= 3),
    birth_date date NOT NULL,
    password_hash text NOT NULL,
    status varchar(8) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    role text NOT NULL DEFAULT 'R_USER' CHECK (role = 'R_USER'),
    avatar_id integer REFERENCES images(id)
);

CREATE TABLE sessions (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    token_hash text NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL
);
CREATE INDEX session_expiry ON sessions(expires_at);

CREATE TABLE posts (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    author_id integer NOT NULL REFERENCES users(id),
    title varchar(40) NOT NULL CHECK (trim(title) <> ''),
    description varchar(100) NOT NULL CHECK (trim(description) <> ''),
    content varchar(1000) NOT NULL CHECK (trim(content) <> ''),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    main_image_id integer REFERENCES images(id)
);
CREATE INDEX feed_order ON posts(created_at DESC, id DESC);
CREATE INDEX post_author ON posts(author_id);
