const wishlistForm = document.getElementById("create-wishlist-form");
const wishlistNameInput = document.getElementById("wishlist_name");
const wishlistNameError = document.getElementById("wishlist-name-error");

if (wishlistForm) {
    wishlistForm.addEventListener("submit", (event) => {
        const wishlistName = wishlistNameInput.value.trim();

        wishlistNameError.textContent = "";

        if (wishlistName.length === 0) {
            event.preventDefault();
            wishlistNameError.textContent = "Ønskelisten må ha et navn.";
            return;
        }

        if (wishlistName.length > 100) {
            event.preventDefault();
            wishlistNameError.textContent = "Navnet kan ikke være lengre enn 100 tegn.";
        }
    });
}