import requests
import os

def sync_products_from_api(db, cur):
    """Fetches paginated product data from the Kassal API and stores it in the local database,
    updating existing rows when the same product already exists."""

    api_url = f"https://kassal.app/api/v1/products?size=100"
    params = {"size": 100, "page": 1}
    # Bearer token authentication
    token = os.environ.get("KASSAL_API_TOKEN")
    if not token:
        raise RuntimeError("KASSAL_API_TOKEN must be set")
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
        response.raise_for_status() # raise error is status code != 200

        payload = response.json()
        products = payload["data"]

        if not products:
            break

        for product in products:
            print("Alle kategoriene: ", product["category"])
            # A product has more then one categories with different depths
            # We choose and implement the most general category for now (depth = -1)
            category = None
            for cat in product.get("category") or []:
                if category is None or cat["depth"] < category["depth"]:
                    category = cat
            print("Valgt kategori: ", category) 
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
            INSERT INTO products (product_id, category_id, product_name, image_url, description, updated_at)
            VALUES (%s, %s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                category_id = VALUES(category_id),
                product_name = VALUES(product_name),
                image_url = VALUES(image_url), 
                description = VALUES(description), 
                updated_at = NOW()
            """,  (
                product['id'],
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
            cur.execute( "SELECT store_id FROM stores WHERE store_code = %s",
                (product['store']['code'],)
            )
            store_id = cur.fetchone()[0]
            cur.execute("""
            INSERT INTO prices (product_id, store_id, price)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                product_id = VALUES(product_id),
                store_id = VALUES(store_id),
                price = VALUES(price)
            """, (
                product['id'],
                store_id,
                product['current_price']
            ))

            db.commit()

        params["page"] += 1

    cur.close()