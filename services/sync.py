import requests

def sync_products_from_api(db, cur):
    """Fetches paginated product data from the Kassal API and stores it in the local database,
    updating existing rows when the same product already exists."""

    api_url = f"https://kassal.app/api/v1/products?size=100"
    params = {"size": 100, "page": 1}
    # Bearer token authentication
    token = "bM1N0OzcN6s6ffUxw7L057n8ZmmnXCTpX5xd6CP3"
    headers = { # optional parameter to request.get()
        "Authorization": f"Bearer {token}",
    }
    while api_url:
        # API call
        response = requests.get(api_url, headers=headers, params=params, timeout=5)
        if response.status_code in (500, 502, 503, 504):
            print(f"Skipping page {params['page']} due to server error {response.status_code}")
            params["page"] += 1
            continue
        response.raise_for_status() # raise error if status code != 200

        payload = response.json()
        products = payload["data"]

        if not products:
            break

        for product in products:
            # ignore products without a valid ean(since it's used as identification for each product)
            if product["ean"] is None:
                continue

            # A product has more then one categories with different depths
            # We choose and implement the most general category for now (lowest depth)
            category = None
            for cat in product.get("category") or []:
                if category is None or cat["depth"] < category["depth"]:
                    category = cat
            if category is None:
                category = {
                    "name":"Ukategorisert",
                    "depth":0
                }
           # sync categories table
            cur.execute(
            """
            INSERT INTO categories (category_name, depth)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                category_name = VALUES(category_name),
                depth = VALUES(depth)
            """, (category["name"], category["depth"]))

            # sync products table
            cur.execute(
            """
            SELECT category_id
            FROM categories
            WHERE category_name = %s
            """, (category["name"],))
            category_id = cur.fetchone()[0]
            
            cur.execute(
            """
            INSERT INTO products (ean, category_id, product_name, image_url, description, updated_at)
            VALUES (%s, %s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                category_id = VALUES(category_id),
                product_name = VALUES(product_name),
                image_url = VALUES(image_url), 
                description = VALUES(description), 
                updated_at = NOW()
            """,  (
                product['ean'],
                category_id,
                product['name'],
                product['image'],
                product['description']
            ))

            # sync stores table
            cur.execute(
            """
            INSERT INTO stores (store_name, store_code, store_logo)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                store_name = VALUES(store_name),
                store_code = VALUES(store_code),
                store_logo = VALUES(store_logo)
            """, (
                product['store']['name'],
                product['store']['code'],
                product['store']['logo']
            ))

            # sync prices table
            cur.execute( "SELECT store_id FROM stores WHERE store_code = %s;",
                (product['store']['code'],)
            )
            store_id = cur.fetchone()[0]
            cur.execute("SELECT product_id FROM products where ean = %s;", 
                (product['ean'],))
            product_id = cur.fetchone()[0]

            cur.execute("""
            INSERT INTO prices (product_id, store_id, price)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                price = VALUES(price)
            """, (
                product_id,
                store_id,
                product['current_price']
            ))

            db.commit()

        params["page"] += 1

    cur.close()