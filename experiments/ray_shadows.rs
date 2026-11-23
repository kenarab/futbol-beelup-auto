//! Bounded cast-shadow mask/compositing experiment; no claim of light calibration.
use super::{f64r, output, u32r};
use std::{fs::File, io::{BufReader, Read, Write}, path::Path, time::Instant};
use super::V;

fn removable(rgb: &[u8], background: &[u8], candidate: u8, protected: u8, ground: u8) -> bool {
    if candidate != 127 || protected != 0 || ground == 0 { return false; }
    let a=[rgb[0] as f64,rgb[1] as f64,rgb[2] as f64];
    let b=[background[0] as f64,background[1] as f64,background[2] as f64];
    if b[1]<b[0]*0.98 || b[1]<b[2]*0.98 { return false; }
    let norm=b.iter().map(|v|v*v).sum::<f64>();
    if norm<1200. { return false; }
    let ratio=a.iter().zip(b.iter()).map(|(x,y)|x*y).sum::<f64>()/norm;
    let error=a.iter().zip(b.iter()).map(|(x,y)|(x-ratio*y).powi(2)).sum::<f64>()/norm;
    ratio>0.35 && ratio<0.92 && error<0.012
}

fn ground_plane(rays:&[V],ranges:&[f64],background:&[u8],ground:&[u8],protected:&[u8],reference:f64)->Option<(V,f64,f64)> {
    let mut points=Vec::new();
    for y in (0..512).step_by(8){for x in (0..512).step_by(8){let i=y*512+x;let c=&background[i*3..i*3+3];
        if ground[i]>0&&protected[i]==0&&ranges[i].is_finite()&&ranges[i]>0.&&(c[1] as f64)>=0.98*c[0] as f64&&(c[1] as f64)>=0.98*c[2] as f64{points.push(rays[i].mul(ranges[i]));}
    }}
    if points.len()<100{return None;}let mut seed=42u64;let mut best:Option<(V,f64,f64)>=None;
    for _ in 0..96{
        let mut pick=||{seed=seed.wrapping_mul(6364136223846793005).wrapping_add(1);points[(seed>>32) as usize%points.len()]};
        let a=pick();let b=pick();let c=pick();let n=b.sub(a).cross(c.sub(a));let norm=n.dot(n).sqrt();if norm<1e-6{continue;}let n=n.mul(1./norm);let d= -n.dot(a);
        let mut errors:Vec<f64>=points.iter().map(|p|(n.dot(*p)+d).abs()).collect();errors.sort_by(f64::total_cmp);let error=errors[errors.len()/2];
        if best.map_or(true,|b|error<b.2){best=Some((n,d,error));}
    }
    let (mut n,mut d,mut error)=best?;
    if n.2.abs()>0.1{
        let mut a=vec![vec![0.;3];3];let mut b=vec![0.;3];let threshold=(3.*error).max(reference*0.01);
        for p in &points{if (n.dot(*p)+d).abs()<threshold{let row=[p.0,p.1,1.];for i in 0..3{b[i]+=row[i]*p.2;for j in 0..3{a[i][j]+=row[i]*row[j];}}}}
        if let Some(v)=super::solve(a,b){let norm=(v[0]*v[0]+v[1]*v[1]+1.).sqrt();n=V(v[0]/norm,v[1]/norm,-1./norm);d=v[2]/norm;let mut errors:Vec<f64>=points.iter().map(|p|(n.dot(*p)+d).abs()).collect();errors.sort_by(f64::total_cmp);error=errors[errors.len()/2];}
    }
    if error>reference*0.05{return None;}Some((n,d,error))
}

