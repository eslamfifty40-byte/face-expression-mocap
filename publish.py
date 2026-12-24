import base64, hashlib, json, subprocess, os
base=os.path.expanduser('~/workspace/face-expression-mocap')
files=[('/index.html','index.html','text/html; charset=utf-8')]+[
  (f'/head.glb.part{i}',f'head.glb.part{i}','application/octet-stream') for i in range(1,65)]
manifest={p:hashlib.sha256(open(os.path.join(base,n),'rb').read()).hexdigest()[:32] for p,n,c in files}
def run(code,label):
    for attempt in range(2):
        try:
            r=subprocess.run(['/opt/hatch/bin/cloudflare','execute','--arguments-json',json.dumps({'code':code})],
                             capture_output=True,text=True,timeout=150)
            ok='200' in r.stdout and ('status' in r.stdout)
            print(label,'OK' if ok else r.stdout[-300:],flush=True)
            if ok: return r.stdout
        except subprocess.TimeoutExpired:
            print(label,'timeout',flush=True)
    return ''
for path,name,ctype in files[19:]:
    data=open(os.path.join(base,name),'rb').read(); h=manifest[path]
    b64=base64.b64encode(data).decode()
    code=f'''async () => {{
      const tok = await cloudflare.request({{method:"GET", path:`/accounts/${{accountId}}/pages/projects/face-expression-mocap/upload-token`}});
      const up = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upload", {{
        method:"POST",
        headers:{{"Authorization":"Bearer "+tok.result.jwt, "Content-Type":"application/json"}},
        body: JSON.stringify([{{key:"{h}", value:"{b64}", metadata:{{contentType:"{ctype}"}}, base64:true}}])
      }});
      return {{file:"{path}", status:up.status}};
    }}'''
    run(code,path)
headers=open(os.path.join(base,'_headers')).read()
code=f'''async () => {{
  const manifest = {json.dumps(manifest)};
  const tok = await cloudflare.request({{method:"GET", path:`/accounts/${{accountId}}/pages/projects/face-expression-mocap/upload-token`}});
  const upsert = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upsert-hashes", {{
    method:"POST",
    headers:{{"Authorization":"Bearer "+tok.result.jwt, "Content-Type":"application/json"}},
    body: JSON.stringify({{hashes:Object.values(manifest)}})
  }});
  const form = new FormData();
  form.append("manifest", JSON.stringify(manifest));
  form.append("_headers", new Blob([{json.dumps(headers)}], {{type:"text/plain"}}), "_headers");
  form.append("branch", "main");
  form.append("commit_message", "v2.0.0 real 3D head ARKit morphs, no photo mode");
  const dep = await cloudflare.request({{method:"POST", path:`/accounts/${{accountId}}/pages/projects/face-expression-mocap/deployments`, body:form}});
  return {{status:200, upsertStatus:upsert.status, deploymentId:dep.result?.id, url:dep.result?.url,
           environment:dep.result?.environment, stage:dep.result?.latest_stage}};
}}'''
print(run(code,'DEPLOY'),flush=True)
print('DONE',flush=True)
