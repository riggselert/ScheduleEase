document.addEventListener("DOMContentLoaded", function () {
    const forms = document.querySelectorAll("form[data-validate]");

    forms.forEach(function (form) {
        form.setAttribute("novalidate", "true");

        form.addEventListener("submit", function (event) {
            let isValid = true;

            const requiredFields = form.querySelectorAll("[required]");

            requiredFields.forEach(function (field) {
                field.setCustomValidity("");

                if (!field.value.trim()) {
                    field.setCustomValidity("Please complete this field.");
                    isValid = false;
                } else if (
                    field.type === "email" &&
                    !field.checkValidity()
                ) {
                    field.setCustomValidity("Please enter a valid email address.");
                    isValid = false;
                }
            });

            if (!isValid) {
                event.preventDefault();

                const firstInvalidField = form.querySelector(":invalid");

                if (firstInvalidField) {
                    firstInvalidField.reportValidity();
                    firstInvalidField.focus();
                }
            }
        });

        form.querySelectorAll("[required]").forEach(function (field) {
            field.addEventListener("input", function () {
                field.setCustomValidity("");
            });
        });
    });
});