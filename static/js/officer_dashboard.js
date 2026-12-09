import { api } from "./portal.js";

const officer = { id: document.body.dataset.user, name: document.body.dataset.officerName, departmentId: document.body.dataset.department };
let departments = {};
let categories = {};
let entrepreneurs = {};
let industries = {};
let assigned = [];

async function loadAssignments() {
    const records = await api("/api/officer/data");
    ({ departments, categories, entrepreneurs, industries, applications: assigned } = records);
    document.getElementById("officer-department").textContent = departments[officer.departmentId] ?? "";
    refreshApplicationViews();
}

const UNDER_REVIEW = "Under Review";
const AWAITING_INFO = "Additional Info Required";
const statusStyles = {
    Pending: "pending", [UNDER_REVIEW]: "review", Approved: "approved", Rejected: "rejected", [AWAITING_INFO]: "awaiting-info"
};
const verificationStyles = { "Not Verified": "pending", Verified: "approved", Invalid: "rejected" };
const statusCodes = { [UNDER_REVIEW]: "under_review", Approved: "approved", Rejected: "rejected", [AWAITING_INFO]: "additional_info_required" };
const verificationCodes = { "Not Verified": "not_verified", Verified: "verified", Invalid: "invalid" };
const transitions = { Pending: [UNDER_REVIEW], [UNDER_REVIEW]: ["Approved", "Rejected", AWAITING_INFO] };
const remarksLimit = 1000;
const dateFormat = new Intl.DateTimeFormat("en-GB", {
    day: "2-digit", month: "short", year: "numeric", timeZone: "UTC"
});

function isAssigned(application) {
    return application?.officerId === officer.id && categories[application.categoryId]?.departmentId === officer.departmentId;
}

function isProcessed(application) {
    return application.status === "Approved" || application.status === "Rejected";
}

function canEditReview(application) {
    return isAssigned(application) && application.status === UNDER_REVIEW;
}

function requiredDocuments(application) {
    const documents = application.documents ?? [];
    return Object.entries(categories[application.categoryId]?.requiredDocuments ?? {}).map(([id, name]) => ({
        name, record: documents.find(document => document.requirementId === id)
    }));
}

function approvalError(application) {
    const required = requiredDocuments(application);
    if (required.length === 0) return "The required document checklist is unavailable.";
    const missing = required.filter(document => !document.record?.hasFile);
    if (missing.length) return "Valid uploaded files are required for: " + missing.map(document => document.name).join(", ") + ".";
    if (required.some(document => document.record.verification === "Invalid")) {
        return "Resolve invalid required documents before approving.";
    }
    if (required.some(document => document.record.verification !== "Verified")) {
        return "Verify all required documents before approving.";
    }
    return "";
}

function remarksError(remarks, decision) {
    if (remarks.length > remarksLimit) return "Remarks must be 1,000 characters or fewer.";
    if (decision === "Rejected" && !remarks) return "Rejection remarks are required.";
    if (decision === AWAITING_INFO) {
        if (!remarks) return "Remarks are required when requesting additional information.";
        const words = remarks.match(/[\p{L}\p{N}]+/gu) ?? [];
        if (words.length < 2 || words.join("").length < 8) {
            return "Use at least two words and eight letters or numbers to describe the missing information or correction.";
        }
    }
    return "";
}

function transitionError(application, nextStatus, remarks) {
    if (!isAssigned(application)) return "This application is not assigned to you in your department.";
    if (!transitions[application.status]?.includes(nextStatus)) {
        return "This action is unavailable for an application with status " + application.status + ".";
    }
    if (nextStatus === UNDER_REVIEW) return "";
    return remarksError(remarks, nextStatus) || (nextStatus === "Approved" ? approvalError(application) : "");
}

function applicationPath(application) {
    return "/api/officer/applications/" + encodeURIComponent(application.id);
}

async function persist(application, path, method, body) {
    const { application: updated } = await api(applicationPath(application) + path, method, body);
    Object.assign(application, updated);
}

function formatDate(value) {
    return dateFormat.format(new Date(value + "T00:00:00Z"));
}

function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
}

function statusBadge(status) {
    return element("span", status, "status " + statusStyles[status]);
}

const navigation = document.getElementById("officer-navigation");
const menuToggle = document.querySelector(".menu-toggle");
const navLinks = [...navigation.querySelectorAll(".nav-link")];
const sections = [...document.querySelectorAll(".officer-section")];