pub(super) struct Sequence{
    input:BufReader<File>,mask:std::io::BufWriter<File>,background:Vec<u8>,ground:Vec<u8>,
    plane:Option<(V,f64,f64)>,rows:Vec<String>,seen:usize,flatten:bool,
}
impl Sequence{
    pub(super) fn open(path:&Path,masks:&Path,flatten:bool)->Result<Self,Box<dyn std::error::Error>>{
        let mut input=BufReader::with_capacity(4<<20,File::open(path)?);let mut magic=[0;8];input.read_exact(&mut magic)?;
        if &magic!=b"FSHSEQ01"||u32r(&mut input)?!=512||u32r(&mut input)?!=512||u32r(&mut input)?!=100{return Err("Wrong shadow sequence".into());}
        let mut background=vec![0;512*512*3];input.read_exact(&mut background)?;let mut ground=vec![0;512*512];input.read_exact(&mut ground)?;
        let mut mask=output(masks)?;mask.write_all(b"SHMASK01")?;for n in [100u32,512,512]{mask.write_all(&n.to_le_bytes())?;}
        Ok(Self{input,mask,background,ground,plane:None,rows:Vec::new(),seen:0,flatten})
    }
    pub(super) fn apply(&mut self,pts:f64,rays:&[V],ranges:&mut[f64],rgb:&mut[u8],reference:f64)->Result<(),Box<dyn std::error::Error>>{
        let expected=f64r(&mut self.input)?;if (pts-expected).abs()>1e-6{return Err("Shadow/source PTS mismatch".into());}
        let mut candidate=vec![0;512*512];self.input.read_exact(&mut candidate)?;let mut protected=vec![0;512*512];self.input.read_exact(&mut protected)?;
        if self.seen==0{self.plane=ground_plane(rays,ranges,&self.background,&self.ground,&protected,reference);}
        let original_rgb=rgb.to_vec();let original_ranges=ranges.to_vec();let mut mask=vec![0;512*512];let mut count=0;let mut background=self.background.clone();
        if !self.flatten{
            for channel in 0..3{
                let mut ratios=Vec::new();for i in (0..512*512).step_by(4){let b=background[3*i+channel] as f64;if candidate[i]==0&&protected[i]==0&&self.ground[i]>0&&b>30.{ratios.push((rgb[3*i+channel] as f64/b).clamp(0.7,1.3));}}
                if ratios.len()>100{ratios.sort_by(f64::total_cmp);let gain=ratios[ratios.len()/2];for p in background.chunks_mut(3){p[channel]=(p[channel] as f64*gain).round().clamp(0.,255.) as u8;}}
            }
        }
        if let Some((n,d,_))=self.plane{
            for i in 0..512*512{
                let eligible=if self.flatten{removable(&rgb[3*i..3*i+3],&background[3*i..3*i+3],candidate[i],protected[i],self.ground[i])}else{color_shadow(&rgb[3*i..3*i+3],&background[3*i..3*i+3],candidate[i],protected[i],self.ground[i])};
                if eligible{
                    let den=n.dot(rays[i]);let depth= -d/den;
                    if depth.is_finite()&&depth>0.&&depth<100.*reference{mask[i]=255;}
                }
            }
            if !self.flatten{remove_speckles(&mut mask);}
            for i in 0..512*512{if mask[i]>0{rgb[3*i..3*i+3].copy_from_slice(&background[3*i..3*i+3]);if self.flatten{ranges[i]= -d/n.dot(rays[i]);}count+=1;}}
        }
        let mut protected_changes=0;let mut outside_changes=0;let mut range_changes=0;
        for i in 0..512*512{let changed=rgb[3*i..3*i+3]!=original_rgb[3*i..3*i+3]||ranges[i].to_bits()!=original_ranges[i].to_bits();if changed&&protected[i]>0{protected_changes+=1;}if changed&&mask[i]==0{outside_changes+=1;}}
        for i in 0..512*512{if ranges[i].to_bits()!=original_ranges[i].to_bits(){range_changes+=1;}}
        if protected_changes>0||outside_changes>0{return Err("Body/untouched surface altered".into());}
        if !self.flatten&&range_changes>0{return Err("Frozen consensus geometry altered".into());}
        self.mask.write_all(&pts.to_le_bytes())?;self.mask.write_all(&mask)?;
        self.rows.push(format!("{{\"pts\":{pts},\"removed_ground_pixels\":{count},\"protected_changes\":{protected_changes},\"outside_mask_changes\":{outside_changes},\"range_changes\":{range_changes}}}"));self.seen+=1;Ok(())
    }
    pub(super) fn finish(&mut self,path:&Path)->Result<(),Box<dyn std::error::Error>>{
        let mut tail=[0];if self.seen!=100||self.input.read(&mut tail)?!=0{return Err("Incomplete shadow timeline".into());}self.mask.flush()?;
        let plane=match self.plane{Some((n,d,e))=>format!("{{\"normal\":[{},{},{}],\"offset\":{},\"median_residual_model_units\":{}}}",n.0,n.1,n.2,d,e),None=>"null".to_owned()};
        let mut w=output(path)?;writeln!(w,"{{\"frames\":100,\"consensus_ground_plane\":{plane},\"light_origins_confirmed\":false,\"rows\":[{}]}}",self.rows.join(","))?;w.flush()?;Ok(())
    }
}

fn color_shadow(rgb:&[u8],background:&[u8],candidate:u8,protected:u8,ground:u8)->bool{
    if candidate!=127||protected>0||ground==0{return false;}let b=[background[0] as f64,background[1] as f64,background[2] as f64];
    if b[1]<b[0]*0.98||b[1]<b[2]*0.98{return false;}let norm=b.iter().map(|v|v*v).sum::<f64>();if norm<1200.{return false;}
    let ratio=rgb.iter().zip(b.iter()).map(|(a,b)|*a as f64*b).sum::<f64>()/norm;
    let error=rgb.iter().zip(b.iter()).map(|(a,b)|(*a as f64-ratio*b).powi(2)).sum::<f64>()/norm;
    ratio>0.12&&ratio<0.97&&error<0.04
}
fn remove_speckles(mask:&mut[u8]){
    let mut seen=vec![false;mask.len()];
    for first in 0..mask.len(){if seen[first]||mask[first]==0{continue;}let mut pixels=vec![first];seen[first]=true;let mut at=0;
        while at<pixels.len(){let i=pixels[at];at+=1;let x=i%512;let y=i/512;for (xx,yy) in [(x.wrapping_sub(1),y),(x+1,y),(x,y.wrapping_sub(1)),(x,y+1)]{if xx<512&&yy<512{let j=yy*512+xx;if !seen[j]&&mask[j]>0{seen[j]=true;pixels.push(j);}}}}
        if pixels.len()<6{for i in pixels{mask[i]=0;}}
    }
}

