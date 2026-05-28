"use strict";
const selectEl = document.getElementById("filterByCategory");
let categoryID = selectEl.value;
localStorage.setItem("category_id", categoryID);

selectEl.addEventListener("change", updateCategory);
selectEl.addEventListener("change", requestProducts);

function updateCategory() {
    categoryID = selectEl.value;
    localStorage.setItem("category_id", categoryID);
}

async function requestProducts() {
    offset = 0;
    const sort = document.getElementById("sort").value;
    const params = new URLSearchParams({
        offset: offset,
        sort: sort,
    });

    if (categoryID) {
        params.set("categoryID", categoryID);
    }

    const response = await fetch(`/api/products?${params.toString()}`);
    const products = await response.json();
    appendNewProducts(products);
    offset += 20;

    const url = new URL(window.location.href);
    if (categoryID) {
        url.searchParams.set("categoryID", categoryID)
    } else {
        url.searchParams.delete("categoryID");
    }
    window.history.replaceState({}, "", url);
}

function appendNewProducts(products) {
    const articleBox = document.getElementById("article-box");
    articleBox.innerHTML = "";
    for (const product of products) {
        const article = createArticleElement(product);
        articleBox.appendChild(article);
    }

}

const url = new URL(window.location.href);
if (categoryID && categoryID !== "0") {
    url.searchParams.set("categoryID", categoryID);
} else {
    url.searchParams.delete("categoryID");
}
window.history.replaceState({}, "", url);

