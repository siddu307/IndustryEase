import "./owner_navigation.js";
import { api } from "./portal.js";

const industryForm = document.getElementById("industry-form");

if (industryForm) {
    const industries = JSON.parse(document.getElementById("industry-data").textContent);
    const title = document.getElementById("industry-form-heading");
    const feedback = document.getElementById("industry-feedback");
    const submit = industryForm.querySelector("[type='submit']");
    let selected;
    let opener;

    function edit(industry, button) {
        selected = industry;
        opener = button;
        title.textContent = industry ? "Edit Industry" : "Add Industry";
        for (const key of ["name", "type", "location", "registration"]) {
            industryForm.elements.namedItem(key).value = industry?.[key] ?? "";
        }
        feedback.textContent = "";
        industryForm.hidden = false;
        industryForm.elements.namedItem("name").focus();
    }

    const add = document.getElementById("new-industry");
    add.addEventListener("click", () => edit(null, add));
    document.querySelectorAll("[data-edit-industry]").forEach(button => {
        button.addEventListener("click", () => edit(industries.find(row => row.id === button.dataset.editIndustry), button));
    });
    document.getElementById("cancel-industry").addEventListener("click", () => {
        if (submit.disabled) return;
        industryForm.hidden = true;
        opener?.focus();
    });
    industryForm.addEventListener("submit", async event => {
        event.preventDefault();
        if (submit.disabled) return;
        submit.disabled = true;
        const url = "/api/entrepreneur/industries" + (selected ? "/" + encodeURIComponent(selected.id) : "");
        try {
            await api(url, selected ? "PATCH" : "POST", Object.fromEntries(new FormData(industryForm)));
            location.reload();
        } catch (error) {
            feedback.textContent = error.message;
            submit.disabled = false;
        }
    });
}