function setMenuOpen(isOpen) {
    navigation.classList.toggle("is-open", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
}

function showSection(hash, moveFocus = false) {
    const selected = sections.find(section => "#" + section.id === hash) || sections[0];
    sections.forEach(section => { section.hidden = section !== selected; });

    navLinks.forEach(link => {
        const current = link.hash === "#" + selected.id;
        link.classList.toggle("active", current);
        if (current) {
            link.setAttribute("aria-current", "location");
        } else {
            link.removeAttribute("aria-current");
        }
    });

    setMenuOpen(false);
    if (moveFocus) document.getElementById(selected.getAttribute("aria-labelledby")).focus();
}

document.querySelectorAll("#officer-navigation a, [data-section-link]").forEach(link => {
    link.addEventListener("click", event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (location.hash !== link.hash) history.pushState(null, "", link.hash);
        showSection(link.hash, true);
    });
});

window.addEventListener("hashchange", () => showSection(location.hash, true));
menuToggle.addEventListener("click", () => setMenuOpen(menuToggle.getAttribute("aria-expanded") === "false"));
document.querySelector(".sidebar").addEventListener("keydown", event => {
    if (event.key === "Escape" && menuToggle.getAttribute("aria-expanded") === "true") {
        setMenuOpen(false);
        menuToggle.focus();
    }
});

function renderRow(application, showEntrepreneur, showDecisionDate) {
    const row = element("tr");
    const idCell = element("th", application.id);
    idCell.scope = "row";
    row.append(idCell);

    const label = application.status === "Pending" || canEditReview(application) ? "Review" : "View Details";
    const action = element("button", label, "admin-button application-action");
    action.type = "button";
    action.dataset.applicationId = application.id;
    action.setAttribute("aria-label", action.textContent + " " + application.id);

    const values = [
        ...(showEntrepreneur ? [entrepreneurs[application.entrepreneurId].name] : []),
        industries[application.industryId].name,
        categories[application.categoryId].name,
        element("span", formatDate(application.submitted), "date-cell"),
        statusBadge(application.status),
        ...(showDecisionDate ? [application.decided ? element("span", formatDate(application.decided), "date-cell") : "—"] : []),
        action
    ];
    values.forEach(value => {
        const cell = element("td");
        cell.append(value);
        row.append(cell);
    });
    return row;
}

function renderTable(id, records, showEntrepreneur = false) {
    const showDecisionDate = id === "processed-applications";
    document.getElementById(id + "-rows").replaceChildren(...records.map(record => renderRow(record, showEntrepreneur, showDecisionDate)));
    document.getElementById(id + "-empty").hidden = records.length > 0;
}

const search = document.getElementById("officer-search");
const statusFilter = document.getElementById("officer-status");
const searchResults = document.getElementById("assigned-results");

function renderAssigned(announce = false) {
    const query = search.value.trim().toLowerCase();
    const matching = assigned.filter(application => {
        const values = [
            application.id, entrepreneurs[application.entrepreneurId].name,
            industries[application.industryId].name, categories[application.categoryId].name
        ];
        return (!statusFilter.value || application.status === statusFilter.value)
            && values.some(value => value.toLowerCase().includes(query));
    });
    renderTable("assigned", matching, true);
    if (announce) {
        searchResults.textContent = matching.length
            ? matching.length + " matching applications."
            : document.getElementById("assigned-empty").textContent;
    }
}

statusFilter.append(...Object.keys(statusStyles).map(status => new Option(status, status)));
search.addEventListener("input", () => renderAssigned(true));
statusFilter.addEventListener("change", () => renderAssigned(true));

function refreshApplicationViews() {
    const underReview = assigned.filter(application => application.status === UNDER_REVIEW);
    const processed = assigned.filter(isProcessed);
    const counts = {
        assigned: assigned.length,
        pending: assigned.filter(application => application.status === "Pending").length,
        review: underReview.length,
        processed: processed.length,
        awaiting: assigned.filter(application => application.status === AWAITING_INFO).length
    };
    document.querySelectorAll("[data-stat]").forEach(node => { node.textContent = counts[node.dataset.stat]; });
    renderTable("recent", assigned.slice(0, 4));
    renderAssigned();
    renderTable("under-review", underReview);
    renderTable("processed-applications", processed);
}

const dialog = document.querySelector(".officer-dialog");
const reviewView = document.getElementById("review-view");
const reviewBody = document.getElementById("review-body");
const reviewHeading = document.getElementById("review-heading");
const closeReview = document.getElementById("close-review");
const feedback = document.getElementById("review-feedback");
const remarksInput = document.getElementById("remarks-text");
const saveRemarksButton = document.getElementById("save-remarks");
const discardRemarksButton = document.getElementById("discard-remarks");
const confirmationView = document.getElementById("confirmation-view");
const cancelDecisionButton = document.getElementById("cancel-decision");
const confirmDecisionButton = document.getElementById("confirm-decision");
let currentApplication;
let reviewOrigin;
let pendingDecision;
let updating = false;

