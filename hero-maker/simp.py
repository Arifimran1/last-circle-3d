import ctypes as C, numpy as np
from meshoptimizer._loader import lib
f=lib.meshopt_simplifyWithAttributes
U,Fl,S=C.POINTER(C.c_uint),C.POINTER(C.c_float),C.c_size_t
f.argtypes=[U,U,S,Fl,S,S,Fl,S,Fl,S,C.POINTER(C.c_ubyte),S,C.c_float,C.c_uint,Fl]; f.restype=S
def simplify(F,V,at,weights,count,err,options):
    F=np.ascontiguousarray(F,np.uint32).ravel(); V=np.ascontiguousarray(V,np.float32); at=np.ascontiguousarray(at,np.float32); w=np.ascontiguousarray(weights,np.float32); out=np.zeros(len(F),np.uint32); e=C.c_float(0)
    n=f(out.ctypes.data_as(U),F.ctypes.data_as(U),len(F),V.ctypes.data_as(Fl),len(V),12,at.ctypes.data_as(Fl),at.shape[1]*4,w.ctypes.data_as(Fl),at.shape[1],None,int(count),float(err),int(options),C.byref(e)); return out[:n].reshape(-1,3).astype(int)
