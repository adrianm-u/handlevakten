from flask import Flask, Response, render_template, g, request, session, flash, redirect, url_for, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from services.sync_database import sync_products_from_api
from services.vector_search import hybrid_search_product_ids
import mysql.connector
import json
import re

def is_valid_email(email):
    """Validate email format using regex."""
    pattern = r'^[a-zA-Z0-9._%+-]+@(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

app = Flask(__name__)

# Application config
app.config["DATABASE_USER"] = "root"
app.config["DATABASE_PASSWORD"] = "candyestefoartecute"
app.config["DATABASE_DB"] = "handlevaktenDB"
app.config["DATABASE_HOST"] = "localhost"
app.secret_key = 'i_am_secret'
app.debug = True  # only for development


def get_banner_slides():
    """Return banner content for the products page."""
    return [
        {
            "image": url_for("static", filename="images/handlevakten_banner_tilbud.png"),
            "title": "Ukens tilbud samlet på ett sted",
            "text": "Sammenlign priser raskt og finn de beste kjøpene før du handler.",
            "alt": "Banner med tilbud",
        },
        {
            "image": url_for("static", filename="images/handlevakten_banner_planlegg.png"),
            "title": "Se prisene før du drar i butikken",
            "text": "Hold oversikten over varer og velg butikken som passer handlelisten din best.",
            "alt": "Banner om planlegging av handleliste",
        },
        {
            "image": url_for("static", filename="images/handlevakten_banner_folg_prisene.png"),
            "title": "Oppdag favoritter til riktig pris",
            "text": "Bruk søk og kategorier for å finne produkter og sammenligne dem på sekunder.",
            "alt": "Banner om varesøking",
        },
    ]

def get_db():
    if not hasattr(g, "_database"):
        print("create connection")
        try:
            g._database = mysql.connector.connect(
                host=app.config["DATABASE_HOST"],
                user=app.config["DATABASE_USER"],
                password=app.config["DATABASE_PASSWORD"],
                database=app.config["DATABASE_DB"],
                connection_timeout=10,
                autocommit=True
            )
            print("connection successful")
        except mysql.connector.Error as err:
            print(f"Connection failed: {err}")
            raise
    return g._database

def render_error(message, status_code=500):
    """Helper function to render an error page with a given message."""
    return render_template(
        "error.html",
        msg = message,
        status_code = status_code
    ), status_code
    
def json_error(message, status_code=400):
    """Helper function to return a JSON error response with a given message and status code."""
    return jsonify({
        "error": message
        }), status_code

def parse_non_negative_int_arg(arg_name, default=None):
    """Helper function to read a query parameter and validate that it is a non-negative integer. 
    Returns: 
        (value, none) if valid,
        (None, error_message) if invalid.
    """
    raw_value = request.args.get(arg_name)
    
    if raw_value is None:
        if default is not None:
            return default, None
        else:
            return None, f"Missing required parameter: {arg_name}"
    
    try:
        value = int(raw_value)
    except ValueError:
        return None, f"{arg_name} must be an integer"
    
    if value < 0:
        return None, f"{arg_name} must be 0 or greater"
    return value, None

def get_product_order_clause(sort):
    """Return the SQL ORDER BY clause used by product list endpoints."""
    letters_first = "CASE WHEN p.product_name REGEXP '^[A-Za-zÆØÅæøå]' THEN 0 ELSE 1 END"
    order_clauses = {
        "name_asc": f"{letters_first}, p.product_name ASC",
        "name_desc": f"{letters_first}, p.product_name DESC",
        "price_asc": f"lowest_price ASC, {letters_first}, p.product_name ASC",
        "price_desc": f"lowest_price DESC, {letters_first}, p.product_name ASC",
    }
    return order_clauses.get(sort, order_clauses["name_asc"])

