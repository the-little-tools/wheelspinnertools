#!/usr/bin/env python3
"""Deploy index.html, robots.txt and sitemap.xml to Cloudflare Pages project wheelspinnertools."""
import base64, json, pathlib, subprocess, sys
sys.path.insert(0, "/tmp/pylibs")
import blake3

here = pathlib.Path(__file__).parent
FILES = {
    "/index.html": ("index.html", "text/html; charset=utf-8", "html"),
    "/robots.txt": ("robots.txt", "text/plain; charset=utf-8", "txt"),
    "/sitemap.xml": ("sitemap.xml", "application/xml; charset=utf-8", "xml"),
}
assets, manifest = [], {}
for route, (name, ctype, ext) in FILES.items():
    data = (here / name).read_bytes()
    b64 = base64.b64encode(data).decode()
    h = blake3.blake3((b64 + ext).encode()).hexdigest()[:32]
    assets.append({"key": h, "value": b64, "metadata": {"contentType": ctype}, "base64": True})
    manifest[route] = h

code = """
async () => {
  const ASSETS = %s;
  const MANIFEST = %s;
  const t = await cloudflare.request({method:"GET", path:`/accounts/${accountId}/pages/projects/wheelspinnertools/upload-token`});
  const headers = {Authorization:`Bearer ${t.result.jwt}`, "Content-Type":"application/json"};
  const up = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upload", {method:"POST", headers, body: JSON.stringify(ASSETS)});
  if (!up.ok) return {stage:"upload", status:up.status, body:(await up.text()).slice(0,500)};
  const uh = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upsert-hashes", {method:"POST", headers, body: JSON.stringify({hashes:Object.values(MANIFEST)})});
  if (!uh.ok) return {stage:"upsert", status:uh.status, body:(await uh.text()).slice(0,500)};
  const form = new FormData();
  form.append("manifest", JSON.stringify(MANIFEST));
  form.append("branch", "main");
  const dep = await cloudflare.request({method:"POST", path:`/accounts/${accountId}/pages/projects/wheelspinnertools/deployments`, body:form});
  return {stage:"done", id:dep.result.id, url:dep.result.url, environment:dep.result.environment};
}
""" % (json.dumps(assets), json.dumps(manifest))
r = subprocess.run(["/opt/hatch/bin/cloudflare", "execute", "--arguments-json",
                    json.dumps({"code": code})], capture_output=True, text=True, timeout=280)
print(r.stdout[-2000:])
print(r.stderr[-500:], file=sys.stderr)
