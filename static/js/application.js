import "./owner_navigation.js";
import { api } from "./portal.js";

const form = document.getElementById("applicationForm");

if (form) {
    const settings = JSON.parse(document.getElementById("application-data").textContent);
    const industry = document.getElementById("industryId");
    const approval = document.getElementById("approvalId");
    const draft = document.getElementById("draftButton");
    const submit = form.querySelector("[type='submit']");
    const checklist = document.getElementById("documentChecklist");
    const feedback = document.getElementById("form-feedback");

    function showIndustry() {
        const selected = settings.industries.find(row => row.id === industry.value);
        document.getElementById("industryType").value = selected?.type ?? "";
        document.getElementById("registrationNumber").value = selected?.registration ?? "";
        document.getElementById("industryLocation").value = selected?.location ?? "";
    }

    function showChecklist() {
        const category = settings.categories?.find(row => row.id === approval?.value);
        if (approval) document.getElementById("department").value = category?.department ?? "";
        const requirements = settings.requirements ?? category?.requirements ?? [];
        const empty = document.getElementById("checklist-empty");
        empty.hidden = requirements.length > 0;
        empty.textContent = category ? "No checklist has been configured for this approval." : "Select an approval type to see its checklist.";
        checklist.replaceChildren(...requirements.map(item => {
            const row = document.createElement("div");
            row.className = "form-group";
            const label = document.createElement("label");
            const input = document.createElement("input");
            input.type = "file";
            input.id = input.name = "document_" + item.id;
            input.accept = ".pdf,.png,.jpg,.jpeg";
            input.required = !settings.requirements || item.replaceRequired;
            label.htmlFor = input.id;
            label.textContent = item.name + (input.required ? " *" : " (replacement optional)");
            row.append(label, input);
            return row;
        }));
    }

    if (industry) {
        industry.value = settings.draft.industryId ?? "";
        approval.value = settings.draft.approvalId ?? "";
        form.elements.projectDescription.value = settings.draft.projectDescription ?? "";
        industry.addEventListener("change", showIndustry);
        approval.addEventListener("change", showChecklist);
        showIndustry();
    }
    showChecklist();

    draft?.addEventListener("click", async () => {
        if (submit.disabled || draft.disabled) return;
        draft.disabled = true;
        try {
            await api("/api/entrepreneur/draft", "PUT", {
                industryId: industry.value, approvalId: approval.value, projectDescription: form.elements.projectDescription.value
            });
            feedback.textContent = "Draft saved. Supporting files and the declaration are not part of the draft.";
        } catch (error) {
            feedback.textContent = error.message;
        } finally {
            draft.disabled = false;
        }
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (submit.disabled || draft?.disabled) return;
        submit.disabled = true;
        feedback.textContent = "Submitting application...";
        try {
            const result = await api(form.action, "POST", new FormData(form));
            location.assign(result.redirect);
        } catch (error) {
            feedback.textContent = error.message;
            submit.disabled = false;
        }
    });
}
