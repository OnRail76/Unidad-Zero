#!/usr/bin/env python3
"""Optional audio preview using legacy libsidplay 1.x Linux x86_64 C++ ABI.
No external dependency for building the SID binaries themselves. This helper
uses opaque aligned allocations and the default 44100 Hz 16-bit mono config.
"""
import ctypes as c, pathlib, json, wave, array, sys, math
ROOT=pathlib.Path(__file__).resolve().parents[1]
l=c.CDLL('libsidplay.so.1');p=c.c_void_p
def bind(n,rt,args):
 f=getattr(l,n);f.restype=rt;f.argtypes=args;return f
engctor=bind('_ZN9emuEngineC1Ev',None,[p]);tctor=bind('_ZN7sidTuneC1EPKhm',None,[p,p,c.c_ulong]);edtor=bind('_ZN9emuEngineD1Ev',None,[p]);tdtor=bind('_ZN7sidTuneD1Ev',None,[p]);init=bind('_Z20sidEmuInitializeSongR9emuEngineR7sidTunet',c.c_bool,[p,p,c.c_ushort]);fill=bind('_Z16sidEmuFillBufferR9emuEngineR7sidTunePvm',None,[p,p,p,c.c_ulong]);getcfg=bind('_ZN9emuEngine9getConfigER9emuConfig',None,[p,p])
for track in json.loads((ROOT/'Integracion'/'manifest.json').read_text())['PAL']['tracks']:
 f=(ROOT/'SID'/'PAL'/(track['key']+'.sid')).read_bytes();b=c.create_string_buffer(f);eng=c.create_string_buffer(16384);tune=c.create_string_buffer(16384);cfg=c.create_string_buffer(4096)
 engctor(eng);getcfg(eng,cfg);assert int.from_bytes(cfg.raw[:4],'little')==44100 and cfg.raw[4]==16
 tctor(tune,b,len(f));assert init(eng,tune,1),track['key']
 duration=track['seconds']+(0.20 if not track['loop'] else 0);out=c.create_string_buffer(round(duration*44100)*2);fill(eng,tune,out,len(out));samples=array.array('h',out.raw);assert max(samples)>500 and min(samples)<-500
 rms=math.sqrt(sum(x*x for x in samples)/len(samples));print(track['key'],len(samples),min(samples),max(samples),round(rms))
 with wave.open(str(ROOT/'Audio'/(track['key']+'.wav')),'wb') as w:w.setparams((1,2,44100,0,'NONE','not compressed'));w.writeframes(out.raw)
 tdtor(tune);edtor(eng)