const decisionCopy = {
    Approved: {
        heading: "Confirm Approval", button: "Confirm Approval",
        description: "Approval is a final decision. The application will become read-only.",
        success: "Application approved."
    },
    Rejected: {
        heading: "Confirm Rejection", button: "Confirm Rejection",
        description: "Rejection is a final decision. The application will become read-only.",
        success: "Application rejected."
    },
    [AWAITING_INFO]: {
        heading: "Request Additional Information", button: "Confirm Request",
        description: "The application will wait for an entrepreneur response. The entrepreneur will receive an in-app notification.",
        success: "Additional information requested."
    }
};

function showFeedback(message, tone = "success") {
    feedback.dataset.tone = tone;
    feedback.textContent = message;
}

function renderDetails(id, fields) {
    const entries = fields.filter(([, value]) => value != null).map(([label, value]) => {
        const entry = element("div");
        const detail = element("dd");
        detail.append(value);
        entry.append(element("dt", label), detail);
        return entry;
    });
    document.getElementById(id).replaceChildren(...entries);
}

function updateVerificationSummary(application) {
    const required = requiredDocuments(application);
    const summary = document.getElementById("verification-summary");
    if (!required.length) {
        summary.textContent = "No required document checklist is available.";
        return;
    }
    const verified = required.filter(({ record }) => record?.verification === "Verified").length;
    const missing = required.filter(({ record }) => !record).map(({ name }) => name);
    summary.textContent = verified + " of " + required.length + " required documents verified."
        + (missing.length ? " Missing from the sample: " + missing.join(", ") + "." : "");
}

function renderDocuments(application, editable) {
    const documents = application.documents ?? [];
    document.getElementById("document-note").textContent = documents.length
        ? "Download attached files to review them. Metadata-only records have no downloadable file."
        : "No supporting documents are available for this application.";
    updateVerificationSummary(application);

    const rows = documents.map(documentRecord => {
        const row = element("li", undefined, "document-record");
        const detail = element("div");
        const badge = element("span", documentRecord.verification, "status " + verificationStyles[documentRecord.verification]);
        detail.append(element("h4", documentRecord.name));
        if (documentRecord.type) detail.append(element("p", "Type: " + documentRecord.type, "review-note"));
        detail.append(badge);
        if (documentRecord.download) {
            const download = element("a", "Download file", "document-download");
            download.href = documentRecord.download;
            detail.append(download);
        } else {
            detail.append(element("p", "Metadata only", "review-note"));
        }
        row.append(detail);

        if (editable) {
            const field = element("div", undefined, "modal-field");
            const select = element("select");
            select.id = "verify-" + documentRecord.id;
            const label = element("label", "Verification");
            label.htmlFor = select.id;
            select.setAttribute("aria-label", documentRecord.name + " verification");
            select.append(...Object.keys(verificationStyles).map(value => new Option(value, value)));
            select.value = documentRecord.verification;
            select.addEventListener("change", async () => {
                if (!dialog.open || currentApplication !== application || pendingDecision || updating) {
                    select.value = documentRecord.verification;
                    return;
                }
                updating = true;
                select.disabled = true;
                try {
                    await persist(application, "/documents/" + encodeURIComponent(documentRecord.id), "PATCH",
                        { verification: verificationCodes[select.value] });
                    documentRecord.verification = application.documents.find(item => item.id === documentRecord.id).verification;
                    badge.textContent = documentRecord.verification;
                    badge.className = "status " + verificationStyles[documentRecord.verification];
                    updateVerificationSummary(application);
                    showFeedback("Document verification saved.");
                } catch (error) {
                    select.value = documentRecord.verification;
                    showFeedback(error.message, "error");
                } finally {
                    updating = false;
                    select.disabled = false;
                    select.focus({ preventScroll: true });
                }
            });
            field.append(label, select);
            row.append(field);
        }
        return row;
    });
    document.getElementById("supporting-documents").replaceChildren(...rows);
}

function showRemarksError(message) {
    const error = document.getElementById("remarks-error");
    error.textContent = message;
    error.hidden = !message;
    if (message) {
        remarksInput.setAttribute("aria-invalid", "true");
    } else {
        remarksInput.removeAttribute("aria-invalid");
    }
}

