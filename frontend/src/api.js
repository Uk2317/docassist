let csrfToken = "";
export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.method && options.method !== "GET")
    headers.set("X-CSRFToken", csrfToken);
  const r = await fetch(path, {
    ...options,
    headers,
    credentials: "same-origin",
  });
  let data;
  try {
    data = await r.json();
  } catch {
    throw Error("Unable to reach the server. Please try again.");
  }
  if (data.csrf_token) csrfToken = data.csrf_token;
  if (!r.ok) throw Error(data.error || "Something went wrong.");
  return data;
}
