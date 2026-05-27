"use strict";
const searchInput = document.getElementById("search");
const sortSelect = document.getElementById("sort");
const articleBox = document.getElementById("article-box");
const loadMoreButton = document.getElementById("load-more-products");

const sort_storage_key = "handlevakten_sort_preference";
const default_sort = "name_asc";

let timer = null;

// Load sort preference from localStorage
const savedSort = localStorage.getItem(sort_storage_key);

if (savedSort) {
    sortSelect.value = savedSort;
} else {
    sortSelect.value = default_sort;
}

// Save sort preference to localStorage when changed
sortSelect.addEventListener("change", () => {
    localStorage.setItem(sort_storage_key, sortSelect.value);
});

searchInput.addEventListener("input", () => {
    clearTimeout(timer);

    timer = setTimeout(() => {
        searchProducts();
    }, 300);
});

sortSelect.addEventListener("change", () => {
    searchProducts();
});

async function searchProducts() {
    const query = searchInput.value.trim();
    const sort = sortSelect.value;

    if (loadMoreButton) {
        loadMoreButton.style.display = query ? "none" : "block";
    }

    articleBox.innerHTML = "<p>Søker...</p>";

    try {
        const response = await fetch(
            `/api/search-products?q=${encodeURIComponent(query)}&sort=${encodeURIComponent(sort)}`
        );

        const products = await response.json();

        articleBox.innerHTML = "";

        if (products.length === 0) {
            articleBox.innerHTML = `
                <p class="no_results">
                    Ingen produkter funnet.
                </p>
            `;
            return;
        }

        products.forEach(product => {
            const article = createArticleElement(product)
            articleBox.appendChild(article);
        });

    } catch (error) {
        articleBox.innerHTML = `
            <p class="no_results">
                Kunne ikke hente produkter. Prøv igjen senere.
            </p>
        `;
    }
}
