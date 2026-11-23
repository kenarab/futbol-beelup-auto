//! Complete-window, conservative RGB photo surfaces. No sparse-alpha player erasure.
use super::{V,Mat,mv,mt,look,unproject,project,f64r,u32r,output};
use super::hybrid::{mat,ground,pixel};
use super::replay::Vertex;
use std::{fs::{self,File},io::{self,Read,Write,BufReader,BufWriter},path::Path,time::{Instant,Duration}};
#[derive(Clone)] struct Obs {id:usize,b:[f64;4],foot:(f64,f64),world:V,conf:f64}
struct Key {t:f64,people:Vec<Obs>,balls:Vec<(f64,f64,f64)>}
#[derive(Clone,Copy)] struct TV {v:Vertex,uv:(f64,f64)}

fn rgb(image:&[u8],u:f64,v:f64)->[u8;3] {
    if !u.is_finite()||!v.is_finite()||u<0.||v<0.||u>=1023.||v>=1023.{return [20,25,20];}
    let x=u as usize;let y=v as usize;let a=u-x as f64;let b=v-y as f64;let mut c=[0;3];
    for k in 0..3 {c[k]=((1.-a)*(1.-b)*image[(y*1024+x)*3+k] as f64+a*(1.-b)*image[(y*1024+x+1)*3+k] as f64+(1.-a)*b*image[((y+1)*1024+x)*3+k] as f64+a*b*image[((y+1)*1024+x+1)*3+k] as f64).round() as u8;}
    c
}
fn edge(a:Vertex,b:Vertex,x:f64,y:f64)->f64{(b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x)}
fn triangle(v:[TV;3],source:&[u8],image:&mut[u8],z:&mut[f64],w:usize,h:usize) {
    if v.iter().any(|p|!p.v.z.is_finite()||p.v.z<=0.01){return;}
    let area=edge(v[0].v,v[1].v,v[2].v.x,v[2].v.y);if area.abs()<1e-8{return;}
    let x0=v.iter().map(|p|p.v.x).fold(f64::INFINITY,f64::min).floor().max(0.) as usize;
    let x1=v.iter().map(|p|p.v.x).fold(f64::NEG_INFINITY,f64::max).ceil().min(w as f64-1.) as isize;
    let y0=v.iter().map(|p|p.v.y).fold(f64::INFINITY,f64::min).floor().max(0.) as usize;
    let y1=v.iter().map(|p|p.v.y).fold(f64::NEG_INFINITY,f64::max).ceil().min(h as f64-1.) as isize;
    if x1<x0 as isize||y1<y0 as isize{return;}
    for y in y0..=y1 as usize {for x in x0..=x1 as usize {
        let a=edge(v[1].v,v[2].v,x as f64+0.5,y as f64+0.5)/area;let b=edge(v[2].v,v[0].v,x as f64+0.5,y as f64+0.5)/area;let c=1.-a-b;
        if a< -1e-7||b< -1e-7||c< -1e-7{continue;}
        let weights=[a/v[0].v.z,b/v[1].v.z,c/v[2].v.z];let sum=weights.iter().sum::<f64>();let depth=1./sum;let i=y*w+x;
        if depth<z[i]{let u=weights.iter().enumerate().map(|(j,t)|t*v[j].uv.0).sum::<f64>()/sum;let vv=weights.iter().enumerate().map(|(j,t)|t*v[j].uv.1).sum::<f64>()/sum;
            image[3*i..3*i+3].copy_from_slice(&rgb(source,u,vv));z[i]=depth;}
    }}
}
fn iou(a:[f64;4],b:[f64;4])->f64{let intersect=(a[2].min(b[2])-a[0].max(b[0])).max(0.)*(a[3].min(b[3])-a[1].max(b[1])).max(0.);intersect/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersect).max(1.)}
fn mix(a:f64,b:f64,t:f64)->f64 {a+(b-a)*t}
fn sprite(o:&Obs,lens:[f64;6],pose:Mat,c:V)->Option<Vec<(V,(f64,f64))>> {
    let normal=V(o.world.0-c.0,o.world.1-c.1,0.).unit();let mut result=Vec::new();
    for y in 0..9 {for x in 0..5 {let u=mix(o.b[0],o.b[2],x as f64/4.);let v=mix(o.b[1],o.b[3],y as f64/8.);let ray=mt(pose,unproject(u,v,lens));let den=normal.dot(ray);
        if den<=0.02{return None;}let p=c.add(ray.mul(normal.dot(o.world.sub(c))/den));
        if !p.0.is_finite()||!p.1.is_finite()||!p.2.is_finite(){return None;}result.push((p,(u,v)));
    }}Some(result)
}
fn camera(base:Mat,c:V,x:f64)->(Mat,V){let pos=c.add(base[0].mul(x));(look(base,pos,c.add(base[2].mul(12.))),pos)}

