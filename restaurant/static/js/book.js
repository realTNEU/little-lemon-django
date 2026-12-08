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
    const bookingList = document.getElementById("booking-list");
    const bookingsDate = document.getElementById("bookings-date");

    // Today's date as YYYY-MM-DD in the visitor's local time zone.
    // (toISOString() would use UTC and can be off by one day.)
    function todayLocal() {
        const now = new Date();
        const month = String(now.getMonth() + 1).padStart(2, "0");
        const day = String(now.getDate()).padStart(2, "0");
        return `${now.getFullYear()}-${month}-${day}`;
    }

    // 13 -> "1:00 PM"
    function formatSlot(hour) {
        const suffix = hour < 12 ? "AM" : "PM";
        return `${((hour - 1) % 12) + 1}:00 ${suffix}`;
    }

    function renderBookings(bookings) {
        bookingList.replaceChildren();

        if (bookings.length === 0) {
            const empty = document.createElement("li");
            empty.className = "empty";
            empty.textContent = "No Booking";
            bookingList.appendChild(empty);
            return;
        }

        bookings
            .slice()
            .sort((a, b) => a.reservation_slot - b.reservation_slot)
            .forEach((booking) => {
                const item = document.createElement("li");
                const time = document.createElement("span");
                time.className = "slot-time";
                time.textContent = formatSlot(booking.reservation_slot);
                const name = document.createElement("span");
                name.textContent = booking.first_name;
                item.append(time, name);
                bookingList.appendChild(item);
            });
    }

    // Fetch the bookings for the chosen date and show them in the list.
    async function loadBookings() {
        const date = dateInput.value;
        bookingsDate.textContent = date || "-";
        if (!date) {
            renderBookings([]);
            return;
        }

        const response = await fetch(`${bookingsUrl}?date=${encodeURIComponent(date)}`, {
            headers: { Accept: "application/json" },
        });
        const bookings = await response.json();

        // Ignore a late response if the date changed while it was loading.
        if (date === dateInput.value) {
            renderBookings(bookings);
        }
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
            await loadBookings();
        } else {
            showMessage("Sorry, the booking could not be saved.", "error");
        }
    }

    dateInput.value = todayLocal();
    dateInput.addEventListener("change", () => {
        showMessage("");
        loadBookings();
    });
    form.addEventListener("submit", submitBooking);
    loadBookings();
})();
