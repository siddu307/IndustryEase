const menu = document.querySelector(".owner-menu");
const navigation = document.getElementById("owner-navigation");

if (menu && navigation) {
    function expand(open) {
        menu.setAttribute("aria-expanded", String(open));
        navigation.classList.toggle("is-open", open);
    }

    menu.addEventListener("click", () => expand(menu.getAttribute("aria-expanded") === "false"));
    menu.closest("aside").addEventListener("keydown", event => {
        if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
            expand(false);
            menu.focus();
        }
    });
}
