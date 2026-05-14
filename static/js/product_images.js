const PRODUCT_PLACEHOLDER_IMAGE = "/static/images/handlevakten_produkt_placeholder.png";

function usePlaceholderIfImageFails(img) {
    img.addEventListener("error", () => {
        img.src = PRODUCT_PLACEHOLDER_IMAGE;
    });
}

// Apply to product images already loaded from HTML
document.querySelectorAll(".product-image").forEach(usePlaceholderIfImageFails);