const emailInput = document.getElementById('email');
const firstNameInput = document.getElementById('first_name');
const lastNameInput = document.getElementById('last_name');
const passwordInput = document.getElementById('password');
const registerFormError = document.getElementById('register_form_error');
const submitButton = document.getElementById('submit_button');
const registerForm = document.getElementById('register_form');

let emailIsUnique = false;
let debounceTimer = null;

function isValidEmail(email) {
    const pattern = /^[a-zA-Z0-9._%+-]+@(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}$/;
    return pattern.test(email);
}

function showRegisterFormError(message) {
    registerFormError.textContent = message;
    registerFormError.style.display = 'block';
    submitButton.disabled = true;
    emailIsUnique = false;
}

function clearRegisterFormError() {
    registerFormError.textContent = '';
    registerFormError.style.display = 'none';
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
            clearRegisterFormError();
        } else {
            showRegisterFormError(data.message || 'Epost-adressen er allerede i bruk.');
        }
    } catch (error) {
        showRegisterFormError('Kunne ikke sjekke epost.');
    }
}

function validateEmailField() {
    const email = emailInput.value.trim();

    clearTimeout(debounceTimer);

    if (email === '') {
        showRegisterFormError('Epost-feltet må fylles ut.');
        return;
    }

    if (!isValidEmail(email)) {
        showRegisterFormError('Vennligst skriv inn en gyldig epost-adresse.');
        return;
    }

    debounceTimer = setTimeout(async () => {
        await checkEmailAvailability(email);
    }, 300);
}

emailInput.addEventListener('input', validateEmailField);

registerForm.addEventListener('submit', function (event) {
    const email = emailInput.value.trim();
    const firstName = firstNameInput.value.trim();
    const lastName = lastNameInput.value.trim();
    const password = passwordInput.value.trim();

    if (email === '' || firstName === '' || lastName === '' || password === '') {
        showRegisterFormError('Alle felt må fylles ut!');
        event.preventDefault();
        return;
    }

    if (!isValidEmail(email)) {
        showRegisterFormError('Vennligst skriv inn en gyldig epost-adresse.');
        event.preventDefault();
        return;
    }

    if (password.length < 8) {
        showRegisterFormError('Passordet må ha minst 8 tegn!')
        event.preventDefault();
        return;
    }

    if (!emailIsUnique) {
        showRegisterFormError('Epost-adressen er allerede i bruk.');
        event.preventDefault();
        return;
    }
});
