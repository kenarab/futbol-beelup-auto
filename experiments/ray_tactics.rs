//! Cached observations -> tracks, provisional shirt teams and descriptive geometry.
use super::{f64r,u32r,output};
use std::{fs::{self,File},io::{Read,Write,BufReader},path::Path,time::Instant};

pub fn shirt_maps(input:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>>{
    use super::{V,mv,project};
    let mut r=BufReader::new(File::open(input)?);let mut magic=[0;8];r.read_exact(&mut magic)?;
    if &magic==b"TSHTDET1"{return shirt_maps_detector(r,out);}
    if &magic!=b"TSHIRTM1"{return Err("Wrong shirt map config".into());}
    let mut lens=[0.;6];for x in &mut lens{*x=f64r(&mut r)?;}
    let c=V(f64r(&mut r)?,f64r(&mut r)?,f64r(&mut r)?);let pose=super::hybrid::mat(&mut r)?;let n=u32r(&mut r)?;
    if n>100000{return Err("Shirt map budget".into());}let mut w=output(out)?;
    for _ in 0..n {
        let p=V(f64r(&mut r)?,f64r(&mut r)?,0.);let mut b=[0.;4];for x in &mut b{*x=f64r(&mut r)?;}
        let side=V(-(p.1-c.1),p.0-c.0,0.).unit();
        for row in 0..8 {for col in 0..10 {
            let world=p.add(side.mul((col as f64+0.5)/10.*0.32-0.16)).add(V(0.,0.,0.95+(row as f64+0.5)/8.*0.4));
            let (mut u,mut v)=project(mv(pose,world.sub(c)),lens);
            if !u.is_finite()||!v.is_finite()||u<b[0]||u>b[2]||v<b[1]||v>b[3]{u= -10.;v= -10.;}
            w.write_all(&(u as f32).to_le_bytes())?;w.write_all(&(v as f32).to_le_bytes())?;
        }}
    }let mut tail=[0];if r.read(&mut tail)?!=0{return Err("Trailing shirt map config".into());}w.flush()?;Ok(())
}
fn shirt_maps_detector(mut r:BufReader<File>,out:&Path)->Result<(),Box<dyn std::error::Error>>{
    use super::{V,mv,project};
    let mut lens=[0.;6];for x in &mut lens{*x=f64r(&mut r)?;}
    let views=[super::hybrid::mat(&mut r)?,super::hybrid::mat(&mut r)?,super::hybrid::mat(&mut r)?];
    let nf=u32r(&mut r)?;if nf!=1800{return Err("Detector shirt timeline".into());}let mut w=output(out)?;let fx=1024./(2.*40f64.to_radians().tan());
    for _ in 0..nf {
        let n=u32r(&mut r)?;if n>64{return Err("Shirt actor count".into());}let mut people=Vec::new();for _ in 0..n{let mut b=[0.;4];for x in &mut b{*x=f64r(&mut r)?;}people.push(b);}
        let nd=u32r(&mut r)?;if nd>150{return Err("Shirt detector count".into());}let mut detections=Vec::new();
        for _ in 0..nd {
            let vi=u32r(&mut r)?;let class=u32r(&mut r)?;let conf=f64r(&mut r)?;let mut b=[0.;4];for x in &mut b{*x=f64r(&mut r)?;}
            if vi>=3||class==0||conf<0.15{continue;}
            let uv=|x:f64,y:f64|project(mv(views[vi],V((x-512.)/fx,(y-384.)/fx,1.)),lens);
            let mut bb=[f64::INFINITY,f64::INFINITY,f64::NEG_INFINITY,f64::NEG_INFINITY];
            for y in 0..3{for x in 0..3{let (u,v)=uv(b[0]+(b[2]-b[0])*x as f64/2.,b[1]+(b[3]-b[1])*y as f64/2.);bb[0]=bb[0].min(u);bb[1]=bb[1].min(v);bb[2]=bb[2].max(u);bb[3]=bb[3].max(v);}}
            detections.push((vi,b,bb));
        }
        for b in people {
            let best=detections.iter().filter_map(|(vi,rect,bb)|{let overlap=iou(b,*bb);if overlap<0.25{None}else{Some((overlap+0.03*(1.-((rect[0]+rect[2])/2.-512.).abs()/512.),*vi,*rect))}}).max_by(|a,b|a.0.total_cmp(&b.0));
            for row in 0..8{for col in 0..10{let (u,v)=if let Some((_,vi,rect))=best {
                let x=rect[0]+(rect[2]-rect[0])*(0.28+0.44*(col as f64+0.5)/10.);let y=rect[1]+(rect[3]-rect[1])*(0.18+0.32*(row as f64+0.5)/8.);
                project(mv(views[vi],V((x-512.)/fx,(y-384.)/fx,1.)),lens)
            }else{(-10.,-10.)};w.write_all(&(u as f32).to_le_bytes())?;w.write_all(&(v as f32).to_le_bytes())?;}}
        }
    }let mut tail=[0];if r.read(&mut tail)?!=0{return Err("Trailing detector shirt map".into());}w.flush()?;Ok(())
}

#[derive(Clone,Debug)] struct O {x:f64,y:f64,b:[f64;4],conf:f64,white:f64,dark:f64,chroma:f64,valid:f64}
#[derive(Clone)] struct P {id:usize,x:f64,y:f64,vx:f64,vy:f64,conf:f64}
struct Frame {source:f64,time:f64,people:Vec<P>}
struct Track {last:f64,p:P,positive:f64,negative:f64,hits:usize}
fn distance(a:(f64,f64),b:(f64,f64))->f64{(a.0-b.0).hypot(a.1-b.1)}
fn iou(a:[f64;4],b:[f64;4])->f64{let i=(a[2].min(b[2])-a[0].max(b[0])).max(0.)*(a[3].min(b[3])-a[1].max(b[1])).max(0.);i/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i).max(1.)}
fn dedup(mut obs:Vec<O>)->Vec<O>{
    obs.sort_by(|a,b|b.conf.total_cmp(&a.conf));let mut kept:Vec<O>=Vec::new();
    for o in obs {if !kept.iter().any(|p|iou(p.b,o.b)>0.40&&distance((p.x,p.y),(o.x,o.y))<1.2){kept.push(o);}}kept
}
fn evidence(o:&O)->(f64,f64){
    if o.valid<0.15{return (0.,0.);}
    let w=o.conf*o.valid;
    if o.white>0.75 {(w*o.white,0.)}
    else if o.dark>0.25&&o.white<0.4 {(0.,w*o.dark)}
    else if o.chroma>0.5&&o.white<0.1 {(0.,w*0.45)}else{(0.,0.)}
}
fn team(t:&Track)->(usize,f64){
    let sum=t.positive+t.negative;let certainty=if sum>0.{(t.positive-t.negative).abs()/sum}else{0.};
    if t.hits<4||sum<0.25||certainty<0.62 {(0,certainty)}else{(if t.positive>t.negative{1}else{2},certainty)}
}
fn cross(a:(f64,f64),b:(f64,f64),c:(f64,f64))->f64{(b.0-a.0)*(c.1-a.1)-(b.1-a.1)*(c.0-a.0)}
fn hull_area(mut p:Vec<(f64,f64)>)->f64{
    if p.len()<3{return 0.;}p.sort_by(|a,b|a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));p.dedup();
    if p.len()<3{return 0.;}let mut h=Vec::new();
    for &v in &p {while h.len()>=2&&cross(h[h.len()-2],h[h.len()-1],v)<=0.{h.pop();}h.push(v);}
    let n=h.len();for &v in p.iter().rev().skip(1){while h.len()>n&&cross(h[h.len()-2],h[h.len()-1],v)<=0.{h.pop();}h.push(v);}
    h.windows(2).map(|v|v[0].0*v[1].1-v[0].1*v[1].0).sum::<f64>().abs()/2.
}
fn segment_distance(p:(f64,f64),a:(f64,f64),b:(f64,f64))->f64{
    let dx=b.0-a.0;let dy=b.1-a.1;let t=(((p.0-a.0)*dx+(p.1-a.1)*dy)/(dx*dx+dy*dy).max(1e-10)).clamp(0.,1.);
    distance(p,(a.0+t*dx,a.1+t*dy))
}
fn links(own:&[&P],opponents:&[&P])->usize{
    let mut count=0;for i in 0..own.len(){for j in i+1..own.len(){let a=(own[i].x,own[i].y);let b=(own[j].x,own[j].y);let d=distance(a,b);
        if d>=2.&&d<=12.&&!opponents.iter().any(|o|segment_distance((o.x,o.y),a,b)<1.){count+=1;}
    }}count
}
// count,centerX,centerY,length,width,hullArea,meanNearestOpponent,clearLinks
fn describe(own:&[&P],other:&[&P])->[f32;8]{
    if own.is_empty(){return [0.;8];}let n=own.len() as f64;
    let minx=own.iter().map(|p|p.x).fold(f64::INFINITY,f64::min);let maxx=own.iter().map(|p|p.x).fold(f64::NEG_INFINITY,f64::max);
    let miny=own.iter().map(|p|p.y).fold(f64::INFINITY,f64::min);let maxy=own.iter().map(|p|p.y).fold(f64::NEG_INFINITY,f64::max);
    let near=if other.is_empty(){0.}else{own.iter().map(|p|other.iter().map(|o|distance((p.x,p.y),(o.x,o.y))).fold(f64::INFINITY,f64::min)).sum::<f64>()/n};
    [n,own.iter().map(|p|p.x).sum::<f64>()/n,own.iter().map(|p|p.y).sum::<f64>()/n,maxx-minx,maxy-miny,hull_area(own.iter().map(|p|(p.x,p.y)).collect()),near,links(own,other) as f64].map(|x|x as f32)
}
fn gate(source:f64,white:usize,dark:usize,unknown:usize)->bool{source>=1080.&&white==5&&dark==5&&unknown==0}