function refreshRemarksEditor() {
    if (!currentApplication) return;
    const saved = currentApplication.remarks ?? "";
    const changed = remarksInput.value !== saved;
    const draft = remarksInput.value.trim();
    document.getElementById("remarks-state").textContent = changed
        ? "Unsaved changes" : saved ? "Remarks saved" : "No remarks saved";
    document.getElementById("remarks-count").textContent = draft.length + " / " + remarksLimit + " characters";
    saveRemarksButton.disabled = !changed;
    discardRemarksButton.disabled = !changed;
    showRemarksError(remarksError(draft));
}

function renderReview(application) {
    const editable = canEditReview(application);
    const pending = application.status === "Pending";
    const awaiting = application.status === AWAITING_INFO;
    const readOnly = !pending && !editable;
    const category = categories[application.categoryId];
    const entrepreneur = entrepreneurs[application.entrepreneurId];
    const industry = industries[application.industryId];

    reviewHeading.textContent = (readOnly ? "Application Details" : "Review Application") + " · " + application.id;
    renderDetails("application-info", [
        ["Application ID", application.id], ["Approval Type", category.name],
        ["Submission Date", formatDate(application.submitted)], ["Current Status", statusBadge(application.status)],
        ["Responsible Department", departments[category.departmentId]],
        ["Decision Date", application.decided ? formatDate(application.decided) : undefined],
        ["Project description", application.description], ["Resubmission details", application.responseNote]
    ]);
    renderDetails("entrepreneur-info", [
        ["Entrepreneur Name", entrepreneur.name], ["Email", entrepreneur.email], ["Phone Number", entrepreneur.phone]
    ]);
    renderDetails("industry-info", [
        ["Industry Name", industry.name], ["Industry Type", industry.type],
        ["Location", industry.location], ["Registration Number", industry.registrationNumber]
    ]);
    renderDocuments(application, editable);

    document.getElementById("start-review-actions").hidden = !pending;
    document.getElementById("awaiting-response").hidden = !awaiting;
    document.getElementById("draft-remarks").hidden = !editable;
    const recordedRemarks = document.getElementById("recorded-remarks");
    recordedRemarks.hidden = editable;
    recordedRemarks.textContent = pending
        ? "Start the review to add remarks."
        : application.remarks || "No remarks recorded.";
    remarksInput.value = application.remarks ?? "";
    if (editable) refreshRemarksEditor();
    document.getElementById("decision-controls").hidden = !editable;
}

function openReview(application, trigger) {
    currentApplication = application;
    reviewOrigin = { section: trigger.closest(".officer-section"), id: application.id };
    showFeedback("");
    renderReview(application);
    dialog.showModal();
    reviewBody.scrollTop = 0;
    closeReview.focus();
}

function returnToReview() {
    confirmationView.hidden = true;
    reviewView.hidden = false;
    dialog.setAttribute("aria-labelledby", "review-heading");
    dialog.removeAttribute("aria-describedby");
}

function openConfirmation(nextStatus, trigger) {
    if (!dialog.open || updating || pendingDecision || !Object.hasOwn(decisionCopy, nextStatus)) return;
    const remarks = remarksInput.value.trim();
    const error = transitionError(currentApplication, nextStatus, remarks);
    if (error) {
        showFeedback(error, "error");
        const invalidRemarks = remarksError(remarks, nextStatus);
        if (invalidRemarks) {
            showRemarksError(invalidRemarks);
            remarksInput.focus();
        }
        return;
    }

    pendingDecision = { nextStatus, remarks, trigger, scrollTop: reviewBody.scrollTop };
    const copy = decisionCopy[nextStatus];
    document.getElementById("confirmation-heading").textContent = copy.heading;
    document.getElementById("confirmation-application").textContent =
        currentApplication.id + " · " + industries[currentApplication.industryId].name;
    document.getElementById("confirmation-description").textContent = copy.description;
    document.getElementById("confirmation-remarks").hidden = nextStatus !== AWAITING_INFO;
    document.getElementById("confirmation-remarks-text").textContent = nextStatus === AWAITING_INFO ? remarks : "";
    confirmDecisionButton.textContent = copy.button;
    confirmDecisionButton.disabled = false;
    reviewView.hidden = true;
    confirmationView.hidden = false;
    dialog.setAttribute("aria-labelledby", "confirmation-heading");
    dialog.setAttribute("aria-describedby", "confirmation-application confirmation-description");
    confirmationView.querySelector(".modal-body").scrollTop = 0;
    cancelDecisionButton.focus();
}

