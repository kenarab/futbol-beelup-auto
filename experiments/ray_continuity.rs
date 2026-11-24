//! Offline memory/short-gap association. Optical flow is supplied by an OpenCV adapter.
use super::{calibration,iou};
use super::super::{V,mt,unproject,output};
use std::{fs,io::{Read,Write,BufReader},path::Path,time::Instant};
const STRIDE:usize=1804;
#[derive(Clone)]struct Record{bytes:Vec<u8>,anchor:(usize,usize)}
fn f(b:&[u8],p:usize)->f64{f32::from_le_bytes(b[p..p+4].try_into().unwrap())as f64}
fn set(b:&mut[u8],p:usize,v:f64){b[p..p+4].copy_from_slice(&(v as f32).to_le_bytes());}
fn id(r:&Record)->u32{u32::from_le_bytes(r.bytes[..4].try_into().unwrap())}
fn flags(r:&Record)->u32{u32::from_le_bytes(r.bytes[24..28].try_into().unwrap())}
fn foot(r:&Record)->V{V(f(&r.bytes,12),f(&r.bytes,16),f(&r.bytes,20))}
fn rect(r:&Record)->[f64;4]{[28,32,36,40].map(|p|f(&r.bytes,p))}
fn xyz(r:&Record,k:usize)->V{let p=44+k*16;V(f(&r.bytes,p),f(&r.bytes,p+4),f(&r.bytes,p+8))}
fn uv(r:&Record,k:usize)->(f64,f64){let p=56+k*16;let u=u16::from_le_bytes(r.bytes[p..p+2].try_into().unwrap())as f64/65535.;let v=u16::from_le_bytes(r.bytes[p+2..p+4].try_into().unwrap())as f64/65535.;(u*1024.,(1.-v)*1024.)}
#[derive(Clone)]struct Frame{head:Vec<u8>,people:Vec<Record>}
fn read(root:&Path)->Result<Vec<Frame>,Box<dyn std::error::Error>>{
    let mut files=fs::read_dir(root)?.filter_map(Result::ok).map(|e|e.path()).filter(|p|p.file_name().unwrap().to_string_lossy().starts_with("people-")&&p.extension().and_then(|v|v.to_str())==Some("bin")).collect::<Vec<_>>();files.sort();let mut frames=Vec::new();
    for path in files{let data=fs::read(path)?;if data.len()<32||&data[..8]!=b"UPMESH01"{return Err("Mesh header".into());}let n=u32::from_le_bytes(data[8..12].try_into()?)as usize;if n==0||n>150{return Err("Frame bound".into());}let mut p=32;
        for _ in 0..n{if p+24>data.len(){return Err("Truncated frame".into());}let head=data[p..p+24].to_vec();let n=u32::from_le_bytes(head[20..24].try_into()?)as usize;p+=24;if n>28||p+n*STRIDE>data.len(){return Err("Record bound".into());}let people=(0..n).map(|i|Record{bytes:data[p+i*STRIDE..p+(i+1)*STRIDE].to_vec(),anchor:(frames.len(),i)}).collect();p+=n*STRIDE;frames.push(Frame{head,people});}
        if p!=data.len(){return Err("Mesh trailing bytes".into());}
    }if frames.is_empty()||frames.len()>4500{return Err("Temporal window bound".into());}Ok(frames)
}
fn save(root:&Path,frames:&[Frame],next:Option<&Vec<Vec<Vec<V>>>>)->Result<(),Box<dyn std::error::Error>>{
    fs::create_dir(root)?;let mut anchors=output(&root.join("anchors.bin"))?;anchors.write_all(b"UPANCH01")?;anchors.write_all(&(frames.len()as u32).to_le_bytes())?;
    for(start,block)in frames.chunks(150).enumerate(){let mut w=output(&root.join(format!("people-{start:03}.bin")))?;w.write_all(if next.is_some(){b"UPMESH02"}else{b"UPMESH01"})?;for x in [block.len()as u32,(start*150)as u32,64,128,5,9]{w.write_all(&x.to_le_bytes())?;}
        for(j,frame)in block.iter().enumerate(){let mut head=frame.head.clone();head[20..24].copy_from_slice(&(frame.people.len()as u32).to_le_bytes());w.write_all(&head)?;anchors.write_all(&(frame.people.len()as u32).to_le_bytes())?;
            for(k,r)in frame.people.iter().enumerate(){w.write_all(&r.bytes)?;for v in [id(r),r.anchor.0 as u32,r.anchor.1 as u32]{anchors.write_all(&v.to_le_bytes())?;}if let Some(n)=next{for v in &n[start*150+j][k]{for x in [v.0,v.1,v.2]{w.write_all(&(x as f32).to_le_bytes())?;}}}}
        }w.flush()?;
    }anchors.flush()?;Ok(())
}
fn associate(frames:&mut[Frame])->(usize,usize){
    let mut tracks:Vec<Vec<(usize,usize)>>=Vec::new();
    for frame in 0..frames.len(){let mut edges=Vec::new();
        for(t,history)in tracks.iter().enumerate(){let &(last,j)=history.last().unwrap();let gap=frame-last;if gap>4{continue;}let old=&frames[last].people[j];let mut predicted=foot(old);
            if history.len()>1{let &(p,k)=&history[history.len()-2];let velocity=foot(old).sub(foot(&frames[p].people[k])).mul(1./(last-p)as f64);if velocity.dot(velocity)<2.25{predicted=predicted.add(velocity.mul(gap as f64));}}
            for(k,r)in frames[frame].people.iter().enumerate(){let d=foot(r).sub(predicted);let dist=d.dot(d).sqrt();let ratio=f(&r.bytes,8)/f(&old.bytes,8);let overlap=iou(rect(old),rect(r));let partial=flags(old)&2==0||flags(r)&2==0;let a=rect(old);let b=rect(r);let image_delta=((a[0]+a[2]-b[0]-b[2])/2.).hypot((a[1]+a[3]-b[1]-b[3])/2.)/(a[3]-a[1]).max(b[3]-b[1]).max(1.);
                let cost=if partial&&overlap>0.3&&image_delta<0.6{0.35+image_delta+0.3*(1.-overlap)}else{if dist>0.65+0.35*gap as f64||!(0.6..1.67).contains(&ratio){continue;}dist+0.3*(1.-overlap)+0.15*ratio.ln().abs()};edges.push((cost,t,k));}
        }edges.sort_by(|a,b|a.0.total_cmp(&b.0));let mut used_t=Vec::new();let mut used_p=Vec::new();
        for &(cost,t,k)in &edges{if used_t.contains(&t)||used_p.contains(&k){continue;}let ambiguous=edges.iter().any(|&(c,other,person)|other!=t&&person==k&&!used_t.contains(&other)&&(c-cost).abs()<0.08);if ambiguous{continue;}tracks[t].push((frame,k));frames[frame].people[k].bytes[..4].copy_from_slice(&((t+1)as u32).to_le_bytes());used_t.push(t);used_p.push(k);}
        for k in 0..frames[frame].people.len(){if !used_p.contains(&k){tracks.push(vec![(frame,k)]);let ident=tracks.len()as u32;frames[frame].people[k].bytes[..4].copy_from_slice(&ident.to_le_bytes());}}
    }
    let mut added=0;
    for history in &tracks{for pair in history.windows(2){let (a,ai)=pair[0];let(b,bi)=pair[1];if b-a<=1||b-a>4{continue;}let one=frames[a].people[ai].clone();let two=frames[b].people[bi].clone();
        for frame in a+1..b{let t=(frame-a)as f64/(b-a)as f64;let mut r=if t<=0.5{one.clone()}else{two.clone()};r.bytes[..4].copy_from_slice(&id(&one).to_le_bytes());let fl=flags(&r)|64;r.bytes[24..28].copy_from_slice(&fl.to_le_bytes());for p in [4,8,12,16,20]{set(&mut r.bytes,p,f(&one.bytes,p)*(1.-t)+f(&two.bytes,p)*t);}for k in 0..45{let p=xyz(&one,k).mul(1.-t).add(xyz(&two,k).mul(t));for(off,x)in [p.0,p.1,p.2].into_iter().enumerate(){set(&mut r.bytes,44+k*16+off*4,x);}}
            // An unmatched observation at a crossing is uncertainty, not a
            // reason to add a second visible person over the existing pixels.
            if frames[frame].people.iter().any(|p|flags(p)&64==0&&(iou(rect(p),rect(&r))>0.35||{let d=foot(p).sub(foot(&r));d.dot(d)<0.2025})){continue;}frames[frame].people.push(r);added+=1;}
    }}
    let source=frames.to_vec();
    for i in 0..frames.len(){for r in &mut frames[i].people{
        if flags(r)&2!=0{continue;}let ident=id(r);let a=(i.saturating_sub(3)..i).rev().find_map(|t|source[t].people.iter().find(|p|id(p)==ident&&flags(p)&2!=0).map(|p|(t,p)));let b=(i+1..(i+4).min(source.len())).find_map(|t|source[t].people.iter().find(|p|id(p)==ident&&flags(p)&2!=0).map(|p|(t,p)));
        if let(Some((left,a)),Some((right,b)))=(a,b){if f(&r.bytes,8)<0.8*f(&a.bytes,8).min(f(&b.bytes,8)){let t=(i-left)as f64/(right-left)as f64;let mut fixed=if t<=0.5{a.clone()}else{b.clone()};fixed.bytes[..4].copy_from_slice(&ident.to_le_bytes());let fl=flags(&fixed)|64;fixed.bytes[24..28].copy_from_slice(&fl.to_le_bytes());for p in [8,12,16,20]{set(&mut fixed.bytes,p,f(&a.bytes,p)*(1.-t)+f(&b.bytes,p)*t);}*r=fixed;added+=1;}}
    }}
    let snapshot=frames.to_vec();
    for i in 1..frames.len().saturating_sub(1){for r in &mut frames[i].people{
        let one=snapshot[i-1].people.iter().find(|p|id(p)==id(r));let two=snapshot[i+1].people.iter().find(|p|id(p)==id(r));
        if let(Some(a),Some(b))=(one,two){let current=foot(r);let smoothed=foot(a).add(current.mul(2.)).add(foot(b)).mul(0.25);let delta=smoothed.sub(current);if delta.dot(delta)<0.16{set(&mut r.bytes,12,smoothed.0);set(&mut r.bytes,16,smoothed.1);for k in 0..45{let p=xyz(r,k).add(V(delta.0,delta.1,0.));set(&mut r.bytes,44+k*16,p.0);set(&mut r.bytes,48+k*16,p.1);}}}
    }}(tracks.len(),added)
}
pub fn run(input:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>>{let start=Instant::now();let mut frames=read(input)?;let (tracks,bridged)=associate(&mut frames);if frames.iter().any(|f|f.people.len()>28){return Err("Too many associated surfaces".into());}save(out,&frames,None)?;let mut w=output(&out.join("metrics.json"))?;write!(w,"{{\"frames\":{},\"track_fragments\":{tracks},\"proposed_bridged_observations\":{bridged},\"flow_validation_required\":true,\"elapsed_seconds\":{}}}\n",frames.len(),start.elapsed().as_secs_f64())?;w.flush()?;Ok(())}
pub fn ball(config:&Path,input:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>>{
    let cal=calibration(config)?;let mut r=BufReader::new(fs::File::open(input)?);let mut magic=[0;8];r.read_exact(&mut magic)?;let n=super::u32r(&mut r)?;if &magic!=b"BALLUV01"||n==0||n>4500{return Err("Ball input header".into());}let mut w=output(out)?;w.write_all(b"BALLRAY1")?;w.write_all(&(n as u32).to_le_bytes())?;
    for _ in 0..n{let source=super::u32r(&mut r)?;let pts=super::f64r(&mut r)?;let time=super::f64r(&mut r)?;let u=super::f32r(&mut r)?;let v=super::f32r(&mut r)?;let mut tag=super::u32r(&mut r)?;if tag>2||![pts,time,u,v].iter().all(|v|v.is_finite()){return Err("Ball values".into());}let mut point=V(0.,0.,0.);if tag>0{if let Some((p,_))=super::super::hybrid::ground((u,v),cal.lens,cal.pose,cal.c){point=V(p.0,p.1,0.12);}else{tag=0;}}
        w.write_all(&(source as u32).to_le_bytes())?;for x in [pts,time]{w.write_all(&x.to_le_bytes())?;}for x in [point.0,point.1,point.2,u,v]{w.write_all(&(x as f32).to_le_bytes())?;}w.write_all(&(tag as u32).to_le_bytes())?;
    }let mut tail=[0];if r.read(&mut tail)?!=0{return Err("Ball trailing data".into());}w.flush()?;Ok(())
}
pub fn flow(input:&Path,flow:&Path,config:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>>{
    let cal=calibration(config)?;let original=read(input)?;let mut result=original.clone();let mut r=BufReader::new(fs::File::open(flow)?);let mut magic=[0;8];r.read_exact(&mut magic)?;if &magic!=b"UVFLOW01"||super::u32r(&mut r)?as usize!=result.len(){return Err("UV flow header".into());}let mut next=Vec::new();let mut dropped=0;
    for i in 0..result.len(){let count=super::u32r(&mut r)?as usize;if count!=original[i].people.len(){return Err("Flow count".into());}let mut people=Vec::new();let mut next_frame=Vec::new();
        for j in 0..count{let ident=super::u32r(&mut r)?as u32;let valid=super::f32r(&mut r)?;let mut points=Vec::new();for _ in 0..90{points.push((super::f32r(&mut r)?,super::f32r(&mut r)?));}let mut body=original[i].people[j].clone();if ident!=id(&body)||!valid.is_finite()||points.iter().any(|p|!p.0.is_finite()||!p.1.is_finite()){return Err("Flow record".into());}if flags(&body)&64!=0&&valid<0.8{dropped+=1;continue;}
            if flags(&body)&64!=0{let mut b=[f64::INFINITY,f64::INFINITY,f64::NEG_INFINITY,f64::NEG_INFINITY];for p in &points[..45]{b[0]=b[0].min(p.0);b[1]=b[1].min(p.1);b[2]=b[2].max(p.0);b[3]=b[3].max(p.1);}if original[i].people.iter().any(|p|flags(p)&64==0&&iou(rect(p),b)>0.35){dropped+=1;continue;}for(k,x)in b.into_iter().enumerate(){set(&mut body.bytes,28+k*4,x);}}

            let later=original.get(i+1).and_then(|f|f.people.iter().find(|b|id(b)==ident)).unwrap_or(&body).clone();let p=foot(&body);let q=foot(&later);let n=V(p.0-cal.c.0,p.1-cal.c.1,0.).unit();let nn=V(q.0-cal.c.0,q.1-cal.c.1,0.).unit();let plane=|uv:(f64,f64),at:V,normal:V,fallback:V|{let ray=mt(cal.pose,unproject(uv.0,uv.1,cal.lens));let den=normal.dot(ray);if den>0.02{let p=cal.c.add(ray.mul(normal.dot(at.sub(cal.c))/den));if p.0.is_finite()&&p.1.is_finite()&&p.2.is_finite(){return p;}}fallback};let mut end=Vec::new();let cur_shift=xyz(&body,0).2-plane(uv(&body,0),p,n,xyz(&body,0)).2;let end_shift=xyz(&later,0).2-plane(uv(&later,0),q,nn,xyz(&later,0)).2;
            for k in 0..45{let start=if flags(&body)&64!=0{plane(points[k],p,n,xyz(&body,k)).add(V(0.,0.,cur_shift))}else{xyz(&body,k)};let target=if valid>=0.8{plane(points[k+45],q,nn,xyz(&later,k)).add(V(0.,0.,end_shift))}else{xyz(&later,k)};for(off,x)in [start.0,start.1,start.2].into_iter().enumerate(){set(&mut body.bytes,44+k*16+off*4,x);}for(off,x)in [points[k].0/1024.,1.-points[k].1/1024.].into_iter().enumerate(){body.bytes[56+k*16+off*2..58+k*16+off*2].copy_from_slice(&((x.clamp(0.,1.)*65535.).round()as u16).to_le_bytes());}end.push(target);}
            people.push(body);next_frame.push(end);
        }result[i].people=people;next.push(next_frame);
    }let mut tail=[0];if r.read(&mut tail)?!=0{return Err("Trailing flow".into());}save(out,&result,Some(&next))?;let mut w=output(&out.join("metrics.json"))?;write!(w,"{{\"frames\":{},\"rejected_unconfirmed_gap_surfaces\":{dropped},\"moving_rgb_floor\":false}}\n",result.len())?;w.flush()?;Ok(())
}
#[cfg(test)]mod tests{use super::*;
fn body(x:f64)->Record{let mut r=Record{bytes:vec![0;STRIDE],anchor:(0,0)};set(&mut r.bytes,8,1.7);set(&mut r.bytes,12,x);set(&mut r.bytes,16,3.);for(p,v)in [(28,100.),(32,100.),(36,120.),(40,180.)]{set(&mut r.bytes,p,v);}r}
fn frame(v:Vec<Record>)->Frame{Frame{head:vec![0;24],people:v}}
#[test]fn short_confirmed_gap_keeps_track_and_is_marked_inferred(){let mut f=vec![frame(vec![body(1.)]),frame(vec![]),frame(vec![body(1.3)])];let(n,fill)=associate(&mut f);assert_eq!((n,fill),(1,1));assert_eq!(id(&f[0].people[0]),id(&f[2].people[0]));assert_ne!(flags(&f[1].people[0])&64,0);}
#[test]fn long_gap_is_not_filled(){let mut f=vec![frame(vec![body(1.)]),frame(vec![]),frame(vec![]),frame(vec![]),frame(vec![]),frame(vec![body(1.3)])];let(n,fill)=associate(&mut f);assert_eq!((n,fill),(2,0));}
#[test]fn ambiguous_crossing_does_not_duplicate_observed_people(){let mut f=vec![frame(vec![body(1.),body(3.)]),frame(vec![body(1.5),body(2.5)]),frame(vec![body(2.),body(2.)]),frame(vec![body(2.5),body(1.5)])];associate(&mut f);assert!(f.iter().all(|frame|frame.people.len()==2));}
}