def sort_products(products, sort):
    """Sort assembled product cards by name or lowest available price."""
    def product_name(product):
        return product["product_name"].lower()

    def starts_with_letter(product):
        name = product_name(product)
        return name and name[0].isalpha()

    def sort_by_name(product_list, reverse=False):
        letter_products = []
        other_products = []

        for product in product_list:
            if starts_with_letter(product):
                letter_products.append(product)
            else:
                other_products.append(product)

        letter_products.sort(key=product_name, reverse=reverse)
        other_products.sort(key=product_name, reverse=reverse)

        return letter_products + other_products

    def name_sort_key(product):
        starts_with_number_or_symbol = not starts_with_letter(product)
        return (starts_with_number_or_symbol, product_name(product))

    def lowest_price(product):
        prices = [
            store["price"]
            for store in product["prices_at_store"]
            if store["price"] is not None
        ]
        return min(prices) if prices else float("inf")

    def price_asc_key(product):
        return (lowest_price(product), name_sort_key(product))

    def price_desc_key(product):
        return (
            -lowest_price(product),
            name_sort_key(product)
        )

    if sort == "name_desc":
        return sort_by_name(products, reverse=True)
    if sort == "price_asc":
        return sorted(products, key=price_asc_key)
    if sort == "price_desc":
        return sorted(products, key=price_desc_key)
    return sort_by_name(products)

@app.teardown_appcontext
def teardown_db(error):
    """Closes the database at the end of the request."""
    db = getattr(g, '_database', None)
    if db is not None:
        print("close connection")
        db.close()


@app.cli.command("sync-products")
def cli_sync():
    """Flask CLI command for starting the products synchronization from the terminal."""
    db = get_db()
    cur = db.cursor(buffered=True)
    vector_cur = db.cursor(dictionary=True)
    sync_products_from_api(db, cur, vector_cur)


@app.route('/')
def products():
    db = get_db()
    cur = db.cursor()
    category_id, error = parse_non_negative_int_arg("categoryID", default=0)
    sort = request.args.get("sort", "name_asc")

    if error:
        return json_error(error, 400)
    
    try: 
        # Query the first 20 unique product ids from the database
        offset = 0
        limit = 20
        order_clause = get_product_order_clause(sort)
        if category_id == 0:
            cur.execute(
                f"""
                SELECT p.product_id, MIN(pr.price) AS lowest_price
                FROM products p
                LEFT JOIN prices pr ON p.product_id = pr.product_id
                GROUP BY p.product_id, p.product_name
                ORDER BY {order_clause}
                LIMIT %s OFFSET %s
                """,
                (limit, offset)
            )

        else:
            cur.execute(
            f"""
            SELECT p.product_id, MIN(pr.price) AS lowest_price
            FROM products p
            LEFT JOIN prices pr ON p.product_id = pr.product_id
            WHERE p.category_id = %s
            GROUP BY p.product_id, p.product_name
            ORDER BY {order_clause}
            LIMIT %s OFFSET %s
            """,
            (category_id, limit, offset)
            )

        rows = cur.fetchall()
        product_ids = [row[0] for row in rows]

        if not product_ids:
            return jsonify([]), 200

        # retrieve product info based on product id
        placeholders = ", ".join(["%s"] * len(product_ids))
        cur.execute(
        f""" SELECT p.product_id, p.product_name, p.image_url, pr.price, s.store_name, s.store_logo 
            FROM products p 
            JOIN prices pr ON p.product_id = pr.product_id 
            JOIN stores s ON pr.store_id = s.store_id
            WHERE p.product_id IN ({placeholders})""", (product_ids)
        )

        products = {}
        for (product_id, product_name, image_url, price, store_name, store_logo) in cur:
            if product_id not in products:
                products[product_id] = {
                    "product_id": product_id,
                    "product_name": product_name,
                    "image_url": image_url,
                    "prices_at_store": [{
                        "store_name":  store_name,
                        "store_logo": store_logo,
                        "price": price}],
                }
            else:
                products[product_id]["prices_at_store"].append({
                    "store_name": store_name,
                    "store_logo": store_logo,
                    "price": price
                })

        products_list = list(products.values())
        # retrieve categories from database
        cur.execute("""
        SELECT category_id, category_name
        FROM categories
        ORDER BY category_name ASC;
        """)
        categories = cur.fetchall()

        return render_template(
            "products.html",
            products=products_list,
            categories=categories,
            banner_slides=get_banner_slides(),
            username=session.get("username", None),
        )
    except mysql.connector.Error as err:
        print(err)
        return render_template("error.html", msg="Error querying data")
    finally:
        cur.close()


