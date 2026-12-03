const form = document.getElementById('form')
const firstname_input = document.getElementById('firstname-input')
const email_input = document.getElementById('email-input')
const password_input = document.getElementById('password-input')
const confirm_password_input = document.getElementById('confirm-password-input')
const error_message = document.getElementById('error-message')
form.addEventListener('submit', (e) => {
    // e.preventDefault() prevent submit

    let errors = []

    if(firstname_input){
        //If we have firstname input then we in the signup
        errors = getSignupFormErrors(firstname_input.value, email_input.value, password_input.value, confirm_password_input.value)
    }
    else{
        //If we dont have firstname input then we are in the login
        errors = getLoginFormErrors(email_input.value, password_input.value)
    }
    if(errors.length > 0){
        e.preventDefault()
        error_message.innerText = errors.join(". ")
    }

})

function getSignupFormErrors(firstname, email, password, confirmPassword){
    let errors = []

    if(firstname === '' || firstname == null){
        errors.push('Firstname is required')
        firstname_input.parentElement.classList.add('incorrect')
    }
     if(email === '' || email == null){
        errors.push('Email is required')
        email_input.parentElement.classList.add('incorrect')
    }
     if(password === '' || password == null){
        errors.push('Password is required')
        password_input.parentElement.classList.add('incorrect')
    }
    if(password.length < 8){
        errors.push('Password must have at least 8 characters')
        password_input.parentElement.classList.add('incorrect')
    }
    if(password !== confirmPassword){
        errors.push('Passwords does not match')
    }

    return errors;

}

function getLoginFormErrors(email, password){
    let errors = []

    if(email === '' || email == null){
        errors.push('Email is required')
        email_input.parentElement.classList.add('incorrect')
    }
    if(password === '' || password == null){
        errors.push('Password is required')
        password_input.parentElement.classList.add('incorrect')
    }

    return errors;
}

const allInputs = [firstname_input, email_input, password_input, confirm_password_input].filter(input => input != null)

allInputs.forEach(input => {
    input.addEventListener('input', () => {
        if(input.parentElement.classList.contains('incorrect')){
            input.parentElement.classList.remove('incorrect')
            error_message.innerText = ''
        }
    })
})

const guardianCheckbox = document.getElementById('guardian-checkbox');
const guardianFields = document.getElementById('guardian-fields');
const guardianEmail = document.getElementById('guardian-email-input');

if (guardianCheckbox && guardianFields && guardianEmail) {
    function updateGuardian() {
        guardianFields.hidden = !guardianCheckbox.checked;
        guardianEmail.required = guardianCheckbox.checked;
        guardianEmail.disabled = !guardianCheckbox.checked;

        if (!guardianCheckbox.checked) {
            guardianEmail.value = '';
        }
    }

    guardianCheckbox.addEventListener('change', updateGuardian);
    updateGuardian();
}