"""Validate the bounded actor/motion interchange, without background3D arrays."""
import struct
import numpy as np

def validate(data):
    if len(data)<72 or data[:8]!=b'FHACTOR1':raise ValueError('Wrong actor header')
    nf,nv,nt,na=struct.unpack_from('<4I',data,8)
    if nf!=75 or not 10<=nv<=2880 or nt>5760 or na!=10:raise ValueError('Actor pilot bounds changed')
    expected=72+nt*6+nv+nf*(21+nv*7)
    if len(data)!=expected:raise ValueError('Actor stream length mismatch')
    values=np.array(struct.unpack_from('<6d',data,24));origin,step=values[:3],values[3:]
    if not np.isfinite(values).all() or (step<=0).any() or (step>.002).any():raise ValueError('Invalid quantization bound')
    faces=np.frombuffer(data,dtype='<u2',count=nt*3,offset=72).reshape(nt,3)
    owners=np.frombuffer(data,dtype='u1',count=nv,offset=72+nt*6)
    if (faces>=nv).any() or (owners>=na).any():raise ValueError('Invalid vertex/actor reference')
    if nt and not ((owners[faces[:,0]]==owners[faces[:,1]])&(owners[faces[:,1]]==owners[faces[:,2]])).all():raise ValueError('Triangle crosses player ownership')
    counts=np.bincount(owners,minlength=na)
    if (counts==0).any():raise ValueError('Missing player in actor stream')
    previous=np.zeros((nv,3),np.uint16);offset=72+nt*6+nv;times=[];balls=0
    for _ in range(nf):
        pts=struct.unpack_from('<d',data,offset)[0];offset+=8
        if not np.isfinite(pts) or (times and pts<=times[-1]):raise ValueError('Invalid actor timestamp')
        times.append(pts)
        delta=np.frombuffer(data,dtype='<u2',count=nv*3,offset=offset).reshape(nv,3);offset+=nv*6
        previous=np.add(previous,delta,dtype=np.uint16);positions=origin+previous.astype(np.float64)*step
        if not np.isfinite(positions).all() or (positions[:,2]<-.102).any() or (positions[:,2]>3.202).any():raise ValueError('Invalid actor coordinates')
        offset+=nv
        flag=data[offset];ball=struct.unpack_from('<3f',data,offset+1);offset+=13
        if flag not in (0,1) or not np.isfinite(ball).all():raise ValueError('Invalid ball record')
        balls+=flag
    if offset!=len(data):raise ValueError('Trailing actor data')
    return {'frames':nf,'vertices':nv,'triangles':nt,'vertices_per_actor':counts.tolist(),
            'first_pts':times[0],'last_pts':times[-1],'ball_visible_frames':balls,'bytes':len(data)}