@app.route('/api/products')
def api_products():
    """
    Return a paginated batch of products as JSON.

    Query parameters:
        offset(int):
            Number of products to skip before returning results.

    Response:
        A JSON array of product objects.
    """
    offset, error = parse_non_negative_int_arg("offset", default=0)
    category_id, error = parse_non_negative_int_arg("categoryID", default=0)
    sort = request.args.get("sort", "name_asc")

    if error:
        return json_error(error, 400)

    limit = 20
    cur = None

    try:
        cur = get_db().cursor()
        order_clause = get_product_order_clause(sort)

        if category_id == 0:
            cur.execute(
                f"""
                SELECT p.product_id, MIN(pr.price) AS lowest_price
                FROM products p
                LEFT JOIN prices pr ON p.product_id = pr.product_id
                GROUP BY p.product_id, p.product_name
                ORDER BY {order_clause}
                LIMIT %s OFFSET %s
                """,
                (limit, offset)
            )

        else:
            cur.execute(
            f"""
            SELECT p.product_id, MIN(pr.price) AS lowest_price
            FROM products p
            LEFT JOIN prices pr ON p.product_id = pr.product_id
            WHERE p.category_id = %s
            GROUP BY p.product_id, p.product_name
            ORDER BY {order_clause}
            LIMIT %s OFFSET %s
            """,
            (category_id, limit, offset)
            )

        rows = cur.fetchall()
        product_ids = [row[0] for row in rows]

        if not product_ids:
            return jsonify([]), 200

        products = {}
        placeholders = ", ".join(["%s"] * len(product_ids))

        cur.execute(
            f"""
            SELECT p.product_id, p.product_name, p.image_url, pr.price, s.store_name, s.store_logo
            FROM products p
            LEFT JOIN prices pr ON p.product_id = pr.product_id
            LEFT JOIN stores s ON pr.store_id = s.store_id
            WHERE p.product_id IN ({placeholders})
            ORDER BY p.product_id ASC
            """,
            tuple(product_ids)
        )

        rows = cur.fetchall()

        for product_id, product_name, image_url, price, store_name, store_logo in rows:
            if product_id not in products:
                products[product_id] = {
                    "product_id": product_id,
                    "product_name": product_name,
                    "image_url": image_url,
                    "prices_at_store": [{
                        "store_name": store_name,
                        "store_logo": store_logo,
                        "price": price
                }]
                }
            else:
                products[product_id]["prices_at_store"].append(
                    {
                        "store_name": store_name,
                        "store_logo": store_logo,
                        "price": price
                    }
                )

        products_list = list(products.values())

        return jsonify(products_list), 200

    except mysql.connector.Error as err:
        print(err)
        return json_error("Could not fetch products.", 500)

    finally:
        if cur is not None:
            cur.close()
            
