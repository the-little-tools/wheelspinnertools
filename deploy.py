#!/usr/bin/env python3
"""Deploy index.html, robots.txt and sitemap.xml to Cloudflare Pages project wheelspinnertools.

The file contents are fetched from the public GitHub repo inside the Cloudflare
connector code, so push to GitHub first, then run this. Usage: deploy.py [git-ref]
"""
import base64, json, pathlib, subprocess, sys
sys.path.insert(0, "/tmp/pylibs")
import blake3

ref = sys.argv[1] if len(sys.argv) > 1 else "main"
here = pathlib.Path(__file__).parent
FILES = {
    "/index.html": ("index.html", "text/html; charset=utf-8", "html"),
    "/robots.txt": ("robots.txt", "text/plain; charset=utf-8", "txt"),
    "/sitemap.xml": ("sitemap.xml", "application/xml; charset=utf-8", "xml"),
}
spec, manifest = [], {}
for route, (name, ctype, ext) in FILES.items():
    data = (here / name).read_bytes()
    b64 = base64.b64encode(data).decode()
    h = blake3.blake3((b64 + ext).encode()).hexdigest()[:32]
    spec.append({"key": h, "name": name, "contentType": ctype, "size": len(data)})
    manifest[route] = h

code = """
async () => {
  const SPEC = %s;
  const MANIFEST = %s;
  const REF = %s;
  const assets = [];
  for (const f of SPEC) {
    const url = `https://raw.githubusercontent.com/the-little-tools/wheelspinnertools/${REF}/${f.name}`;
    const res = await fetch(url);
    if (!res.ok) return {stage: "fetch", file: f.name, status: res.status};
    const buf = new Uint8Array(await res.arrayBuffer());
    if (buf.length !== f.size) return {stage: "size-mismatch", file: f.name, got: buf.length, want: f.size};
    let bin = "";
    for (let i = 0; i < buf.length; i += 8192) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 8192));
    assets.push({key: f.key, value: btoa(bin), metadata: {contentType: f.contentType}, base64: true});
  }
  const t = await cloudflare.request({method: "GET", path: `/accounts/${accountId}/pages/projects/wheelspinnertools/upload-token`});
  const headers = {Authorization: `Bearer ${t.result.jwt}`, "Content-Type": "application/json"};
  const up = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upload", {method: "POST", headers, body: JSON.stringify(assets)});
  if (!up.ok) return {stage: "upload", status: up.status, body: (await up.text()).slice(0, 500)};
  const uh = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upsert-hashes", {method: "POST", headers, body: JSON.stringify({hashes: Object.values(MANIFEST)})});
  if (!uh.ok) return {stage: "upsert", status: uh.status, body: (await uh.text()).slice(0, 500)};
  const form = new FormData();
  form.append("manifest", JSON.stringify(MANIFEST));
  form.append("branch", "main");
  const dep = await cloudflare.request({method: "POST", path: `/accounts/${accountId}/pages/projects/wheelspinnertools/deployments`, body: form});
  return {stage: "done", id: dep.result.id, url: dep.result.url, environment: dep.result.environment};
}
""" % (json.dumps(spec), json.dumps(manifest), json.dumps(ref))
r = subprocess.run(["/opt/hatch/bin/cloudflare", "execute", "--arguments-json",
                    json.dumps({"code": code})], capture_output=True, text=True, timeout=280)
print(r.stdout[-2000:])
print(r.stderr[-500:], file=sys.stderr)
