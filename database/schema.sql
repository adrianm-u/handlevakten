CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(500) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    created_at DATE NOT NULL DEFAULT (CURRENT_DATE),
    account_type VARCHAR(25) NOT NULL CHECK (account_type IN ('user', 'admin'))
);

CREATE TABLE IF NOT EXISTS categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE,
    depth INT
);

<<<<<<< HEAD
CREATE TABLE products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    ean VARCHAR(50) NOT NULL UNIQUE,
    category_id INT,    
=======
CREATE TABLE IF NOT EXISTS products (
    product_id INT PRIMARY KEY,
    category_id INT,
>>>>>>> 3328ca8 (prepare project for deployment)
    product_name VARCHAR(255) NOT NULL,
    image_url VARCHAR(255),
    description TEXT,
    updated_at DATETIME,
    FOREIGN KEY (category_id)
        REFERENCES categories (category_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS stores (
    store_id INT AUTO_INCREMENT PRIMARY KEY,
    store_name VARCHAR(100) NOT NULL,
<<<<<<< HEAD
    store_code VARCHAR(100) NOT NULL UNIQUE,
    store_logo VARCHAR(255)
=======
    store_code VARCHAR(100) NOT NULL,
    store_logo VARCHAR(255),
    UNIQUE (store_code)
>>>>>>> 3328ca8 (prepare project for deployment)
);

CREATE TABLE IF NOT EXISTS prices (
    price_id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    store_id INT NOT NULL,
<<<<<<< HEAD
    price DECIMAL(10,2) NOT NULL CHECK (price >= 0),
    UNIQUE (product_id, store_id),
=======
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    UNIQUE (product_id, store_id),
    FOREIGN KEY (product_id)
        REFERENCES products (product_id)
        ON DELETE CASCADE,
    FOREIGN KEY (store_id)
        REFERENCES stores (store_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS price_history (
    product_id INT NOT NULL,
    store_id INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    date DATE NOT NULL,
    PRIMARY KEY (product_id, store_id, date),
    CHECK (price >= 0),
>>>>>>> 3328ca8 (prepare project for deployment)
    FOREIGN KEY (product_id)
        REFERENCES products (product_id)
        ON DELETE CASCADE,
    FOREIGN KEY (store_id)
        REFERENCES stores (store_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS wishlist (
    wishlist_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    wishlist_name VARCHAR(100) NOT NULL,
    FOREIGN KEY (user_id)
        REFERENCES users (user_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS wishlist_items (
    wishlist_item_id INT AUTO_INCREMENT PRIMARY KEY,
    wishlist_id INT NOT NULL,
    product_id INT NOT NULL,
<<<<<<< HEAD
    quantity INT NOT NULL DEFAULT 1,
    UNIQUE (wishlist_id , product_id),
=======
    UNIQUE (wishlist_id, product_id),
>>>>>>> 3328ca8 (prepare project for deployment)
    FOREIGN KEY (wishlist_id)
        REFERENCES wishlist (wishlist_id)
        ON DELETE CASCADE,
    FOREIGN KEY (product_id)
        REFERENCES products (product_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS allergens (
    allergen_id INT AUTO_INCREMENT PRIMARY KEY,
    allergen_code VARCHAR(50) NOT NULL UNIQUE,
    allergen_name VARCHAR(100) NOT NULL 
);

CREATE TABLE IF NOT EXISTS product_allergens (
    product_allergen_id INT AUTO_INCREMENT PRIMARY KEY,
    allergen_id INT NOT NULL,
    product_id INT NOT NULL,
    UNIQUE (product_id, allergen_id),
    FOREIGN KEY (allergen_id)
        REFERENCES allergens (allergen_id)
        ON DELETE CASCADE,
    FOREIGN KEY (product_id)
        REFERENCES products (product_id)
        ON DELETE CASCADE
);