@app.route("/api/search-products")
def search_products():
    """
    Search products by meaning.

    Query parameters:
        q - the user's search text
        sort - how the final results should be ordered
    """
    query = request.args.get("q", "").strip()
    sort = request.args.get("sort", "name_asc")

    db = get_db()
    cur = db.cursor()

    try:
        # Find the most relevant product IDs using the vector database
        product_ids = hybrid_search_product_ids(query, limit=100)

        if not product_ids:
            return jsonify([])
        
        placeholders = ", ".join(["%s"] * len(product_ids))
        # retrieve product info based on product id
        cur.execute(
        f""" SELECT p.product_id, p.product_name, p.image_url, pr.price, s.store_name, s.store_logo
            FROM products p 
            JOIN prices pr ON p.product_id = pr.product_id 
            JOIN stores s ON pr.store_id = s.store_id
            WHERE p.product_id IN ({placeholders})
            """, tuple(product_ids)
            
        )
        products = {}
        for (product_id, product_name, image_url, price, store_name, store_logo) in cur.fetchall():
            if product_id not in products:
                products[product_id] = {
                    "product_id": product_id,
                    "product_name": product_name,
                    "image_url": image_url,
                    "prices_at_store": [{
                        "store_name":  store_name,
                        "store_logo": store_logo,
                        "price": price}],
                }
            else:
                products[product_id]["prices_at_store"].append({
                    "store_name": store_name,
                    "store_logo": store_logo,
                    "price": price
                })

        # SQL doesn't keep ChromaDBs ranking order
        # Therefore, product_ids is used to define ranking order
        ordered_products = [
            products[product_id]
            for product_id in product_ids
            if product_id in products
        ]

        return jsonify(sort_products(ordered_products, sort))


    finally:
        cur.close()

@app.route('/product_page')
def product_page():
    product_id, error = parse_non_negative_int_arg("id")
    
    if error:
        return render_error(error, 400)
    
    db = get_db()
    cur = db.cursor()
    
    try:
        cur.execute("SELECT product_name, image_url, description FROM products WHERE product_id = %s", (product_id,))
        product = cur.fetchone()
        if not product:
            return render_template("error.html", msg="Error 404: Product not found")
        
        product = {
            "product_id": product_id,
            "product_name": product[0],
            "image_url": product[1],
            "description": product[2],
            "prices_at_store": [],
            "allergens": [],
            "price_history": []
        }
        
        cur.execute("""
                    SELECT s.store_name, s.store_logo, pr.price 
                    FROM prices pr 
                    JOIN stores s 
                    ON pr.store_id = s.store_id 
                    WHERE pr.product_id = %s
                    ORDER BY pr.price ASC
                    """, (product_id,))
        prices = cur.fetchall()
        for (store_name, store_logo, price) in prices:
            product["prices_at_store"].append({
                "store_name": store_name,
                "store_logo": store_logo,
                "price": price
            })
            
        cur.execute("""
                    SELECT p.product_name, a.allergen_name
                    FROM products p
                    JOIN product_allergens pa ON p.product_id = pa.product_id
                    JOIN allergens a ON pa.allergen_id = a.allergen_id
                    WHERE p.product_id = %s
                    ORDER BY a.allergen_name
                    """, (product_id,))
                    
        allergens = cur.fetchall()
        product["allergens"] = [allergen_name for (_, allergen_name) in allergens]
        
        cur.execute("""
                    SELECT s.store_name, ph.price, ph.date
                    FROM price_history ph
                    JOIN stores s ON ph.store_id = s.store_id
                    WHERE ph.product_id = %s
                    ORDER BY ph.date DESC
                    """, (product_id,))
        for store_name, price_history, date in cur.fetchall():
            product["price_history"].append({
                "store_name": store_name,
                "price_history": price_history,
                "date": date
            })
            
        wishlists = []
        
        if "user_id" in session:
            user_id = session["user_id"]
            cur.execute("""
                        SELECT wishlist_id, wishlist_name
                        FROM wishlist
                        WHERE user_id = %s
                        ORDER BY wishlist_name ASC
                        """, 
                        (session["user_id"],)
            )
            
            wishlists = cur.fetchall()
            
        return render_template(
            "product_page.html",
            product=product,
            wishlists=wishlists,
        ), 200
    
    except mysql.connector.Error as err:
        print(err)
        return render_error("Error querying data", 500)
    
    finally:
        cur.close()

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not email or not password:
            flash("Alle felt må fylles ut!")
            return render_template("login.html"), 400
        
        if not is_valid_email(email):
            flash("Ugyldig epostadresse!")
            return render_template("login.html"), 400
        
        cur = None
        
        try:
            conn = get_db()
            cur = conn.cursor()
            
            cur.execute(
                    """
                    SELECT password_hash, user_id, first_name
                    from users 
                    WHERE email = %s
                    """, (email,)
                    )
            
            user = cur.fetchone()

            if not user:
                flash("Bruker ikke funnet! Vennligst registrer deg først.")
                return render_template("login.html"), 401
            
            password_hash = user[0]
            
            if not check_password_hash(password_hash, password):
                flash("Feil passord! Prøv igjen.")
                return render_template("login.html"), 401
            
            session["user_id"] = user[1]
            session["username"] = user[2]
            
            return redirect(url_for("products"))
        
        except mysql.connector.Error as err:
            print(err)
            return render_template("Error querying data", 500)
        
        finally:
            if cur is not None:
                cur.close()
        
    return render_template("login.html"), 200

