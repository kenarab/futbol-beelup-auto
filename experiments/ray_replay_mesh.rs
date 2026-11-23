//! Presentation export of the existing replay surfaces, not another reconstruction.
use super::{output, V};
use std::{fs, io::Write, path::Path, time::{Duration, Instant}};

const SIDE: usize = 256;
const N: usize = SIDE * SIDE;
pub(super) struct Export {
    root: std::path::PathBuf,
    chunk: Option<std::io::BufWriter<fs::File>>,
    texture: std::io::BufWriter<fs::File>,
    reference: f64,
    basis: [V; 3],
    last_flush: Instant,
    pub(super) counts: Vec<usize>,
}
pub(super) fn faces(ranges: &[f64]) -> Vec<u16> {
    let mut out=Vec::with_capacity(N*6);
    for y in 0..SIDE-1 {for x in 0..SIDE-1 {
        let a=y*SIDE+x;let b=a+1;let c=a+SIDE;let d=c+1;
        for t in [[a,b,c],[b,d,c]] {
            let r=t.map(|i|ranges[i]);
            if r.iter().all(|v|v.is_finite()&&*v>0.) &&
                r.iter().copied().fold(0.,f64::max)<=1.15*r.iter().copied().fold(f64::INFINITY,f64::min) {
                out.extend(t.map(|i|i as u16));
            }
        }
    }}
    out
}
impl Export {
    pub(super) fn new(root:&Path, reference:f64, basis:[V;3])->std::io::Result<Self> {
        Ok(Self {root:root.to_owned(),chunk:None,texture:output(&root.join("texture.rgb"))?,
            reference,basis,last_flush:Instant::now(),counts:Vec::new()})
    }
    pub(super) fn frame(&mut self, frame:usize, pts:f64, rays:&[V], ranges:&[f64], rgb:&[u8])->std::io::Result<()> {
        if frame%4==0 {
            if let Some(mut old)=self.chunk.take(){old.flush()?;}
            let mut stream=output(&self.root.join(format!("mesh-{:03}.bin",frame/4)))?;
            stream.write_all(b"MSHSEQ01")?;
            for v in [4u32,N as u32,SIDE as u32]{stream.write_all(&v.to_le_bytes())?;}
            stream.write_all(&self.reference.to_le_bytes())?;
            for v in self.basis {for a in [v.0,v.1,v.2]{stream.write_all(&a.to_le_bytes())?;}}
            self.chunk=Some(stream);
        }
        let sampled:Vec<_>=(0..N).map(|i|2*(i/SIDE)*512+2*(i%SIDE)).collect();
        let selected:Vec<_>=sampled.iter().map(|&i|ranges[i]).collect();
        let indices=faces(&selected);
        let mut bytes=Vec::with_capacity(12+N*12+indices.len()*2);
        bytes.extend(pts.to_le_bytes());bytes.extend((indices.len() as u32).to_le_bytes());
        for (j,&i) in sampled.iter().enumerate() {
            let p=if selected[j].is_finite(){rays[i].mul(selected[j]/self.reference)}else{V(0.,0.,0.)};
            for v in [p.0,-p.1,-p.2]{bytes.extend((v as f32).to_le_bytes());}
        }
        for &i in &indices {bytes.extend(i.to_le_bytes());}
        self.chunk.as_mut().unwrap().write_all(&bytes)?;
        self.texture.write_all(rgb)?;
        self.counts.push(indices.len()/3);
        if self.last_flush.elapsed()>Duration::from_secs(3){
            self.chunk.as_mut().unwrap().flush()?;self.texture.flush()?;self.last_flush=Instant::now();
        }
        Ok(())
    }
    pub(super) fn finish(&mut self)->std::io::Result<()> {
        if let Some(stream)=self.chunk.as_mut(){stream.flush()?;}
        self.texture.flush()
    }
}
#[cfg(test)]mod tests {
    use super::*;
    #[test]fn faces_do_not_bridge_invalid_or_depth_edges(){
        let mut r=vec![f64::NAN;N];r[0]=1.;r[1]=1.;r[SIDE]=1.;
        assert_eq!(faces(&r),[0,1,256]);
        r[1]=2.;assert!(faces(&r).is_empty());
        r[1]=0.;assert!(faces(&r).is_empty());
    }
    #[test]fn full_grid_indices_fit_u16_without_wrap(){
        let f=faces(&vec![1.;N]);assert_eq!(f.len(),255*255*6);
        assert_eq!(f.iter().copied().max(),Some(65535));
    }
}
