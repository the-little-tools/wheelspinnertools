#!/usr/bin/env python3
"""Deploy index.html, robots.txt and sitemap.xml to Cloudflare Pages project wheelspinnertools.

File contents are gzip+base64 embedded in the connector code (plain base64 of
index.html exceeds the OS argument-length limit) and decompressed there.
"""
import base64, gzip, json, pathlib, subprocess, sys
sys.path.insert(0, "/tmp/pylibs")
import blake3

here = pathlib.Path(__file__).parent
FILES = {
    "/index.html": ("index.html", "text/html; charset=utf-8", "html"),
    "/robots.txt": ("robots.txt", "text/plain; charset=utf-8", "txt"),
    "/sitemap.xml": ("sitemap.xml", "application/xml; charset=utf-8", "xml"),
    "/sw.js": ("sw.js", "application/javascript; charset=utf-8", "js"),
    "/about.html": ("about.html", "text/html; charset=utf-8", "html"),
    "/how-to-use.html": ("how-to-use.html", "text/html; charset=utf-8", "html"),
    "/privacy.html": ("privacy.html", "text/html; charset=utf-8", "html"),
}
for hf in here.glob("*.html"):
    if hf.name != "index.html":
        FILES[f"/{hf.name}"] = (hf.name, "text/html; charset=utf-8", "html")
for kf in here.glob("*.txt"):
    if kf.name != "robots.txt":
        FILES[f"/{kf.name}"] = (kf.name, "text/plain; charset=utf-8", "txt")
for jf in sorted((here / "lang").glob("*.json")):
    FILES[f"/lang/{jf.name}"] = (f"lang/{jf.name}", "application/json; charset=utf-8", "json")
spec, manifest = [], {}
for route, (name, ctype, ext) in FILES.items():
    data = (here / name).read_bytes()
    b64 = base64.b64encode(data).decode()
    h = blake3.blake3((b64 + ext).encode()).hexdigest()[:32]
    spec.append({"key": h, "name": name, "contentType": ctype, "size": len(data),
                 "gz": base64.b64encode(gzip.compress(data, 9)).decode()})
    manifest[route] = h

headers_text = (here / "_headers").read_text() if (here / "_headers").exists() else ""
def run_execute(spec_chunk, manifest_or_none):
    code = """
async () => {
  const SPEC = %s;
  const MANIFEST = %s;
  const HEADERS = %s;
  const assets = [];
  for (const f of SPEC) {
    const gz = Uint8Array.from(atob(f.gz), c => c.charCodeAt(0));
    const stream = new Blob([gz]).stream().pipeThrough(new DecompressionStream("gzip"));
    const buf = new Uint8Array(await new Response(stream).arrayBuffer());
    if (buf.length !== f.size) return {stage: "size-mismatch", file: f.name, got: buf.length, want: f.size};
    let bin = "";
    for (let i = 0; i < buf.length; i += 8192) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 8192));
    assets.push({key: f.key, value: btoa(bin), metadata: {contentType: f.contentType}, base64: true});
  }
  const t = await cloudflare.request({method: "GET", path: `/accounts/${accountId}/pages/projects/wheelspinnertools/upload-token`});
  const headers = {Authorization: `Bearer ${t.result.jwt}`, "Content-Type": "application/json"};
  const up = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upload", {method: "POST", headers, body: JSON.stringify(assets)});
  if (!up.ok) return {stage: "upload", status: up.status, body: (await up.text()).slice(0, 500)};
  const uh = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upsert-hashes", {method: "POST", headers, body: JSON.stringify({hashes: assets.map(a => a.key)})});
  if (!uh.ok) return {stage: "upsert", status: uh.status, body: (await uh.text()).slice(0, 500)};
  if (!MANIFEST) return {stage: "uploaded", count: assets.length};
  const form = new FormData();
  form.append("manifest", JSON.stringify(MANIFEST));
  form.append("branch", "main");
  form.append("_headers", HEADERS); form.append("headers", HEADERS);
  const dep = await cloudflare.request({method: "POST", path: `/accounts/${accountId}/pages/projects/wheelspinnertools/deployments`, body: form});
  return {stage: "done", id: dep.result.id, url: dep.result.url, environment: dep.result.environment};
}
""" % (json.dumps(spec_chunk), json.dumps(manifest_or_none), json.dumps(headers_text))
    r = subprocess.run(["/opt/hatch/bin/cloudflare", "execute", "--arguments-json",
                        json.dumps({"code": code})], capture_output=True, text=True, timeout=280)
    print(r.stdout[-2000:])
    print(r.stderr[-500:], file=sys.stderr)
    if "done" not in r.stdout and "uploaded" not in r.stdout:
        sys.exit(1)

# chunk by approximate embedded size to stay under OS argument limit
chunks, cur, size = [], [], 0
for item in spec:
    n = len(item["gz"]) + 200
    if cur and size + n > 70000:
        chunks.append(cur); cur, size = [], 0
    cur.append(item); size += n
if cur:
    chunks.append(cur)
for i, chunk in enumerate(chunks):
    run_execute(chunk, manifest if i == len(chunks) - 1 else None)
