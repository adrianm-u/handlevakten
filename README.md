# handlevakten

Handlevakten is a web application under development in the DAT130 Web Programming and
Databases course. The application is built with Flask and MySQL on the backend, and HTML,
CSS, and JavaScript on the frontend. The goal is to let users search, filter, and compare
grocery prices using the kassal.app API, as well as create accounts and save wishlists.

## SETUP
### Quick Start
```bash
# 1. Create and populate database
mysql -u root -p < database/schema.sql

mysql -u root -p handlevaktenDB < database/eksempel_data.sql

# 2. Install dependencies  
uv sync

# 3. Sync products from Kassal API
uv run flask sync-products

# 4. Run the app
uv run python app.py
```
For a more detailed explanation see the steps below. 

### Step 1: Database setup

The project uses the `handlevaktenDB` database. The tables and relationships are created
with the file `database/schema.sql`.

Run the following command in the terminal to create the database and tables. To run the command one
needs to have mysql installed. This can be done using a package manager like Homebrew, and
running the command "brew install mysql".

On Mac run:
```bash
mysql -u root -p < database/schema.sql
```
On Windows run:
```bash
 cmd /c "mysql -u root -p < database\schema.sql"
```
To confirm that the database was created successfully, run:
```bash
mysql -u root -p -e "SHOW DATABASES;"
```
handlevaktenDB should appear in the list.

This creates, among other things, the tables for:

- `users`
- `products`
- `stores`
- `prices`
- `wishlist`
- `wishlist_items`
- `allergens`
- `product_allergens`

To populate the database with example data, run:
```bash
mysql -u root -p handlevaktenDB < database/eksempel_data.sql
```
Although the database will be filled with product data from the Kassal API in the next step, `example_data.sql` contains a sample user that makes it possible to test the login functionality.

The credentials for the sample user are:
```
Email: admin@example.com
Password: admin123
```
#### Database note
Application now reads database credentials from environment variables (DATABASE_USER, DATABASE_PASSWORD, DATABASE_DB, DATABASE_HOST) and SECRET_KEY. For production, do NOT use the root account.

Create a dedicated database user with minimal privileges and use that for the application. Example (run as a privileged MySQL user):

```sql
CREATE DATABASE IF NOT EXISTS handlevaktenDB;
CREATE USER 'handlevakten'@'%' IDENTIFIED BY 'strong_password';
GRANT SELECT, INSERT, UPDATE, DELETE ON handlevaktenDB.* TO 'handlevakten'@'%';
FLUSH PRIVILEGES;
```

Only use a privileged account to run `database/schema.sql` when initially creating the schema. After schema creation, the application should run with the dedicated (non-root) user. Locally you can set the environment variables or rely on the development defaults in `app.py`.

When deploying, set the environment variables in your hosting platform (e.g., via secrets, environment config, or a .env mechanism) and avoid committing credentials to source control.
### Step 2: Installing dependencies
The project uses `uv` as the package manager. To install all dependencies, run:

```bash
uv sync
```

This will:
- Read `pyproject.toml` to find all dependencies
- Use `uv.lock` to ensure reproducible installations
- Create and activate a virtual environment if necessary

### Step 3: Product synchronization

Once the database has been created and the dependencies installed, the database is ready to be populated with product data from the Kassal API. You do this by running the Flask command `sync-products`. 

```bash
uv run flask sync-products
```

The command does the following:

1. Reads products using pagination from Kassal API.
2. Saves or updates product information in `products`.
3. Saves or updates store information in `stores`.
4. Saves price information in `prices`.
5. Creates/updates the vector database. 

### Step 4: Running the web application locally

Before you run the app, you need:

- an active MySQL server
- the database created with `database/schema.sql`
- the project dependencies installed with `uv sync`
- database synchronized with `uv run flask sync-products`

Then start the Flask app with:

```bash
uv run python app.py
```

## Architecture

**Backend:** Flask (Python)
- Raw SQL queries
- Session-based authentication
- RESTful API endpoints

**Frontend:** Vanilla JavaScript
- Real-time form validation
- AJAX for dynamic content loading
- localStorage for persistent preferences

**Database:** MySQL with 9 normalized tables
- Product catalog from Kassal API
- User accounts and wishlists
- Price history and allergen tracking


## Functionalities
### 1. Hybrid search: Exact keyword match and vector database for semantic search
This webapplication uses a ChromaDB vector database for improved product discovery. Instead of relying only on exact keyword matching, product data is converted into embeddings using a sentence-transformer model and stored in a persistent ChromaDB collection. 
Each product document is built from useful text fields such as the product name, description, and category, which gives the search system more context and makes it better at understanding what the user is actually looking for. The vector DB currently contains about 33,000+ product texts after sync.
The webpage doesn't rely only on the semantic results,  instead it combines exact keyword matching and semantic search, returning best matches from both approaches combined. 

Relevant files: ```services/vector_search.py```

Search and sorting are split between JavaScript and the backend. Product matching is performed by the backend because semantic search depends on the Chroma vector database and product data stored in MySQL. JavaScript controls the search UI, debounces input, stores the selected sort mode in localStorage, sends AJAX requests, and uses the returned product list as the source of truth for rendering the visible products.

