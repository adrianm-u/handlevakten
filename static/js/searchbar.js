"use strict";

const searchInput = document.getElementById("search");
const sortSelect = document.getElementById("sort");
const articleBox = document.getElementById("article-box");
const loadMoreButton = document.getElementById("load-more-products");
const banner = document.querySelector(".banner");

const sort_storage_key = "handlevakten_sort_preference_v2";
const default_sort = "relevance";

let timer = null;

const savedSort = localStorage.getItem(sort_storage_key);

if (savedSort) {
    sortSelect.value = savedSort;
} else {
    sortSelect.value = default_sort;
}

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

function updateSearchLayout(query) {
    const isSearching = Boolean(query);

    if (loadMoreButton) {
        loadMoreButton.style.display = isSearching ? "none" : "block";
    }

    if (banner) {
        banner.style.display = isSearching ? "none" : "block";
    }
}

function getSelectedCategoryID() {
    const categorySelect = document.getElementById("filterByCategory");
    return categorySelect ? categorySelect.value : "";
}

async function loadProductsFromFilters() {
    const sort = sortSelect.value;
    const categoryID = getSelectedCategoryID();
    const params = new URLSearchParams({
        offset: "0",
        sort: sort,
    });

    if (categoryID) {
        params.set("categoryID", categoryID);
    }

    articleBox.innerHTML = "<p>Søker...</p>";

    const response = await fetch(`/api/products?${params.toString()}`);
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
        const article = createArticleElement(product);
        articleBox.appendChild(article);
    });

    if (typeof offset !== "undefined") {
        offset = 20;
    }
}

async function searchProducts() {
    const query = searchInput.value.trim();
    const sort = sortSelect.value;

    updateSearchLayout(query);

    if (!query) {
        try {
            await loadProductsFromFilters();
        } catch (error) {
            articleBox.innerHTML = `
                <p class="no_results">
                    Kunne ikke hente produkter. Prøv igjen senere.
                </p>
            `;
        }
        return;
    }

    articleBox.innerHTML = "<p>Søker...</p>";

    try {
        const response = await fetch(
            `/api/products/search?q=${encodeURIComponent(query)}&sort=${encodeURIComponent(sort)}`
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
            const article = createArticleElement(product);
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
