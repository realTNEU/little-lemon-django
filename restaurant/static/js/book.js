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

    // Grey out and disable the slots that are already taken on this date,
    // so the same date and time cannot be booked twice.
    function updateSlotAvailability(bookings) {
        const booked = new Set(bookings.map((b) => String(b.reservation_slot)));

        Array.from(slotSelect.options).forEach((option) => {
            const isBooked = booked.has(option.value);
            option.disabled = isBooked;
            option.classList.toggle("booked", isBooked);
            option.textContent =
                formatSlot(Number(option.value)) + (isBooked ? " (booked)" : "");
        });

        // Move the selection off a slot that has just become unavailable.
        if (slotSelect.selectedOptions[0] && slotSelect.selectedOptions[0].disabled) {
            const firstFree = Array.from(slotSelect.options).find((o) => !o.disabled);
            slotSelect.value = firstFree ? firstFree.value : "";
        }

        const fullyBooked = Array.from(slotSelect.options).every((o) => o.disabled);
        submitButton.disabled = fullyBooked;
        if (fullyBooked && !message.classList.contains("success")) {
            showMessage("This date is fully booked. Please choose another date.", "error");
        }
    }

    // Read a JSON error message from a failed response, if there is one.
    async function errorFromResponse(response) {
        try {
            const data = await response.json();
            if (data.errors) {
                return Object.values(data.errors).join(" ");
            }
            if (data.error) {
                return data.error;
            }
        } catch (err) {
            // Not JSON (for example a CSRF failure page); fall through.
        }
        if (response.status === 403) {
            return "Your session has expired. Please reload the page and try again.";
        }
        return `Something went wrong (HTTP ${response.status}).`;
    }

    // Fetch the bookings for the chosen date, show them in the list and
    // update which slots can still be chosen.
    async function loadBookings() {
        const date = dateInput.value;
        bookingsDate.textContent = date || "-";
        if (!date) {
            renderBookings([]);
            updateSlotAvailability([]);
            return;
        }

        try {
            const response = await fetch(`${bookingsUrl}?date=${encodeURIComponent(date)}`, {
                headers: { Accept: "application/json" },
            });
            if (!response.ok) {
                throw new Error(await errorFromResponse(response));
            }
            const bookings = await response.json();

            // Ignore a late response if the date changed while it was loading.
            if (date === dateInput.value) {
                renderBookings(bookings);
                updateSlotAvailability(bookings);
            }
        } catch (err) {
            bookingList.replaceChildren();
            const item = document.createElement("li");
            item.className = "empty";
            item.textContent = "Could not load bookings.";
            bookingList.appendChild(item);
            showMessage(`Could not load bookings: ${err.message}`, "error");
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
        if (!slotSelect.value || slotSelect.selectedOptions[0].disabled) {
            showMessage("Please choose a time that is still available.", "error");
            return;
        }

        submitButton.disabled = true;
        showMessage("Saving your booking...");
        try {
            const response = await fetch(bookingsUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    Accept: "application/json",
                    "X-CSRFToken": csrfToken,
                },
                body: JSON.stringify(payload),
            });

            if (response.ok) {
                showMessage(
                    `Thanks ${payload.first_name}, your table is booked for ` +
                        `${formatSlot(payload.reservation_slot)} on ${payload.reservation_date}.`,
                    "success"
                );
                nameInput.value = "";
            } else {
                showMessage(await errorFromResponse(response), "error");
            }
        } catch (err) {
            showMessage("Network error: the booking could not be sent. Please try again.", "error");
        } finally {
            submitButton.disabled = false;
            // Refresh in every case: after a 409 this greys out the slot
            // someone else has just taken.
            await loadBookings();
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