Benefits of using a hybrid search approach in ```handlevakten``` are as follows:
- exact matches rank first, as these have a 100% precision
- support of semantic product search
- search feature becomes more flexible
- ```handlevakten``` has a better foundation for scaling product discovery

### 2. Use of external API
```Handlevakten``` uses the Kassal.app API to fetch various products and product data. This allows the webapplication to scale better, as there is not a need for manually inserting the large quantities of data required for a webapplication like this.

The API integration is implemented in the backend through a synchronization function (implemented as a Flask CLI Command, i.e. sync-products) that sends requests to the Kassal API, processes the returned data, and stores it in the MySQL database. During synchronization, the application adds new products and updates existing products, prices, stores, categories, and allergens. This keeps the database structured and up to date with external product information.

The Kassal database contains around 240.000 products. We chose to retrieve only products with a valid price, i.e. price not None, and thus our database contains around 33.000 products. It takes around 15 minutes to sync all products. 

Benefits provided:
- helps create a larger and more detailed product database
- makes the webapplication more scalable, since new data can be fetched from an external source
- reduces the need to manually add products and change product information

### 3. Wishlists
```Handlevakten``` has a wishlist system that is only available for logged-in users. This system gives users the option of creating and naming their own wishlists, which they can populate with products from the webapplication. Wishlists can be created and deleted, and products can be added and removed. Users can also change the quantities of a product in the wishlist. The wishlists can be created and modified from the wishlists page. If a user adds a product to a wishlist before they have created a wishlist, one is automatically created for them and the product is added to it. Users only have access to their own wishlists.

Benefits provided:
- makes grocery planning easier
- improves the practicality of the webapplication
- gives overview of where the products they want are cheapest

### 4. Interactive UI Components

- **Auto-Rotating Banner:** Campaigns rotate every 5 seconds with manual navigation
- **Category Filtering:** Filter products by 23+ categories with localStorage persistence
- **Infinite Scroll:** "Load More" button loads 20 products at a time, maintains sort/filter state
- **Debounced Search:** 300ms debounce on search input prevents excessive API calls

### 5. Product Information Features

- **Allergen Tracking:** Displays allergens for each product with YES/NO indicators
- **Price Comparison:** Shows prices across multiple stores for quick comparison

### 6. Real-time Validation

- **Email Uniqueness Check:** AJAX validation during registration prevents duplicate accounts
- **Instant Feedback:** Error messages appear before form submission
- **User-Friendly Errors:** Clear, helpful error messages for all validation failures

## Routes and API Endpoints

The application uses resource-based routes where possible. Product and wishlist URLs describe the resources being viewed or changed, while API routes are grouped under `/api`.

### Product pages

- `GET /`  
  Opens the product overview.

- `GET /products`  
  Opens the product overview using the explicit product collection route.

- `GET /products/<product_id>`  
  Opens one product detail page.

### Product API

- `GET /api/products?offset=0&sort=name_asc&categoryID=1`  
  Returns products as JSON. Supports pagination, sorting, and optional category filtering.

- `GET /api/products/search?q=bananer&sort=price_asc`  
  Returns product search results as JSON. Uses hybrid search with keyword matching and semantic vector search.

### Authentication and Account

- `GET /login`  
  Shows the login form.

- `POST /login`  
  Logs in a user with email and password.

- `GET /register`  
  Shows the registration form.

- `POST /register`  
  Registers a new user.

- `GET /account`  
  Shows the logged-in user's profile page.

- `POST /logout`  
  Logs out the current user and clears the session.

- `GET /api/users/email-availability?email=user@example.com`  
  Checks if an email address is available during registration. Used by JavaScript form validation.

### Wishlists

- `GET /wishlists`  
  Shows the logged-in user's wishlists. If the user already has wishlists, the first one is selected by default. If not, the page shows an empty state and the form for creating a new wishlist.

- `GET /wishlists/<wishlist_id>`  
  Shows one selected wishlist.

- `POST /wishlists`  
  Creates a new wishlist for the logged-in user.

- `POST /wishlists/items`  
  Adds a product to a wishlist from the product page form. If no wishlist is selected, the application uses the user's first wishlist or creates a default wishlist.

- `POST /wishlists/<wishlist_id>/items`  
  Adds a product to a specific wishlist.

- `POST /wishlists/<wishlist_id>/items/<product_id>`  
  Updates the quantity of one product in a wishlist.

- `POST /wishlists/<wishlist_id>/items/<product_id>/delete`  
  Removes one product from a wishlist.

- `POST /wishlists/<wishlist_id>/delete`  
  Deletes one wishlist.

HTML forms only support `GET` and `POST`, so update and delete operations use `POST` routes with clear resource-based paths instead of `PATCH` and `DELETE`.

## Performance & Notes

**Sync time:** ~15 minutes for 33,000 products (one-time) \
**Vector DB:** Rebuilds on model changes (currently paraphrase-multilingual-MiniLM-L12-v2) \
**Database credentials:** Hardcoded in `app.py` (line 17-20) - update for your local setup \
**Rate limiting:** Kassal API limited to 60 requests/minute (handled with 1s delays)