pub fn run(source: &Path, target: &Path) -> Result<(),Box<dyn std::error::Error>> {
    let started=Instant::now();
    let mut input=BufReader::with_capacity(4<<20,File::open(source)?);
    let mut magic=[0;8];input.read_exact(&mut magic)?;
    if &magic!=b"FSHAD001" { return Err("Wrong shadow fixture format".into()); }
    let w=u32r(&mut input)?;let h=u32r(&mut input)?;let nf=u32r(&mut input)?;
    if w<4 || h<4 || w>1024 || h>1024 || nf==0 || nf>8 { return Err("Shadow fixture bounds changed".into()); }
    let n=w*h;
    let mut background=vec![0;3*n];input.read_exact(&mut background)?;
    let mut ground=vec![0;n];input.read_exact(&mut ground)?;
    std::fs::create_dir(target)?;
    let mut clean=output(&target.join("cleaned.bin"))?;
    clean.write_all(b"FSHCLEAN")?;
    for v in [w,h,nf] {clean.write_all(&(v as u32).to_le_bytes())?;}
    let mut reports=Vec::new();
    for _ in 0..nf {
        let pts=f64r(&mut input)?;
        if !pts.is_finite() {return Err("Nonfinite fixture PTS".into());}
        let mut rgb=vec![0;3*n];input.read_exact(&mut rgb)?;
        let mut candidate=vec![0;n];input.read_exact(&mut candidate)?;
        let mut protected=vec![0;n];input.read_exact(&mut protected)?;
        let mut mask=vec![0;n];let mut accepted=0;let mut rejected=0;
        for i in 0..n {
            if removable(&rgb[3*i..3*i+3],&background[3*i..3*i+3],candidate[i],protected[i],ground[i]) {
                rgb[3*i..3*i+3].copy_from_slice(&background[3*i..3*i+3]);mask[i]=255;accepted+=1;
            } else if candidate[i]==127 {rejected+=1;}
        }
        clean.write_all(&pts.to_le_bytes())?;clean.write_all(&rgb)?;clean.write_all(&mask)?;
        reports.push(format!("{{\"pts\":{pts},\"accepted_pixels\":{accepted},\"rejected_candidate_pixels\":{rejected},\"protected_changed_pixels\":0}}"));
    }
    let mut tail=[0];if input.read(&mut tail)?!=0 {return Err("Trailing fixture data".into());}
    clean.flush()?;
    let mut metrics=output(&target.join("metrics.json"))?;
    writeln!(metrics,"{{\"status\":\"completed\",\"elapsed_seconds\":{},\"frames\":[{}],\"light_origins_confirmed\":false}}",started.elapsed().as_secs_f64(),reports.join(","))?;
    metrics.flush()?;
    if let Ok(io)=std::fs::read_to_string("/proc/self/io") {let mut f=output(&target.join("engine-io.txt"))?;f.write_all(io.as_bytes())?;}
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn dark_kit_and_ball_protection_are_exact() {
        assert!(!removable(&[50,60,45],&[100,120,90],127,255,255));
        assert!(!removable(&[180,180,180],&[100,120,90],127,0,255));
        assert!(!removable(&[50,60,45],&[100,120,90],255,0,255));
    }
    #[test] fn only_dimmed_ground_candidate_is_removed() {
        assert!(removable(&[50,60,45],&[100,120,90],127,0,255));
        assert!(!removable(&[50,60,45],&[100,120,90],127,0,0));
        assert!(!removable(&[20,24,18],&[100,120,90],127,0,255));
        assert!(!removable(&[40,60,80],&[100,120,90],127,0,255));
    }
    #[test] fn protected_green_jersey_is_preserved_even_if_shadow_like(){
        assert!(!removable(&[50,70,45],&[100,140,90],127,255,255));
        assert!(!color_shadow(&[30,42,27],&[100,140,90],127,255,255));
    }
    #[test] fn isolated_mask_noise_is_not_painted(){
        let mut mask=vec![0;512*512];for x in 10..15{mask[512+x]=255;}for x in 20..26{mask[1024+x]=255;}
        remove_speckles(&mut mask);assert_eq!(mask.iter().filter(|v|**v>0).count(),6);
        assert!(!color_shadow(&[255,255,255],&[100,140,90],127,0,255));
    }
}
