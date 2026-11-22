//! Bounded cast-shadow mask/compositing experiment; no claim of light calibration.
use super::{f64r, output, u32r};
use std::{fs::File, io::{BufReader, Read, Write}, path::Path, time::Instant};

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
}
