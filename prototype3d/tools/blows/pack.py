# pack.py IN.glb OUT.glb : keeps only the bones and the six blows of a whole hero file, so the game's hero.glb stays as it is
import sys,json,struct,numpy as np
KEEP=("attack1","attack2","attack3","jab","sweep","slam","pillar","whirl","thrust","heaven","plant","crawl")
if len(sys.argv)>3: KEEP=tuple(sys.argv[3].split(","))          # another list of moves, for another weapon
d=open(sys.argv[1],"rb").read(); n=struct.unpack("<I",d[12:16])[0]; J=json.loads(d[20:20+n]); B=d[28+n:]
blob=bytearray(); views=[]; acc=[]; seen={}
def take(i):
    if i in seen: return seen[i]
    a=dict(J["accessors"][i]); v=J["bufferViews"][a["bufferView"]]; w={"SCALAR":1,"VEC3":3,"VEC4":4,"MAT4":16}[a["type"]]; size=w*{5126:4,5123:2,5125:4,5121:1}[a["componentType"]]
    o=v.get("byteOffset",0)+a.get("byteOffset",0); st=v.get("byteStride",size); raw=b"".join(B[o+k*st:o+k*st+size] for k in range(a["count"]))
    while len(blob)%4: blob.append(0)
    views.append({"buffer":0,"byteOffset":len(blob),"byteLength":len(raw)}); blob.extend(raw); a["bufferView"]=len(views)-1; a.pop("byteOffset",None); acc.append(a); seen[i]=len(acc)-1; return seen[i]
def put(arr,ct,kind):
    while len(blob)%4: blob.append(0)
    raw=arr.tobytes(); views.append({"buffer":0,"byteOffset":len(blob),"byteLength":len(raw)}); blob.extend(raw); a={"bufferView":len(views)-1,"componentType":ct,"count":len(arr),"type":kind}
    if kind=="VEC3": a["min"],a["max"]=arr.min(0).tolist(),arr.max(0).tolist()
    acc.append(a); return len(acc)-1
an=[]
for a in J["animations"]:
    if a["name"] in KEEP: an.append({"name":a["name"],"channels":a["channels"],"samplers":[{**s,"input":take(s["input"]),"output":take(s["output"])} for s in a["samplers"]]})
sk=[{**s,"inverseBindMatrices":take(s["inverseBindMatrices"])} for s in J["skins"]]
# one speck of a triangle on the bones: without a skin in use there is no skeleton
tri={"POSITION":put(np.array([[0,0,0],[.001,0,0],[0,.001,0]],np.float32),5126,"VEC3"),"JOINTS_0":put(np.zeros((3,4),np.uint16),5123,"VEC4"),"WEIGHTS_0":put(np.array([[1,0,0,0]]*3,np.float32),5126,"VEC4")}
first=True
for q in J["nodes"]:
    if "mesh" in q:
        q.pop("mesh")
        if first: q["mesh"]=0; first=False
        else: q.pop("skin",None)
while len(blob)%4: blob.append(0)
O={"asset":J["asset"],"scene":J["scene"],"scenes":J["scenes"],"nodes":J["nodes"],"animations":an,"skins":sk,"meshes":[{"name":"speck","primitives":[{"attributes":tri}]}],"accessors":acc,"bufferViews":views,"buffers":[{"byteLength":len(blob)}]}
js=json.dumps(O,separators=(",",":")).encode(); js+=b" "*(-len(js)%4)
open(sys.argv[2],"wb").write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(blob))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(blob),0x004E4942)+bytes(blob)); print(len(blob),[a["name"] for a in an])