pub fn run(config:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>> {
    let started=Instant::now();let mut input=BufReader::with_capacity(8<<20,File::open(config)?);let mut magic=[0;8];input.read_exact(&mut magic)?;
    if &magic!=b"FMATCH01"{return Err("Wrong match protocol".into());}
    let nf=u32r(&mut input)?;let w=u32r(&mut input)?;let h=u32r(&mut input)?;let nk=u32r(&mut input)?;
    if nf==0||nf>25000||w!=960||h!=540||nk!=1800{return Err("Full-window bounds changed".into());}
    let mut lens=[0.;6];for v in &mut lens{*v=f64r(&mut input)?;}let c=V(f64r(&mut input)?,f64r(&mut input)?,f64r(&mut input)?);let pose=mat(&mut input)?;let view=mat(&mut input)?;
    let base=[mt(pose,view[0]),mt(pose,view[1]),mt(pose,view[2])];
    let length=f64r(&mut input)?;let width=f64r(&mut input)?;let goal_mid=f64r(&mut input)?;let goal_w=f64r(&mut input)?;let goal_h=f64r(&mut input)?;
    let views=[mat(&mut input)?,mat(&mut input)?,mat(&mut input)?];let mut background=vec![0;1024*1024*3];input.read_exact(&mut background)?;
    let mut keys:Vec<Key>=Vec::new();let mut next_id=0;
    for _ in 0..nk {
        let t=f64r(&mut input)?;let n=u32r(&mut input)?;if n>150||!t.is_finite()||keys.last().map_or(false,|k|t<=k.t){return Err("Invalid detector record".into());}
        let mut candidates=Vec::new();let mut balls=Vec::new();
        for _ in 0..n {
            let vi=u32r(&mut input)?;let class=u32r(&mut input)?;let conf=f64r(&mut input)?;let mut b=[0.;4];for v in &mut b{*v=f64r(&mut input)?;}
            if vi>=3||!conf.is_finite()||!b.iter().all(|v|v.is_finite())||b[2]<=b[0]||b[3]<=b[1]{continue;}
            let fx=1024./(2.*40f64.to_radians().tan());
            let source_uv=|x:f64,y:f64|project(mv(views[vi],V((x-512.)/fx,(y-384.)/fx,1.).unit()),lens);
            let foot=source_uv((b[0]+b[2])/2.,if class==0{(b[1]+b[3])/2.}else{b[3]});
            let world=match ground(foot,lens,pose,c){Some((p,_))=>p,None=>continue};
            if world.0< -1.5||world.0>length+1.5||world.1< -1.5||world.1>width+1.5{continue;}
            if class==0 {if conf>0.45{balls.push((foot.0,foot.1,conf));}continue;}
            let mut source=[f64::INFINITY,f64::INFINITY,f64::NEG_INFINITY,f64::NEG_INFINITY];
            for yy in 0..3 {for xx in 0..3 {let (u,v)=source_uv(mix(b[0],b[2],xx as f64/2.),mix(b[1],b[3],yy as f64/2.));source[0]=source[0].min(u);source[1]=source[1].min(v);source[2]=source[2].max(u);source[3]=source[3].max(v);}}
            let px=(source[2]-source[0])*0.12+2.;let py=(source[3]-source[1])*0.10+2.;source=[(source[0]-px).clamp(1.,1022.),(source[1]-py).clamp(1.,1022.),(source[2]+px).clamp(1.,1022.),(source[3]+py).clamp(1.,1022.)];
            if source[2]-source[0]<3.||source[3]-source[1]<5.{continue;}
            candidates.push(Obs{id:0,b:source,foot,world,conf});
        }
        candidates.sort_by(|a,b|b.conf.total_cmp(&a.conf));let mut people:Vec<Obs>=Vec::new();
        for o in candidates {if !people.iter().any(|p|iou(p.b,o.b)>0.55&&(p.foot.0-o.foot.0).hypot(p.foot.1-o.foot.1)<(p.b[2]-p.b[0]).max(o.b[2]-o.b[0])){people.push(o);}}
        let mut used=Vec::new();for o in &mut people {
            let found=keys.last().and_then(|key|key.people.iter().filter(|p|!used.contains(&p.id)).map(|p|(p.id,p.world.sub(o.world).dot(p.world.sub(o.world)).sqrt())).filter(|(_,d)|*d<2.5).min_by(|a,b|a.1.total_cmp(&b.1)));
            o.id=if let Some((id,_))=found{id}else{next_id+=1;next_id};used.push(o.id);
        }
        keys.push(Key{t,people,balls});
    }
    let mut tail=[0];if input.read(&mut tail)?!=0{return Err("Trailing match config".into());}
    fs::create_dir(out)?;let mut motion=output(&out.join("actors.jsonl"))?;
    writeln!(motion,"{{\"format\":\"visible RGB photo-surfaces in3D\",\"source_start\":900,\"source_end\":1800,\"texture\":\"appearance.mp4\",\"goals\":[{length},{width},{goal_mid},{goal_w},{goal_h}],\"unknown_people\":\"kept visible in source-photo fallback, not guessed3D\"}}")?;
    let focal=w as f64/(4.*40f64.to_radians().tan());let n=w*h;let phases=17;let mut maps:Vec<Vec<[f32;2]>>=Vec::new();
    for phase in 0..phases {
        let x=-0.08+0.16*phase as f64/(phases-1) as f64;let (cam,pos)=camera(base,c,x);let mut map=vec![[-1.;2];n];
        for y in 0..h {for xx in 0..w {
            let theta=2.*((xx as f64+0.5-w as f64/2.)/(2.*focal)).atan();let yy=(y as f64+0.5-h as f64/2.)/focal*(1.+theta.cos())/2.;let ray=mv(cam,V(theta.sin(),yy,theta.cos()).unit());
            let mut src=mv(pose,ray);if ray.2< -0.015{let p=pos.add(ray.mul(-pos.2/ray.2));if p.0>=0.&&p.0<=length&&p.1>=0.&&p.1<=width{src=mv(pose,p.sub(c).unit());}}
            if src.0.hypot(src.1).atan2(src.2)>92f64.to_radians(){continue;}let (u,v)=project(src,lens);
            if u>=0.&&v>=0.&&u<1023.&&v<1023.&&(u-lens[0]).hypot(v-lens[1])<lens[5]{map[y*w+xx]=[u as f32,v as f32];}
        }}maps.push(map);
    }
    let mut raw=BufReader::with_capacity(4<<20,io::stdin().lock());let mut video=BufWriter::with_capacity(1<<20,io::stdout().lock());
    let mut cursor=0;let mut last_pts=899.;let mut last_flush=Instant::now();let mut source=vec![0;1024*1024*3];let mut min_people=usize::MAX;let mut max_people=0;let mut observation_frames=0;
    for index in 0..nf {
        if started.elapsed()>Duration::from_secs(3500){return Err("Render wall budget exhausted".into());}
        let pts=f64r(&mut raw)?;if pts<900.||pts>=1800.||pts<=last_pts{return Err("Source PTS outside complete window/order".into());}last_pts=pts;raw.read_exact(&mut source)?;
        while cursor+1<keys.len()&&keys[cursor+1].t<=pts{cursor+=1;}
        let key=&keys[cursor];let next=&keys[(cursor+1).min(keys.len()-1)];let blend=if next.t>key.t{((pts-key.t)/(next.t-key.t)).clamp(0.,1.)}else{0.};
        let mut sprites=Vec::new();let mut photo=source.clone();
        for o in &key.people {
            let mut o=o.clone();if let Some(other)=next.people.iter().find(|p|p.id==o.id){for k in 0..4{o.b[k]=mix(o.b[k],other.b[k],blend);}o.foot=(mix(o.foot.0,other.foot.0,blend),mix(o.foot.1,other.foot.1,blend));if let Some((p,_))=ground(o.foot,lens,pose,c){o.world=p;}}
            if let Some(vertices)=sprite(&o,lens,pose,c){
                for y in o.b[1].floor() as usize..o.b[3].ceil().min(1023.) as usize {let x0=o.b[0].floor() as usize;let x1=o.b[2].ceil().min(1023.) as usize;let a=(y*1024+x0)*3;let b=(y*1024+x1)*3;photo[a..b].copy_from_slice(&background[a..b]);}
                sprites.push((o,vertices));
            }
        }
        min_people=min_people.min(sprites.len());max_people=max_people.max(sprites.len());if !sprites.is_empty(){observation_frames+=1;}
        let x=0.08*((pts-900.)/60.*std::f64::consts::TAU).sin();let (cam,pos)=camera(base,c,x);let location=(x+0.08)/0.16*(phases-1) as f64;let ia=(location.floor() as usize).min(phases-1);let ib=(ia+1).min(phases-1);let f=location-ia as f64;
        let mut image=vec![0;n*3];for i in 0..n {let a=maps[ia][i];let b=maps[ib][i];if a[0]>=0.&&b[0]>=0.{let u=mix(a[0] as f64,b[0] as f64,f);let v=mix(a[1] as f64,b[1] as f64,f);image[i*3..i*3+3].copy_from_slice(&rgb(&photo,u,v));}}
        let mut z=vec![f64::INFINITY;n];let mut entries=Vec::new();
        for (o,vertices) in &sprites {
            let projected:Vec<TV>=vertices.iter().map(|&(p,uv)|TV{v:pixel(p,cam,pos,focal,w,h,[0;3]),uv}).collect();
            for y in 0..8 {for xx in 0..4 {let a=y*5+xx;for face in [[a,a+1,a+5],[a+1,a+6,a+5]]{triangle(face.map(|i|projected[i]),&source,&mut image,&mut z,w,h);}}}
            entries.push(format!("{{\"id\":{},\"foot\":[{},{},{}],\"source_box\":{:?},\"confidence\":{}}}",o.id,o.world.0,o.world.1,o.world.2,o.b,o.conf));
        }
        writeln!(motion,"{{\"index\":{},\"source_pts\":{},\"people\":[{}],\"ball_candidates\":[{}]}}",index,pts,entries.join(","),key.balls.iter().map(|(u,v,c)|format!("[{}, {}, {}]",u,v,c)).collect::<Vec<_>>().join(","))?;
        video.write_all(&image)?;
        // StdoutLock is line buffered: binary pixels may leave an arbitrary
        // suffix buffered. Release the complete frame before awaiting input.
        // This flush targets the IPC pipe, never a disk log or output file.
        video.flush()?;
        if last_flush.elapsed()>Duration::from_secs(3){motion.flush()?;eprintln!("progress {index}/{nf} pts{pts}");last_flush=Instant::now();}
    }
    video.flush()?;motion.flush()?;let mut metrics=output(&out.join("metrics.json"))?;
    writeln!(metrics,"{{\"status\":\"completed\",\"frames\":{nf},\"last_source_pts\":{last_pts},\"min_modeled_people\":{min_people},\"max_modeled_people\":{max_people},\"frames_with_modeled_people\":{observation_frames},\"elapsed_seconds\":{},\"retention\":\"RGB rectangles retained; uncertain/untracked players remain visible in photo layer\",\"surface\":\"upright visible photo surfaces, not closed human reconstruction\"}}",started.elapsed().as_secs_f64())?;metrics.flush()?;
    if let Ok(io)=fs::read_to_string("/proc/self/io"){let mut f=output(&out.join("engine-io.txt"))?;f.write_all(io.as_bytes())?;}Ok(())
}

#[cfg(test)]mod tests{use super::*;#[test]fn adjacent_players_not_deduplicated_by_nonoverlap(){assert_eq!(iou([0.,0.,10.,20.],[11.,0.,21.,20.]),0.);assert!((iou([0.,0.,10.,20.],[0.,0.,10.,20.])-1.).abs()<1e-12);}#[test]fn source_rgb_black_kit_is_opaque(){let a=vec![0;1024*1024*3];assert_eq!(rgb(&a,500.3,500.7),[0,0,0]);}}
