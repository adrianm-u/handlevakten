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
    if (categoryID) {
        offset = 0;
        const response = await fetch(`/api/products?offset=${offset}&categoryID=${categoryID}`);
        const products = await response.json();
        appendNewProducts(products);
        offset += 20;
        // update the url so when reloading category_id is not lost
        const url = new URL(window.location.href);
        url.searchParams.set("categoryID", categoryID)
        window.history.replaceState({}, "", url);

    } else {
        const response = await fetch(`/api/products?offset=${offset}`);
        const products = await response.json();
        appendNewProducts(products);
        offset += 20;

        // update the url so when reloading category_id is not lost
        const url = new URL(window.location.href);
        url.searchParams.delete("categoryID")
        window.history.replaceState({}, "", url);
    }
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

