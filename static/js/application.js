
const applicationForm = document.getElementById("applicationForm");
const documentInput = document.getElementById("documents");
const fileList = document.getElementById("fileList");
const draftButton = document.getElementById("draftButton");

// Display selected document names
documentInput.addEventListener("change", function () {
    const files = Array.from(this.files);

    if (files.length === 0) {
        fileList.textContent = "No files selected";
        return;
    }

    fileList.innerHTML = files
        .map(file => `<p>✓ ${file.name}</p>`)
        .join("");
});

// Save application as draft
draftButton.addEventListener("click", function () {
    const formData = new FormData(applicationForm);

    const draft = {
        industryName: formData.get("industryName"),
        industryType: formData.get("industryType"),
        registrationNumber: formData.get("registrationNumber"),
        industryLocation: formData.get("industryLocation"),
        approvalType: formData.get("approvalType"),
        department: formData.get("department"),
        projectDescription: formData.get("projectDescription")
    };

    localStorage.setItem("industryEaseDraft", JSON.stringify(draft));

    alert("Application saved as draft successfully!");
});

// Submit application
applicationForm.addEventListener("submit", function (event) {
    event.preventDefault();

    if (!applicationForm.checkValidity()) {
        applicationForm.reportValidity();
        return;
    }

    alert("Application submitted successfully!");

    applicationForm.reset();
    fileList.textContent = "No files selected";
});

// Load previously saved draft
document.addEventListener("DOMContentLoaded", function () {
    const savedDraft = localStorage.getItem("industryEaseDraft");

    if (!savedDraft) return;

    const draft = JSON.parse(savedDraft);

    Object.keys(draft).forEach(key => {
        const field = document.getElementById(key);

        if (field) {
            field.value = draft[key] || "";
        }
    });
});
