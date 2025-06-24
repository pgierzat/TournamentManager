const startDateInput = document.getElementById("start_date");
const endDateInput = document.getElementById("end_date");
const regDateInput = document.getElementById("registration_deadline");

// Set today's date as the min for start date
const today = new Date().toISOString().split('T')[0];
startDateInput.setAttribute('min', today);
regDateInput.setAttribute('min', today);
// Update end date min when start date changes
startDateInput.addEventListener('change', function () {
    endDateInput.value = ''; // Clear existing end date
    endDateInput.setAttribute('min', this.value);
    regDateInput.value = '';
    regDateInput.setAttribute('max', this.value);
});