pub fn run(input:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>>{
    let start=Instant::now();let mut r=BufReader::new(File::open(input)?);let mut magic=[0;8];r.read_exact(&mut magic)?;
    if &magic!=b"TACTIN01"{return Err("Wrong tactics magic".into());}let nf=u32r(&mut r)?;if nf!=1800{return Err("Need full1800 observations".into());}
    let mut pitch=[0.;5];for x in &mut pitch{*x=f64r(&mut r)?;}if !pitch.iter().all(|x|x.is_finite()&&*x>0.){return Err("Invalid pitch".into());}
    let mut frames=Vec::new();let mut tracks:Vec<Track>=Vec::new();let mut previous=899.;let mut duplicates=0;let mut rejected=0;
    for k in 0..nf{
        let source=f64r(&mut r)?;let time=f64r(&mut r)?;let n=u32r(&mut r)?;
        if !source.is_finite()||source<=previous||source>=1800.||source<900.||n>64||!time.is_finite()||time<0.||time>=900.{return Err("Invalid tactics timeline".into());}previous=source;
        let mut obs=Vec::new();for _ in 0..n{
            let _original_id=u32r(&mut r)?;let x=f64r(&mut r)?;let y=f64r(&mut r)?;let mut b=[0.;4];for v in &mut b{*v=f64r(&mut r)?;}
            let conf=f64r(&mut r)?;let white=f64r(&mut r)?;let dark=f64r(&mut r)?;let chroma=f64r(&mut r)?;let valid=f64r(&mut r)?;
            if ![x,y,conf,white,dark,chroma,valid].iter().chain(b.iter()).all(|v|v.is_finite())||[conf,white,dark,chroma,valid].iter().any(|v|*v<0.||*v>1.){return Err("Invalid observation".into());}
            if conf<0.25||x<0.||x>pitch[0]||y<0.||y>pitch[1]||b[2]<=b[0]||b[3]<=b[1]{rejected+=1;continue;}
            obs.push(O{x,y,b,conf,white,dark,chroma,valid});
        }
        let before=obs.len();let obs=dedup(obs);duplicates+=before-obs.len();let mut pairs=Vec::new();
        for (j,o) in obs.iter().enumerate(){for (i,t) in tracks.iter().enumerate(){let dt=source-t.last;if dt<=0.||dt>1.{continue;}
            let predicted=(t.p.x+t.p.vx*dt,t.p.y+t.p.vy*dt);let d=distance(predicted,(o.x,o.y));if d>3.||distance((t.p.x,t.p.y),(o.x,o.y))>4.{continue;}
            let (pos,neg)=evidence(o);let (old,c)=team(t);let mismatch=(old==1&&neg>0.)||(old==2&&pos>0.);let cost=d+if mismatch&&c>0.8{2.5}else{0.};
            if cost<3.{pairs.push((cost,i,j));}
        }}pairs.sort_by(|a,b|a.0.total_cmp(&b.0));let mut used_t=vec![false;tracks.len()];let mut ids=vec![None;obs.len()];
        for (_,i,j) in pairs{if !used_t[i]&&ids[j].is_none(){used_t[i]=true;ids[j]=Some(i);}}
        let mut people=Vec::new();for (j,o) in obs.iter().enumerate(){
            let (pos,neg)=evidence(o);let id=if let Some(i)=ids[j]{i}else{let i=tracks.len();tracks.push(Track{last:source,p:P{id:i,x:o.x,y:o.y,vx:0.,vy:0.,conf:o.conf},positive:0.,negative:0.,hits:0});i};
            let t=&mut tracks[id];let dt=source-t.last;let (vx,vy)=if dt>0.{let vx=(o.x-t.p.x)/dt;let vy=(o.y-t.p.y)/dt;let scale=(8./vx.hypot(vy).max(8.)).min(1.);(0.5*t.p.vx+0.5*vx*scale,0.5*t.p.vy+0.5*vy*scale)}else{(0.,0.)};
            t.p=P{id,x:o.x,y:o.y,vx,vy,conf:o.conf};t.last=source;t.positive+=pos;t.negative+=neg;t.hits+=1;people.push(t.p.clone());
        }frames.push(Frame{source,time,people});if k%200==0{eprintln!("tactics {k}/{nf}");}
    }
    let mut tail=[0];if r.read(&mut tail)?!=0{return Err("Trailing tactics bytes".into());}
    fs::create_dir(out)?;let mut w=output(&out.join("tactics.bin"))?;w.write_all(b"TACTOUT1")?;w.write_all(&(nf as u32).to_le_bytes())?;for x in pitch{w.write_all(&(x as f32).to_le_bytes())?;}
    let mut full=0;let mut candidates=output(&out.join("candidates.jsonl"))?;let mut previous_metrics:Option<([f32;8],[f32;8])>=None;let mut last_candidate=-100.;let mut candidate_count=0;let mut known=0;let mut total=0;
    for f in &frames{
        let a:Vec<&P>=f.people.iter().filter(|p|team(&tracks[p.id]).0==1).collect();let b:Vec<&P>=f.people.iter().filter(|p|team(&tracks[p.id]).0==2).collect();
        known+=a.len()+b.len();total+=f.people.len();let unknown=f.people.len()-a.len()-b.len();let accepted=gate(f.source,a.len(),b.len(),unknown);if accepted{full+=1;}
        let ma=describe(&a,&b);let mb=describe(&b,&a);let mut event_score=0.;
        if let Some((pa,pb))=previous_metrics{if accepted {event_score=((ma[7]-pa[7]).max(0.)+(mb[7]-pb[7]).max(0.)) as f64;}}
        previous_metrics=if accepted{Some((ma,mb))}else{None};
        if event_score>=2.&&f.time-last_candidate>15.{writeln!(candidates,"{{\"presentation_seconds\":{},\"source_pts\":{},\"score\":{},\"reason\":\"increase in geometric unblocked teammate links; not validated good play\"}}",f.time,f.source,event_score)?;last_candidate=f.time;candidate_count+=1;}
        w.write_all(&f.source.to_le_bytes())?;w.write_all(&f.time.to_le_bytes())?;w.write_all(&(f.people.len() as u32).to_le_bytes())?;w.write_all(&(accepted as u32).to_le_bytes())?;
        for v in ma.into_iter().chain(mb){w.write_all(&v.to_le_bytes())?;}
        for p in &f.people{let (t,c)=team(&tracks[p.id]);w.write_all(&(p.id as u32).to_le_bytes())?;w.write_all(&(t as u32).to_le_bytes())?;for v in [p.x,p.y,p.vx,p.vy,p.conf,c]{w.write_all(&(v as f32).to_le_bytes())?;}}
    }w.flush()?;candidates.flush()?;
    let mut summary=output(&out.join("summary.json"))?;
    writeln!(summary,"{{\"frames\":{nf},\"tracks\":{},\"known_team_observations\":{known},\"total_observations\":{total},\"complete_5v5_frames_after_kickoff\":{full},\"candidate_windows\":{candidate_count},\"duplicates_removed\":{duplicates},\"low_confidence_or_outside_rejected\":{rejected},\"wall_seconds\":{},\"team_method\":\"retrospective shirt color evidence per provisional track; no verified identities\",\"candidate_method\":\"increase of at least2 geometric links, exact5+5coverage,15s separation; unvalidated\"}}",tracks.len(),start.elapsed().as_secs_f64())?;summary.flush()?;Ok(())
}

#[cfg(test)]mod tests{
    use super::*;
    fn p(id:usize,x:f64,y:f64)->P{P{id,x,y,vx:0.,vy:0.,conf:0.9}}
    #[test]fn rectangle_hull_not_bounding_proxy(){assert!((hull_area(vec![(0.,0.),(4.,0.),(4.,3.),(0.,3.),(2.,1.)])-12.).abs()<1e-9);assert_eq!(hull_area(vec![(0.,0.),(1.,1.),(2.,2.)]),0.);}
    #[test]fn opposition_blocks_only_near_segment(){let a=p(0,0.,0.);let b=p(1,8.,0.);let c=p(2,4.,0.3);let d=p(3,4.,2.);assert_eq!(links(&[&a,&b],&[&c]),0);assert_eq!(links(&[&a,&b],&[&d]),1);}
    #[test]fn kickoff_and_coverage_gate(){assert!(!gate(1079.,5,5,0));assert!(!gate(1100.,5,4,1));assert!(!gate(1100.,6,5,0));assert!(gate(1100.,5,5,0));}
    #[test]fn neutral_history_is_not_forced_team(){let t=Track{last:0.,p:p(0,0.,0.),positive:1.,negative:1.,hits:20};assert_eq!(team(&t).0,0);}
    #[test]fn ambiguous_shirt_does_not_become_white(){let o=O{x:1.,y:1.,b:[0.,0.,10.,20.],conf:0.9,white:0.65,dark:0.1,chroma:0.,valid:1.};assert_eq!(evidence(&o),(0.,0.));let mut b=o.clone();b.white=0.1;b.dark=0.7;assert!(evidence(&b).1>0.);}
    #[test]fn adjacent_nonoverlapping_people_survive(){let o=O{x:1.,y:1.,b:[0.,0.,10.,20.],conf:0.9,white:0.8,dark:0.,chroma:0.,valid:1.};let mut b=o.clone();b.x+=0.2;b.b=[11.,0.,21.,20.];assert_eq!(dedup(vec![o,b]).len(),2);}
    #[test]fn observed_descriptors_are_team_symmetric(){let a=p(0,0.,0.);let b=p(1,4.,0.);let c=p(2,0.,3.);let r=describe(&[&a,&b],&[&c]);assert_eq!(r[0],2.);assert_eq!(r[3],4.);assert_eq!(r[4],0.);}
}
