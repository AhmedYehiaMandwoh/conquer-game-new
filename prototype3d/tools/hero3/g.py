import json,struct,numpy as np
T={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; N={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4,"MAT4":16}
class G:
    def __init__(s,p):
        f=open(p,"rb"); f.read(12); n,_=struct.unpack("<II",f.read(8)); s.j=json.loads(f.read(n)); n,_=struct.unpack("<II",f.read(8)); s.b=f.read(n)
    def acc(s,i):
        a=s.j["accessors"][i]; v=s.j["bufferViews"][a["bufferView"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); t=np.dtype(T[a["componentType"]]); k=N[a["type"]]; st=v.get("byteStride",0)
        if st and st!=t.itemsize*k: return np.lib.stride_tricks.as_strided(np.frombuffer(s.b,t,offset=o,count=1+0*a["count"]),(a["count"],k),(st,t.itemsize)).copy()
        return np.frombuffer(s.b,t,a["count"]*k,o).reshape(-1,k).copy()
    def view(s,i): v=s.j["bufferViews"][i]; o=v.get("byteOffset",0); return s.b[o:o+v["byteLength"]]