@app.route('/check_email')
def check_email():
    email = request.args.get('email', '').strip()
    cur = None
    
    if not email:
        return jsonify(
            {
                "available": False,
                "message": "E-post må fylles ut."
            }
        ), 400
        
    if not is_valid_email(email):
        return jsonify(
            {
                "available": False,
                "message": "Ugyldig e-post adresse."
            }
        ), 400
    
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT 1 FROM users WHERE email = %s", (email,))
        exists = cur.fetchone() is not None
        
        return jsonify({
            "available": not exists,
            "message": "E-post er tilgjengelig." if not exists else "E-posten er allerede i bruk."
        }), 200

    except mysql.connector.Error as err:
        print(err)
        return jsonify(
            {
                "available": False,
                "message": "Kunne ikke sjekke epost."
            }
        ), 500
        
    finally:
        if cur is not None:
            cur.close()

@app.route('/register', methods=["GET", "POST"])
def register():
    first_name = ""
    last_name = ""
    email = ""

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        hash = generate_password_hash(password)

        # validerer alle felt
        if not all([email, password, first_name, last_name]):
            flash("Alle felt må fylles ut!")
            return render_template("register.html", first_name=first_name, last_name=last_name, email=email), 400
        elif not is_valid_email(email):
            flash("Ugyldig epostadresse!")
            return render_template("register.html", first_name=first_name, last_name=last_name, email=email), 400
        elif len(password) < 8:
            flash("Passordet må være minst 8 tegn!")
            return render_template("register.html", first_name=first_name, last_name=last_name, email=email), 400

        cur = None

        try:
            db = get_db()
            cur = db.cursor()

            # sjekker om eposten allerede finnes i databasen
            cur.execute(("SELECT * FROM users WHERE email=%s"), (email,))
            if cur.fetchone():
                flash("Denne eposten er allerede registrert!")
                return render_template("register.html", first_name=first_name, last_name=last_name, email=email), 409
            else:
                sql = ("INSERT INTO users(email, password_hash, first_name, last_name, account_type) VALUE (%s, %s, %s, %s, %s)")
                cur.execute(sql, (email, hash, first_name, last_name, "user"))
                db.commit()
                flash("Registrering vellykket!")
                return redirect(url_for("login"))
        except mysql.connector.Error as err:
            print(err)
            return render_error("Error registering user", 500)
        finally:
            if cur is not None:
                cur.close()
    
    return render_template(
                    "register.html", 
                    first_name=first_name, 
                    last_name=last_name,
                    email=email
                    ), 200
                    

@app.route("/profile", methods=["GET"])
def view_profile():
    if "user_id" not in session:
        return redirect("/login")

    try:
        db = get_db()
        cur = db.cursor()
        user_id = session["user_id"]
        sql = ("SELECT first_name, last_name, email, created_at FROM users WHERE user_id=%s")
        cur.execute(sql, (user_id,))
        user = cur.fetchone()

        cur.execute(
            "SELECT wishlist_id, wishlist_name FROM wishlist WHERE user_id = %s ORDER BY wishlist_name ASC",
            (user_id,),
        )
        wishlists = cur.fetchall()

        return render_template(
            "profile_page.html",
            first_name=user[0],
            last_name=user[1],
            email=user[2],
            created_at=user[3],
            wishlists=wishlists,
        )
    except mysql.connector.Error as err:
        print(err)
        return render_template("error.html", msg="Error querying data")
    finally:
        cur.close()

