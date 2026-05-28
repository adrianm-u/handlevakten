"use strict";
let offset = 20;
const buttonEl = document.getElementById("load-more-products");
buttonEl.addEventListener("click", requestNextBatch);

async function requestNextBatch() {
    const sort = document.getElementById("sort").value;
    if (categoryID) {
        const response = await fetch(`/api/products?offset=${offset}&categoryID=${categoryID}&sort=${encodeURIComponent(sort)}`);
        const products = await response.json();
        appendProducts(products);
        offset += 20;

        // update the url so when reloading category_id is not lost
        const url = new URL(window.location.href);
        url.searchParams.set("categoryID", categoryID)
        window.history.replaceState({}, "", url);
    } else {
        const response = await fetch(`/api/products?offset=${offset}&sort=${encodeURIComponent(sort)}`);
        const products = await response.json();
        appendProducts(products);
        offset += 20;

        // update the url so when reloading category_id is not lost
        const url = new URL(window.location.href);
        url.searchParams.delete("categoryID")
        window.history.replaceState({}, "", url);
    }
}

function appendProducts(products) {
    const articleBox = document.getElementById("article-box");
    for (const product of products) {
        const article = createArticleElement(product);
        articleBox.appendChild(article);
    }

}
