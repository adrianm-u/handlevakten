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

// Confirm before deleting whole wishlist
document.querySelectorAll('.delete-wishlist-form').forEach(form => {
    form.addEventListener('submit', (e) => {
        if (!confirm('Er du sikker på at du vil slette denne ønskelisten?')) {
            e.preventDefault();
        }
    });
});

// Confirm before removing a single item
document.querySelectorAll('.remove-item-button').forEach(button => {
    button.addEventListener('click', (e) => {
        if (!confirm('Fjern produktet fra ønskelisten?')) {
            e.preventDefault();
        }
    });
});

// Validate quantity updates
document.querySelectorAll('.update-quantity-form').forEach(form => {
    form.addEventListener('submit', (e) => {
        const input = form.querySelector('.quantity-input');
        const value = Number(input.value);
        if (!Number.isInteger(value) || value < 1) {
            e.preventDefault();
            alert('Antall må være et helt tall større enn 0.');
        }
    });
});