@app.route("/wishlist")
def view_wishlist():
    if "user_id" not in session:
        flash("Vennligst logg inn for å se ønskelister.")
        return redirect(url_for("login"))

    user_id = session["user_id"]
    raw_wishlist_id = request.args.get("wishlist_id")
    selected_wishlist_id = None

    if raw_wishlist_id:
        try:
            selected_wishlist_id = int(raw_wishlist_id)
        except ValueError:
            return render_error("Invalid wishlist ID", 400)

    cur = None

    try:
        db = get_db()

        # FIX: dictionary=True lets us use row["wishlist_id"], row["product_name"], etc.
        cur = db.cursor(dictionary=True)

        cur.execute(
            """
            SELECT wishlist_id, wishlist_name
            FROM wishlist
            WHERE user_id = %s
            ORDER BY wishlist_id ASC
            """,
            (user_id,)
        )

        wishlists = cur.fetchall()

        if not wishlists:
            return render_template(
                "wishlist.html",
                wishlists=[],
                wishlist_id=None,
                wishlist_name="Ingen ønskeliste ennå",
                items=[],
                total=0
            ), 200

        # FIX: if no wishlist is selected, use the first wishlist
        if selected_wishlist_id is None:
            selected_wishlist = wishlists[0]
        else:
            selected_wishlist = None

            for wishlist in wishlists:
                if wishlist["wishlist_id"] == selected_wishlist_id:
                    selected_wishlist = wishlist
                    break

            if selected_wishlist is None:
                return render_error("Wishlist not found", 404)

        wishlist_id = selected_wishlist["wishlist_id"]
        wishlist_name = selected_wishlist["wishlist_name"]

        cur.execute(
            """
            SELECT
                p.product_id,
                p.product_name,
                wi.quantity AS quantity,
                (
                    SELECT pr.price
                    FROM prices pr
                    WHERE pr.product_id = p.product_id
                    ORDER BY pr.price ASC
                    LIMIT 1
                ) AS lowest_price,
                (
                    SELECT s.store_logo
                    FROM prices pr
                    JOIN stores s ON pr.store_id = s.store_id
                    WHERE pr.product_id = p.product_id
                    ORDER BY pr.price ASC
                    LIMIT 1
                ) AS cheapest_store_logo
            FROM wishlist_items wi
            JOIN products p ON wi.product_id = p.product_id
            WHERE wi.wishlist_id = %s
            ORDER BY p.product_name
            """,
            (wishlist_id,)
        )

        items = []
        total = 0

        for row in cur.fetchall():
            # FIX: this was written as price.value in your code
            price_value = float(row["lowest_price"]) if row["lowest_price"] is not None else 0

            line_total = row["quantity"] * price_value
            total += line_total

            items.append({
                "product_id": row["product_id"],
                "product_name": row["product_name"],
                "quantity": row["quantity"],
                "lowest_price": price_value,
                "cheapest_store_logo": row["cheapest_store_logo"],
                "line_total": line_total
            })

        return render_template(
            "wishlist.html",
            wishlists=wishlists,
            wishlist_id=wishlist_id,
            wishlist_name=wishlist_name,
            items=items,
            total=total
        ), 200

    except mysql.connector.Error as err:
        print(err)
        return render_error("Error querying wishlist data", 500)

    finally:
        if cur is not None:
            cur.close()

