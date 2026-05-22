"use strict";
const PRODUCT_PLACEHOLDER_IMAGE = "/static/images/handlevakten_produkt_placeholder.png";

function usePlaceholderIfImageFails(img) {
    img.addEventListener("error", () => {
        img.src = PRODUCT_PLACEHOLDER_IMAGE;
    });
}

// Apply to product images already loaded from HTML
document.querySelectorAll(".product-image").forEach(usePlaceholderIfImageFails);

// Helper function that creates the article elements and returns them
function createArticleElement(product) {
    let article = document.createElement("article");

    let a = document.createElement("a");
    a.href = `/product_page?id=${product.product_id}`;

    let img = document.createElement("img");
    img.classList.add("product-image");
    img.src = product.image_url || PRODUCT_PLACEHOLDER_IMAGE;
    img.alt = product.product_name || "Produktbilde";
    usePlaceholderIfImageFails(img);

    let h3 = document.createElement("h3");
    h3.innerText = `${product.product_name}`;

    let pricesEl = document.createElement("div");
    pricesEl.classList.add("product-prices");

    for (let store of product.prices_at_store) {
        let priceEl = document.createElement("div");
        priceEl.classList.add("product-price");
        let storeImg = document.createElement("img");
        storeImg.classList.add("store-image");
        storeImg.src = store.store_logo || PRODUCT_PLACEHOLDER_IMAGE;
        let spanEl = document.createElement("span")
        spanEl.innerHTML = `${store.price},-`
        priceEl.appendChild(storeImg);
        priceEl.appendChild(spanEl);
        pricesEl.appendChild(priceEl);
    }

    a.appendChild(img);
    a.appendChild(h3);
    a.appendChild(pricesEl);
    article.appendChild(a);

    return article;
}