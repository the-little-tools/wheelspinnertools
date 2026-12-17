#!/usr/bin/env python3
"""Deploy index.html to Cloudflare Pages project wheelspinnertools (direct upload)."""
import base64, json, pathlib, subprocess, sys
sys.path.insert(0, "/tmp/pylibs")
import blake3

here = pathlib.Path(__file__).parent
data = (here / "index.html").read_bytes()
b64 = base64.b64encode(data).decode()
h = blake3.blake3((b64 + "html").encode()).hexdigest()[:32]
code = """
async () => {
  const HASH = %s;
  const B64 = %s;
  const t = await cloudflare.request({method:"GET", path:`/accounts/${accountId}/pages/projects/wheelspinnertools/upload-token`});
  const headers = {Authorization:`Bearer ${t.result.jwt}`, "Content-Type":"application/json"};
  const up = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upload", {method:"POST", headers, body: JSON.stringify([{key:HASH, value:B64, metadata:{contentType:"text/html; charset=utf-8"}, base64:true}])});
  if (!up.ok) return {stage:"upload", status:up.status, body:(await up.text()).slice(0,500)};
  const uh = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upsert-hashes", {method:"POST", headers, body: JSON.stringify({hashes:[HASH]})});
  if (!uh.ok) return {stage:"upsert", status:uh.status, body:(await uh.text()).slice(0,500)};
  const form = new FormData();
  form.append("manifest", JSON.stringify({"/index.html": HASH}));
  form.append("branch", "main");
  const dep = await cloudflare.request({method:"POST", path:`/accounts/${accountId}/pages/projects/wheelspinnertools/deployments`, body:form});
  return {stage:"done", id:dep.result.id, url:dep.result.url, environment:dep.result.environment};
}
""" % (json.dumps(h), json.dumps(b64))
r = subprocess.run(["/opt/hatch/bin/cloudflare", "execute", "--arguments-json",
                    json.dumps({"code": code})], capture_output=True, text=True, timeout=280)
print(r.stdout[-2000:])
print(r.stderr[-500:], file=sys.stderr)
