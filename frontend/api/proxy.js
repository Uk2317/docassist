import https from "node:https";
export const config = { api: { bodyParser: false }, maxDuration: 60 };
export default function handler(req, res) {
  let origin;
  try {
    origin = new URL(process.env.BACKEND_URL || "");
    if (
      origin.protocol !== "https:" ||
      origin.username ||
      origin.password ||
      origin.pathname !== "/" ||
      origin.search ||
      origin.hash
    )
      throw new Error("Invalid");
  } catch {
    return res.status(503).json({
      error:
        "Backend is not configured. Set BACKEND_URL to your HTTPS Render service origin.",
    });
  }
  const requested = req.query.path;
  const route = Array.isArray(requested)
    ? requested.join("/")
    : String(requested || "");
  if (!/^[a-z0-9/-]+$/i.test(route))
    return res.status(400).json({ error: "Invalid API route." });
  const headers = {
    ...req.headers,
    host: origin.host,
    "x-forwarded-proto": "https",
  };
  delete headers.connection;
  const upstream = https.request(
    {
      protocol: origin.protocol,
      hostname: origin.hostname,
      port: origin.port || 443,
      path: "/api/" + route,
      method: req.method,
      headers,
      timeout: 50000,
    },
    (response) => {
      res.statusCode = response.statusCode || 502;
      for (const [key, value] of Object.entries(response.headers))
        if (
          !["connection", "transfer-encoding", "keep-alive"].includes(key) &&
          value !== undefined
        )
          res.setHeader(key, value);
      response.pipe(res);
    },
  );
  upstream.on("timeout", () => upstream.destroy(new Error("Backend timeout")));
  upstream.on("error", () => {
    if (!res.headersSent)
      res.status(502).json({ error: "Backend unavailable. Please try again." });
    else res.destroy();
  });
  req.pipe(upstream);
}