@app.route("/wishlist/remove_item", methods=["POST"])
def remove_wishlist_item():
    if "user_id" not in session:
        return redirect(url_for("login"))

    wishlist_id = request.form.get("wishlist_id", type=int)
    product_id = request.form.get("product_id", type=int)
    if not wishlist_id or not product_id:
        flash("Ugyldig forespørsel.")
        return redirect(url_for("view_wishlist"))

    cur = None
    try:
        db = get_db()
        cur = db.cursor()

        user_id = session["user_id"]
        cur.execute(
            "SELECT wishlist_id FROM wishlist WHERE wishlist_id = %s AND user_id = %s",
            (wishlist_id, user_id),
        )
        if not cur.fetchone():
            flash("Ønskelisten ble ikke funnet.")
            return redirect(url_for("view_wishlist"))

        cur.execute(
            "DELETE FROM wishlist_items WHERE wishlist_id = %s AND product_id = %s",
            (wishlist_id, product_id),
        )
        db.commit()

        flash("Produkt fjernet fra ønskelisten.")
        return redirect(url_for("view_wishlist", wishlist_id=wishlist_id))
    except mysql.connector.Error as err:
        print(err)
        return render_error("Kunne ikke fjerne produkt", 500)
    finally:
        if cur is not None:
            cur.close()


@app.route("/wishlist/update_quantity", methods=["POST"]) 
def update_wishlist_quantity():
    if "user_id" not in session:
        return redirect(url_for("login"))

    wishlist_id = request.form.get("wishlist_id", type=int)
    product_id = request.form.get("product_id", type=int)
    quantity = request.form.get("quantity", type=int)

    if not wishlist_id or not product_id or not quantity or quantity < 1:
        flash("Ugyldig antall.")
        return redirect(url_for("view_wishlist"))

    cur = None
    try:
        db = get_db()
        cur = db.cursor()

        user_id = session["user_id"]
        cur.execute(
            "SELECT wishlist_id FROM wishlist WHERE wishlist_id = %s AND user_id = %s",
            (wishlist_id, user_id),
        )
        if not cur.fetchone():
            flash("Ønskelisten ble ikke funnet.")
            return redirect(url_for("view_wishlist"))

        cur.execute(
            "UPDATE wishlist_items SET quantity = %s WHERE wishlist_id = %s AND product_id = %s",
            (quantity, wishlist_id, product_id),
        )

        if cur.rowcount == 0:
            flash("Produktet ble ikke funnet i ønskelisten.")
            return redirect(url_for("view_wishlist", wishlist_id=wishlist_id))

        db.commit()
        flash("Antall oppdatert.")
        return redirect(url_for("view_wishlist", wishlist_id=wishlist_id))
    except mysql.connector.Error as err:
        print(err)
        return render_error("Kunne ikke oppdatere antall", 500)
    finally:
        if cur is not None:
            cur.close()

@app.route("/wishlist/create", methods=["POST"])
def create_wishlist():
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    wishlist_name = request.form.get("wishlist_name", "").strip()
    
    if not wishlist_name:
        flash("Ønskelisten må ha et navn")
        return redirect(url_for("view_wishlist"))
    
    if len(wishlist_name) > 100:
        flash("Ønskelistenavnet kan ikke være lengre enn 100 tegn")
        return redirect(url_for("view_wishlist"))
    
    cur = None 
    
    try:
        db = get_db()
        cur = db.cursor()
        
        user_id = session["user_id"]
        
        # Prevent duplicate wishlist names for the same user
        cur.execute("""
            SELECT wishlist_id
            FROM wishlist
            WHERE user_id = %s AND wishlist_name = %s
        """, (user_id, wishlist_name))
        
        existing_wishlist = cur.fetchone()
        
        if existing_wishlist:
            flash("Du har allerede en ønskeliste med dette navnet. Vennligst velg et annet navn.")
            return redirect(url_for("view_wishlist"))
        
        cur.execute("""
            INSERT INTO wishlist (user_id, wishlist_name)
            VALUES (%s, %s)
        """, (user_id, wishlist_name))
        
        db.commit()
        
        new_wishlist_id = cur.lastrowid
        
        flash("Ønskeliste opprettet!")
        return redirect(url_for("view_wishlist", wishlist_id=new_wishlist_id))
    
    except mysql.connector.Error as err:
        print(err)
        return render_error("Could not create wishlist", 500)
    
    finally:
        if cur is not None:
            cur.close()

