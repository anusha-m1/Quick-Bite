document.querySelectorAll('.food-card button').forEach(button => {
    button.addEventListener('click', () => {
        const foodId = button.getAttribute('data-food-id'); // Get the food ID from the button
        fetch(`/add-to-cart/${foodId}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCSRFToken(), // Include CSRF token
                'Content-Type': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.message) {
                alert(data.message); // Show success message
            }
        })
        .catch(error => console.error('Error:', error));
    });
});

// Helper function to get CSRF token
function getCSRFToken() {
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        const [name, value] = cookie.trim().split('=');
        if (name === 'csrftoken') {
            return value;
        }
    }
    return '';
}