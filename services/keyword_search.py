"""MySQL keyword search helpers."""


def search_product_ids(query, cur, limit=100):
    """Return product IDs matching the query, ordered by keyword relevance."""
    query_lower = query.strip().lower()
    if not query_lower or limit <= 0:
        return []

    cur.execute(
        """
        SELECT product_id
        FROM products
        WHERE LOWER(product_name) LIKE %s
        ORDER BY
            CASE
                WHEN LOWER(product_name) = %s THEN 0
                WHEN LOWER(product_name) LIKE %s THEN 1
                ELSE 2
            END,
            CHAR_LENGTH(product_name)
        LIMIT %s
        """,
        (
            f"%{query_lower}%",
            query_lower,
            f"{query_lower}%",
            limit,
        ),
    )

    return [row[0] for row in cur.fetchall()]
