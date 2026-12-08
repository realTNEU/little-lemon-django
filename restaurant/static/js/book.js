(function () {
    "use strict";

    const form = document.getElementById("booking-form");
    if (!form) {
        return;
    }

    const bookingsUrl = form.dataset.bookingsUrl;
    const nameInput = document.getElementById("first_name");
    const dateInput = document.getElementById("reservation_date");
    const slotSelect = document.getElementById("reservation_slot");
    const submitButton = document.getElementById("booking-submit");
    const message = document.getElementById("form-message");
    const csrfToken = form.querySelector("[name=csrfmiddlewaretoken]").value;

    // Today's date as YYYY-MM-DD in the visitor's local time zone.
    // (toISOString() would use UTC and can be off by one day.)
    function todayLocal() {
        const now = new Date();
        const month = String(now.getMonth() + 1).padStart(2, "0");
        const day = String(now.getDate()).padStart(2, "0");
        return `${now.getFullYear()}-${month}-${day}`;
    }

    function showMessage(text, type) {
        message.textContent = text;
        message.className = "form-message" + (type ? " " + type : "");
    }

    async function submitBooking(event) {
        event.preventDefault();

        const payload = {
            first_name: nameInput.value.trim(),
            reservation_date: dateInput.value,
            reservation_slot: Number(slotSelect.value),
        };

        if (!payload.first_name || !payload.reservation_date) {
            showMessage("Please enter your first name and a date.", "error");
            return;
        }

        submitButton.disabled = true;
        const response = await fetch(bookingsUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken,
            },
            body: JSON.stringify(payload),
        });
        submitButton.disabled = false;

        if (response.ok) {
            showMessage(`Thanks ${payload.first_name}, your table is booked.`, "success");
            nameInput.value = "";
        } else {
            showMessage("Sorry, the booking could not be saved.", "error");
        }
    }

    dateInput.value = todayLocal();
    form.addEventListener("submit", submitBooking);
})();