function cancelDecision() {
    if (!pendingDecision || updating) return;
    const { trigger, scrollTop } = pendingDecision;
    pendingDecision = undefined;
    returnToReview();
    reviewBody.scrollTop = scrollTop;
    trigger.focus({ preventScroll: true });
}

async function confirmDecision() {
    if (!dialog.open || !pendingDecision || updating) return;
    const { nextStatus, remarks, trigger, scrollTop } = pendingDecision;
    updating = true;
    confirmDecisionButton.disabled = true;
    cancelDecisionButton.disabled = true;
    try {
        await persist(currentApplication, "/transition", "POST", { status: statusCodes[nextStatus], remarks });
        refreshApplicationViews();
        returnToReview();
        renderReview(currentApplication);
        showFeedback(decisionCopy[nextStatus].success);
        reviewBody.scrollTop = 0;
        reviewHeading.focus();
    } catch (error) {
        returnToReview();
        showFeedback(error.message, "error");
        reviewBody.scrollTop = scrollTop;
        trigger.focus({ preventScroll: true });
    } finally {
        updating = false;
        pendingDecision = undefined;
        cancelDecisionButton.disabled = false;
    }
}

document.querySelector(".main-content").addEventListener("click", event => {
    const trigger = event.target.closest("button[data-application-id]");
    if (!trigger || dialog.open) return;
    const application = assigned.find(record => record.id === trigger.dataset.applicationId);
    if (isAssigned(application)) openReview(application, trigger);
});

document.getElementById("start-review").addEventListener("click", async () => {
    if (!dialog.open || pendingDecision || updating) return;
    updating = true;
    try {
        await persist(currentApplication, "/transition", "POST", { status: "under_review" });
        refreshApplicationViews();
        renderReview(currentApplication);
        showFeedback("Application review started.");
        reviewHeading.focus();
    } catch (error) {
        showFeedback(error.message, "error");
    } finally {
        updating = false;
    }
});

remarksInput.addEventListener("input", refreshRemarksEditor);
saveRemarksButton.addEventListener("click", async () => {
    if (!dialog.open || pendingDecision || updating) return;
    const text = remarksInput.value.trim();
    const invalid = remarksError(text);
    if (invalid) {
        showRemarksError(invalid);
        remarksInput.focus();
        return;
    }
    updating = true;
    saveRemarksButton.disabled = true;
    try {
        await persist(currentApplication, "/remarks", "PATCH", { remarks: text });
        if (remarksInput.value.trim() === text) remarksInput.value = currentApplication.remarks ?? "";
        showFeedback("Officer remarks saved.");
    } catch (error) {
        showFeedback(error.message, "error");
    } finally {
        updating = false;
        refreshRemarksEditor();
        remarksInput.focus({ preventScroll: true });
    }
});
discardRemarksButton.addEventListener("click", () => {
    if (!dialog.open || pendingDecision || updating || !canEditReview(currentApplication)) return;
    remarksInput.value = currentApplication.remarks ?? "";
    refreshRemarksEditor();
    showFeedback("Unsaved edits discarded.");
    remarksInput.focus({ preventScroll: true });
});
document.querySelectorAll("[data-decision]").forEach(button => {
    button.addEventListener("click", () => openConfirmation(button.dataset.decision, button));
});
cancelDecisionButton.addEventListener("click", cancelDecision);
confirmDecisionButton.addEventListener("click", confirmDecision);

closeReview.addEventListener("click", () => { if (!updating) dialog.close(); });
dialog.addEventListener("keydown", event => {
    if (event.key === "Escape" && (pendingDecision || updating)) {
        event.preventDefault();
        cancelDecision();
    }
});
dialog.addEventListener("cancel", event => {
    if (pendingDecision || updating) {
        event.preventDefault();
        cancelDecision();
    }
});
dialog.addEventListener("close", () => {
    if (dialog.open || !reviewOrigin) return;
    const { section, id } = reviewOrigin;
    const target = [...section.querySelectorAll("[data-application-id]")].find(button => button.dataset.applicationId === id);
    const fallback = document.getElementById(section.getAttribute("aria-labelledby"));
    (target ?? fallback).focus();
    pendingDecision = undefined;
    currentApplication = undefined;
    reviewOrigin = undefined;
    returnToReview();
});

document.querySelectorAll(".main-content [data-officer-name]").forEach(node => { node.textContent = officer.name; });
document.getElementById("officer-avatar").textContent = officer.name.split(" ").map(name => name[0]).join("");
showSection(location.hash);
loadAssignments().catch(error => {
    document.getElementById("officer-load-error").textContent = error.message;
});
