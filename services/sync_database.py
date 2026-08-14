import requests
import time
from services.vector_search import index_products
import os

def sync_products_from_api(db, cur, vector_cur):
    """Fetches paginated product data from the Kassal API and stores it in the local database,
    updating existing rows when the same product already exists."""

    api_url = f"https://kassal.app/api/v1/products?size=100"
    params = {"size": 100, "page": 1}
    # Bearer token authentication
    token = os.environ.get("KASSAL_API_TOKEN")
    if not token:
        RuntimeError("KASSAL_API_TOKEN must be set")
    headers = { # optional parameter to request.get()
        "Authorization": f"Bearer {token}",
    }

    # Kassal API has a rate limit of 60 calls per minute
    min_interval = 1.0
    last_request_time = 0.0

    consecutive_empty = 0

    while api_url:
        print(f"sync-products: requesting page {params['page']} from {api_url}")
        now = time.monotonic()
        elapsed = now - last_request_time
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        last_request_time = time.monotonic()

        # API call
        response = requests.get(api_url, headers=headers, params=params, timeout=10)
        print(f"sync-products: received response {response.status_code} for page {params['page']}")

        if response.status_code == 429: # too many requests
            retry_after = response.headers.get("Retry-After")
            wait_time = int(retry_after) if retry_after and retry_after.isdigit() else 5
            print(f"Rate limited. Waiting {wait_time} seconds before trying again.")
            time.sleep(wait_time)
            continue

        if response.status_code in (500, 502, 503, 504):
            print(f"Skipping page {params['page']} due to server error {response.status_code}")
            params["page"] += 1
            continue
        response.raise_for_status() # raise error if status code != 200

        payload = response.json()
        products = payload["data"]

        if not products:
            break
        
        # Save products that get updated/created to later update the vector database
        # We use ean as the control key for reindexing
        products_to_update = list()
        
        for product in products:
            # ignore products without a valid ean(since it's used as identification for each product)
            if product["ean"] is None:
                continue

            # skip products that lack store or price information early
            store = product.get("store")
            price = product.get("current_price")
            if not store or price is None:
                continue
            if not store.get("code") or not store.get("name"):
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
            
            products_to_update.append(product['ean'])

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

            # product_id used in product_allergens and prices (many-to-many tables)
            cur.execute("SELECT product_id FROM products where ean = %s;", 
            (product['ean'],))
            product_id = cur.fetchone()[0]

            # sync allergens table and product_allergens
            allergens = product.get("allergens")
            if allergens:
                for allergen in allergens:
                    allergen_code = allergen.get("code")
                    allergen_name = allergen.get("display_name")

                    if not allergen_code or not allergen_name:
                        continue
                    
                    cur.execute(
                    """
                    INSERT INTO allergens (allergen_code, allergen_name)
                    VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE
                        allergen_name = VALUES(allergen_name)
                    """, (
                        allergen_code,
                        allergen_name
                    ))

                    if allergen.get("contains") == "YES":
                        # allergen_id is AUTO INCREMENT, so it needs to be retrieved first
                        cur.execute(
                        """
                        SELECT allergen_id FROM allergens WHERE allergen_code = %s
                        """, (allergen_code,))
                        allergen_id = cur.fetchone()[0]

                        # ignore for duplicate key
                        cur.execute(
                        """
                        INSERT IGNORE INTO product_allergens (allergen_id, product_id) 
                        VALUES (%s, %s)
                        """, (
                            allergen_id,
                            product_id
                        ))

            # sync stores table
            store_code = store.get("code")
            store_name = store.get("name")

            cur.execute(
            """
            INSERT INTO stores (store_name, store_code, store_logo)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                store_name = VALUES(store_name),
                store_code = VALUES(store_code),
                store_logo = VALUES(store_logo)
            """, (
                store_name,
                store_code,
                store.get("logo")
            ))

            # sync prices table
            cur.execute( "SELECT store_id FROM stores WHERE store_code = %s;",
                (product['store']['code'],)
            )
            store_id = cur.fetchone()[0]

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

        if not products_to_update:
            print(f"Page {params['page']}: No valid products, skipping to next page")
            consecutive_empty += 1
            if consecutive_empty >= 5:
                # This ensures that the function stops when data starts to become invalid
                # f.ex. when data has no price values
                print("Two consecutive empty pages, stopping sync.")
                break
            params["page"] += 1
        else:
            consecutive_empty = 0

        # Update vector database
        if products_to_update:
            placeholders = ", ".join(["%s"] * len(products_to_update))
            vector_cur.execute(f"""
            SELECT
                p.product_id,
                p.product_name,
                p.description,
                c.category_name
            FROM products p
            LEFT JOIN categories c ON c.category_id = p.category_id
            WHERE p.ean IN ({placeholders})
            """, tuple(products_to_update))

            products = vector_cur.fetchall()
            index_products(products)

            params["page"] += 1

    cur.close()
    vector_cur.close()