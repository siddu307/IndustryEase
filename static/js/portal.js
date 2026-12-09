export async function api(url, method = "GET", body) {
    const headers = { Accept: "application/json" };
    if (method !== "GET") headers["X-CSRF-Token"] = document.querySelector('meta[name="csrf-token"]').content;
    if (body !== undefined && !(body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
        body = JSON.stringify(body);
    }
    const response = await fetch(url, { method, headers, body });
    const data = await response.json().catch(() => ({}));
    if (response.status === 401) {
        location.assign("/login");
        throw new Error("Sign in to continue.");
    }
    if (!response.ok) throw new Error(data.error || "The request could not be completed. Try again.");
    return data;
}