@app.route("/wishlist/delete", methods=["POST"])
def delete_wishlist():
    if "user_id" not in session:
        return redirect(url_for("login"))

    wishlist_id = request.form.get("wishlist_id", type=int)
    if not wishlist_id:
        flash("Ugyldig ønskeliste.")
        return redirect(url_for("view_wishlist"))

    cur = None
    try:
        db = get_db()
        cur = db.cursor()

        user_id = session["user_id"]
        cur.execute(
            "SELECT wishlist_id FROM wishlist WHERE wishlist_id = %s AND user_id = %s",
            (wishlist_id, user_id),
        )
        if not cur.fetchone():
            flash("Ønskelisten ble ikke funnet.")
            return redirect(url_for("view_wishlist"))

        cur.execute(
            "DELETE FROM wishlist_items WHERE wishlist_id = %s",
            (wishlist_id,),
        )
        cur.execute(
            "DELETE FROM wishlist WHERE wishlist_id = %s",
            (wishlist_id,),
        )
        db.commit()

        flash("Ønskelisten er slettet.")
        return redirect(url_for("view_wishlist"))
    except mysql.connector.Error as err:
        print(err)
        return render_error("Kunne ikke slette ønskelisten", 500)
    finally:
        if cur is not None:
            cur.close()

@app.route("/wishlist/add", methods=["POST"])
def add_to_wishlist():
    if "user_id" not in session:
        return redirect(url_for("login"))

    product_id = request.form.get("product_id", type=int)
    wishlist_id = request.form.get("wishlist_id", type=int)

    if not product_id:
        return render_error("Missing product_id", 400)

    cur = None

    try:
        db = get_db()
        cur = db.cursor()

        user_id = session["user_id"]

        # 1. Check that the product exists
        cur.execute(
            """
            SELECT product_id
            FROM products
            WHERE product_id = %s
            """,
            (product_id,)
        )

        if not cur.fetchone():
            return render_error("Product not found", 404)

        # 2. If no wishlist was selected, find or create default wishlist
        if not wishlist_id:
            cur.execute(
                """
                SELECT wishlist_id
                FROM wishlist
                WHERE user_id = %s
                ORDER BY wishlist_id ASC
                LIMIT 1
                """,
                (user_id,)
            )

            row = cur.fetchone()

            if row:
                wishlist_id = row[0]
            else:
                cur.execute(
                    """
                    INSERT INTO wishlist (user_id, wishlist_name)
                    VALUES (%s, %s)
                    """,
                    (user_id, "Min ønskeliste")
                )

                db.commit()
                wishlist_id = cur.lastrowid

        # 3. Check that the wishlist belongs to the logged-in user
        cur.execute(
            """
            SELECT wishlist_id
            FROM wishlist
            WHERE wishlist_id = %s AND user_id = %s
            """,
            (wishlist_id, user_id)
        )

        if not cur.fetchone():
            return render_error("Wishlist not found", 404)

        # 4. Add product to wishlist
        cur.execute(
            """
            INSERT INTO wishlist_items (wishlist_id, product_id, quantity)
            VALUES (%s, %s, 1)
            ON DUPLICATE KEY UPDATE quantity = quantity + 1
            """,
            (wishlist_id, product_id)
        )

        db.commit()

        flash("Produktet ble lagt til i ønskelisten.")
        return redirect(url_for("view_wishlist", wishlist_id=wishlist_id))

    except mysql.connector.Error as err:
        print(err)
        return render_error("Could not add product to wishlist", 500)

    finally:
        if cur is not None:
            cur.close()

@app.route("/logout")
def logout():
    if "username" in session:
        session.pop("username")
    if "user_id" in session:
        session.pop("user_id")
    return redirect(url_for("products"))

if __name__ == "__main__":
    app.run(port=8000)
