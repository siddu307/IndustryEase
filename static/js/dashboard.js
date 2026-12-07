
function showMessage(message) {
    alert(message);
}

// Highlight the selected sidebar navigation item
const navigationLinks = document.querySelectorAll(".nav-link");

navigationLinks.forEach(link => {
    link.addEventListener("click", function () {
        navigationLinks.forEach(item => {
            item.classList.remove("active");
        });

        this.classList.add("active");
    });
});

// Display dashboard welcome message
document.addEventListener("DOMContentLoaded", function () {
    console.log("IndustryEase Entrepreneur Dashboard loaded successfully.");
});
