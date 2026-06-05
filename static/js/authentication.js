const emailInput = document.getElementById('email');
const emailError = document.getElementById('email_error');
const submitButton = document.getElementById('submit_button');
const registerForm = document.getElementById('register_form');

let emailIsUnique = false;
let debounceTimer = null;

function isValidEmail(email) {
    const pattern = /^[a-zA-Z0-9._%+-]+@(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}$/;
    return pattern.test(email);
}

function showEmailError(message) {
    emailError.textContent = message;
    emailError.style.display = 'block';
    submitButton.disabled = true;
    emailIsUnique = false;
}

function clearEmailError() {
    emailError.textContent = '';
    emailError.style.display = 'none';
    submitButton.disabled = false;
    emailIsUnique = true;
}

async function checkEmailAvailability(email) {
    try {
        const response = await fetch(`/api/users/email-availability?email=${encodeURIComponent(email)}`);

        if (!response.ok) {
            throw new Error('Server error');
        }

        const data = await response.json();

        if (data.available) {
            clearEmailError();
        } else {
            showEmailError(data.message || 'Epost-adressen er allerede i bruk.');
        }
    } catch (error) {
        showEmailError('Kunne ikke sjekke epost.');
    }
}

function validateEmailField() {
    const email = emailInput.value.trim();

    clearTimeout(debounceTimer);

    if (email === '') {
        showEmailError('Epost-feltet må fylles ut.');
        return;
    }

    if (!isValidEmail(email)) {
        showEmailError('Vennligst skriv inn en gyldig epost-adresse.');
        return;
    }

    debounceTimer = setTimeout(async () => {
        await checkEmailAvailability(email);
    }, 300);
}

emailInput.addEventListener('input', validateEmailField);

registerForm.addEventListener('submit', function (event) {
    const email = emailInput.value.trim();

    if (email === '') {
        showEmailError('Epost-feltet må fylles ut.');
        event.preventDefault();
        return;
    }

    if (!isValidEmail(email)) {
        showEmailError('Vennligst skriv inn en gyldig epost-adresse.');
        event.preventDefault();
        return;
    }

    if (!emailIsUnique) {
        showEmailError('Epost-adressen er allerede i bruk.');
        event.preventDefault();
        return;
    }
});
