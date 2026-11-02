import http from "node:http";
import { Readable } from "node:stream";

const upstreamOrigin = process.env.UPSTREAM_ORIGIN;
const publicOrigin = process.env.PUBLIC_ORIGIN;
const proxyToken = process.env.PROXY_SHARED_SECRET;
if (!upstreamOrigin || !publicOrigin || !proxyToken) {
  throw new Error("UPSTREAM_ORIGIN, PUBLIC_ORIGIN and PROXY_SHARED_SECRET are required");
}

const upstream = new URL(upstreamOrigin);
const publicUrl = new URL(publicOrigin);
if (upstream.protocol !== "https:" || publicUrl.protocol !== "https:") {
  throw new Error("Both origins must use HTTPS");
}

const requestHeaders = ["accept", "authorization", "content-type", "cookie", "if-match", "if-none-match", "x-csrf-token"];
const responseHeaders = ["cache-control", "content-type", "etag", "last-modified", "retry-after", "www-authenticate"];

const server = http.createServer(async (req, res) => {
  const path = new URL(req.url ?? "/", publicUrl);
  if (path.pathname === "/healthz") {
    res.writeHead(200, { "content-type": "text/plain" }).end("ok");
    return;
  }
  if (!path.pathname.startsWith("/api/")) {
    res.writeHead(404).end();
    return;
  }
  if (req.headers.origin && req.headers.origin !== publicUrl.origin) {
    res.writeHead(403).end("Cross-origin request rejected");
    return;
  }

  const target = new URL(path.pathname + path.search, upstream);
  const headers = new Headers();
  for (const name of requestHeaders) {
    if (req.headers[name]) headers.set(name, req.headers[name]);
  }
  if (req.headers.origin) headers.set("origin", upstream.origin);
  headers.set("accept-encoding", "identity");
  headers.set("x-fraudtriage-proxy", proxyToken);

  try {
    const hasBody = !["GET", "HEAD"].includes(req.method ?? "GET");
    const response = await fetch(target, {
      method: req.method,
      headers,
      body: hasBody ? req : undefined,
      duplex: hasBody ? "half" : undefined,
      redirect: "manual",
      signal: AbortSignal.timeout(60000),
    });
    const outgoing = {};
    for (const name of responseHeaders) {
      if (response.headers.has(name)) outgoing[name] = response.headers.get(name);
    }
    const cookies = response.headers.getSetCookie();
    if (cookies.length) outgoing["set-cookie"] = cookies;
    const location = response.headers.get("location");
    if (location) {
      const redirect = new URL(location, upstream);
      if (redirect.origin === upstream.origin) {
        outgoing.location = publicUrl.origin + redirect.pathname + redirect.search + redirect.hash;
      }
    }
    outgoing["cache-control"] = "no-store";
    res.writeHead(response.status, outgoing);
    if (response.body && req.method !== "HEAD") Readable.fromWeb(response.body).pipe(res);
    else res.end();
  } catch {
    res.writeHead(502, { "content-type": "text/plain", "cache-control": "no-store" }).end("Upstream unavailable");
  }
});

server.listen(Number(process.env.PORT ?? 8080), "0.0.0.0");
