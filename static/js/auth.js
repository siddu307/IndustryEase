document.querySelectorAll("[data-password]").forEach(button => {
    button.addEventListener("click", () => {
        const input = document.getElementById(button.dataset.password);
        const reveal = input.type === "password";
        input.type = reveal ? "text" : "password";
        button.textContent = reveal ? "Hide password" : "Show password";
        button.setAttribute("aria-pressed", String(reveal));
    });
});
