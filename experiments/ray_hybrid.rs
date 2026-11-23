//! Photographic background with sparse visible actor surfaces and procedural goals.
use super::{f64r,u32r,unproject,project,mt,mv,look,output,median,Mat,V};
use super::replay::{Vertex,triangle};
use std::{fs::{self,File},io::{Read,Write,BufReader},path::Path,time::Instant};

pub(super) fn mat(r:&mut impl Read)->std::io::Result<Mat> {
    Ok([V(f64r(r)?,f64r(r)?,f64r(r)?),V(f64r(r)?,f64r(r)?,f64r(r)?),V(f64r(r)?,f64r(r)?,f64r(r)?)])
}
pub(super) fn ground(uv:(f64,f64),lens:[f64;6],r:Mat,c:V)->Option<(V,f64)> {
    let d=mt(r,unproject(uv.0,uv.1,lens));
    if d.2>=-0.015 {return None;}
    let distance=-c.2/d.2;
    Some((c.add(d.mul(distance)),distance))
}
fn sample_depth(depth:&[f32],x:f64,y:f64)->f64 {
    let mut a=Vec::new();
    for dy in -2..=2 {for dx in -2..=2 {
        let xx=x.round() as isize+dx;let yy=y.round() as isize+dy;
        if xx>=0&&xx<1024&&yy>=0&&yy<1024 {
            let d=depth[yy as usize*1024+xx as usize] as f64;
            if d.is_finite()&&d>0. {a.push(d);}
        }
    }}
    if a.is_empty(){f64::NAN}else{median(&mut a)}
}
fn palette(c:[u8;3])->u8 {(c[0]&224)|((c[1]>>3)&28)|(c[2]>>6)}
fn color(c:u8)->[u8;3] {[(c&224)+16,((c&28)<<3)+16,((c&3)<<6)+32]}
fn quantize(v:f64,origin:f64,step:f64)->u16 {((v-origin)/step).round().clamp(0.,65535.) as u16}
pub(super) fn pixel(p:V,camera:Mat,pos:V,f:f64,w:usize,h:usize,c:[u8;3])->Vertex {
    let q=mt(camera,p.sub(pos));
    let denominator=(q.2+q.0.hypot(q.2))/2.;
    Vertex{x:q.0/denominator*f+w as f64/2.,y:q.1/denominator*f+h as f64/2.,z:q.2,c,range:q.dot(q).sqrt()}
}
pub(super) fn dot(v:Vertex,radius:i32,image:&mut[u8],zbuf:&mut[f64],w:usize,h:usize) {
    if !v.z.is_finite()||v.z<=0.01{return;}
    for y in -radius..=radius {for x in -radius..=radius {
        if x*x+y*y>radius*radius{continue;}
        let xx=v.x.round() as i32+x;let yy=v.y.round() as i32+y;
        if xx<0||yy<0||xx>=w as i32||yy>=h as i32{continue;}
        let i=yy as usize*w+xx as usize;
        if v.z<zbuf[i] {zbuf[i]=v.z;image[i*3..i*3+3].copy_from_slice(&v.c);}
    }}
}
struct Actor {bbox:[f64;4],foot:(f64,f64),distance:f64,scale:f64}

pub fn run(input_path:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>> {
    let started=Instant::now();let mut r=BufReader::with_capacity(8<<20,File::open(input_path)?);
    let mut magic=[0;8];r.read_exact(&mut magic)?;
    if &magic!=b"FHYBR001" {return Err("Wrong hybrid protocol".into());}
    let nf=u32r(&mut r)?;let gw=u32r(&mut r)?;let gh=u32r(&mut r)?;let na=u32r(&mut r)?;
    let w=u32r(&mut r)?;let h=u32r(&mut r)?;let fps=f64r(&mut r)?;
    if nf!=75||gw!=12||gh!=24||na!=10||w!=720||h!=540||fps!=25. {return Err("Hybrid pilot bounds changed".into());}
    let mut lens=[0.;6];for v in &mut lens {*v=f64r(&mut r)?;}
    let c=V(f64r(&mut r)?,f64r(&mut r)?,f64r(&mut r)?);let pose=mat(&mut r)?;let view=mat(&mut r)?;
    let base=[mt(pose,view[0]),mt(pose,view[1]),mt(pose,view[2])];
    let (length,width,g,goal_w,goal_h)=(f64r(&mut r)?,f64r(&mut r)?,f64r(&mut r)?,f64r(&mut r)?,f64r(&mut r)?);
    if !lens.iter().all(|x|x.is_finite())||lens[2]<=0.||c.2<=0.||goal_h<=0. {return Err("Invalid hybrid calibration".into());}
    let mut actors=Vec::new();
    for _ in 0..na {
        let mut bbox=[0.;4];for v in &mut bbox {*v=f64r(&mut r)?;}
        let foot=(f64r(&mut r)?,f64r(&mut r)?);
        let (_,distance)=ground(foot,lens,pose,c).ok_or("Actor foot above horizon")?;
        actors.push(Actor{bbox,foot,distance,scale:0.});
    }
    let mut dbytes=vec![0;1024*1024*4];r.read_exact(&mut dbytes)?;
    let depth:Vec<f32>=dbytes.chunks_exact(4).map(|b|f32::from_le_bytes(b.try_into().unwrap())).collect();drop(dbytes);
    let mut labels=vec![0;1024*1024];r.read_exact(&mut labels)?;
    let mut background=vec![0;1024*1024*3];r.read_exact(&mut background)?;
    let sites=na*gw*gh;let mut valid=vec![false;sites];let mut ranges=vec![0.;sites];let mut uvs=Vec::new();
    for (id,a) in actors.iter_mut().enumerate() {
        let foot_depth=sample_depth(&depth,a.foot.0,a.foot.1);
        if !foot_depth.is_finite(){return Err("No valid foot depth".into());}
        a.scale=a.distance/foot_depth;
        for yy in 0..gh {for xx in 0..gw {
            let u=a.bbox[0]+(a.bbox[2]-a.bbox[0])*(xx as f64+0.5)/gw as f64;
            let v=a.bbox[1]+(a.bbox[3]-a.bbox[1])*(yy as f64+0.5)/gh as f64;
            let i=id*gw*gh+yy*gw+xx;uvs.push((u,v));
            if !(0.0..1024.0).contains(&u)||!(0.0..1024.0).contains(&v){continue;}
            let (foot,_)=ground(a.foot,lens,pose,c).unwrap();
            let ray=mt(pose,unproject(u,v,lens));
            let normal=V(foot.0-c.0,foot.1-c.1,0.).unit();
            let plane_distance=normal.dot(foot.sub(c))/normal.dot(ray);
            let neural=sample_depth(&depth,u,v)*a.scale;
            let relief=if neural.is_finite(){(neural-plane_distance).clamp(-0.15,0.15)}else{0.};
            let d=plane_distance+relief;
            let p=c.add(ray.mul(d));
            if labels[v as usize*1024+u as usize]==(id+1) as u8&&d.is_finite()&&p.2>0.06&&p.2<2.8&&p.sub(foot).0.hypot(p.sub(foot).1)<1.5 {
                valid[i]=true;ranges[i]=d;
            }
        }}
    }
    let chosen:Vec<usize>=(0..sites).filter(|&i|valid[i]).collect();
    if chosen.len()<100{return Err("Insufficient visible actor surface".into());}
    let mut remap=vec![usize::MAX;sites];for (i,&old) in chosen.iter().enumerate(){remap[old]=i;}
    let mut faces=Vec::new();
    for actor in 0..na {for y in 0..gh-1 {for x in 0..gw-1 {
        let a=actor*gw*gh+y*gw+x;for face in [[a,a+1,a+gw],[a+1,a+gw+1,a+gw]] {
            if face.iter().all(|&i|valid[i]){faces.push(face.map(|i|remap[i]));}
        }
    }}}
    fs::create_dir(out)?;
    let mut photo=output(&out.join("background.rgb"))?;photo.write_all(&background)?;photo.flush()?;
    let mut states=Vec::new();let mut pts=Vec::new();let mut colors=Vec::new();let mut balls=Vec::new();
    let mut last=-1.;let mut rejected=0;
    for _ in 0..nf {
        let time=f64r(&mut r)?;if !time.is_finite()||time<=last{return Err("Invalid native PTS".into());}last=time;pts.push(time);
        let mut feet=Vec::new();for _ in 0..na {let uv=(f64r(&mut r)?,f64r(&mut r)?);feet.push(ground(uv,lens,pose,c));}
        let ball_uv=(f64r(&mut r)?,f64r(&mut r)?);let mut visible=[0];r.read_exact(&mut visible)?;
        balls.push(if visible[0]>0{ground(ball_uv,lens,pose,c).map(|(p,_)|V(p.0,p.1,0.11))}else{None});
        let mut current=Vec::new();let mut current_colors=Vec::new();
        for i in 0..sites {
            let uv=(f64r(&mut r)?,f64r(&mut r)?);let mut rgb=[0;3];r.read_exact(&mut rgb)?;
            if !valid[i]{continue;}
            let id=i/(gw*gh);let distance=feet[id].map_or(actors[id].distance,|(_,d)|d);
            let u=if uv.0.is_finite(){uv.0}else{uvs[i].0};let v=if uv.1.is_finite(){uv.1}else{uvs[i].1};
            let p=c.add(mt(pose,unproject(u,v,lens)).mul(ranges[i]+distance-actors[id].distance));
            let p=if p.2.is_finite()&&p.2>=-0.1&&p.2<=3.2{p}else{rejected+=1;c.add(mt(pose,unproject(uvs[i].0,uvs[i].1,lens)).mul(ranges[i]))};
            current.push(p);current_colors.push(palette(rgb));
        }
        states.push(current);colors.push(current_colors);
    }
    let mut tail=[0];if r.read(&mut tail)?!=0{return Err("Trailing hybrid input".into());}
    let mut lo=[f64::INFINITY;3];let mut hi=[f64::NEG_INFINITY;3];
    for frame in &states {for p in frame {for (k,v) in [p.0,p.1,p.2].iter().enumerate(){lo[k]=lo[k].min(*v);hi[k]=hi[k].max(*v);}}}
    let step=[(hi[0]-lo[0]).max(1e-6)/65535.,(hi[1]-lo[1]).max(1e-6)/65535.,(hi[2]-lo[2]).max(1e-6)/65535.];
    let mut model=output(&out.join("actors.bin"))?;
    model.write_all(b"FHACTOR1")?;for value in [nf,chosen.len(),faces.len(),na]{model.write_all(&(value as u32).to_le_bytes())?;}
    for value in lo.into_iter().chain(step){model.write_all(&value.to_le_bytes())?;}
    for face in &faces {for &v in face {model.write_all(&(v as u16).to_le_bytes())?;}}
    for &i in &chosen {model.write_all(&[(i/(gw*gh)) as u8])?;}
    let mut previous=vec![[0u16;3];chosen.len()];let mut error=0f64;
    for frame in 0..nf {
        model.write_all(&pts[frame].to_le_bytes())?;
        for (i,p) in states[frame].iter().enumerate(){for (k,v) in [p.0,p.1,p.2].iter().enumerate(){
            let q=quantize(*v,lo[k],step[k]);let delta=q.wrapping_sub(previous[i][k]);model.write_all(&delta.to_le_bytes())?;previous[i][k]=q;
            error=error.max((lo[k]+q as f64*step[k]-v).abs());
        }}
        model.write_all(&colors[frame])?;
        if let Some(p)=balls[frame]{model.write_all(&[1])?;for v in [p.0,p.1,p.2]{model.write_all(&(v as f32).to_le_bytes())?;}}else{model.write_all(&[0])?;model.write_all(&[0;12])?;}
    }model.flush()?;
    let mut video=output(&out.join("preview.rgb"))?;let focal=w as f64/(4.*34f64.to_radians().tan());
    let mut goals=Vec::new();for x in [0.,length]{let a=g-goal_w/2.;let b=g+goal_w/2.;goals.extend([(V(x,a,0.),V(x,a,goal_h)),(V(x,b,0.),V(x,b,goal_h)),(V(x,a,goal_h),V(x,b,goal_h))]);}
    for frame in 0..nf {
        let u=frame as f64/(nf-1) as f64;let pos=c.add(base[0].mul(0.35*(std::f64::consts::TAU*u).sin())).add(base[2].mul(-0.15));
        let camera=look(base,pos,c.add(base[2].mul(12.)));
        let mut image=vec![0;w*h*3];let mut zbuf=vec![f64::INFINITY;w*h];
        for y in 0..h {for x in 0..w {
            let theta=2.*((x as f64+0.5-w as f64/2.)/(2.*focal)).atan();
            let vertical=(y as f64+0.5-h as f64/2.)/focal*(1.+theta.cos())/2.;
            let ray=mv(camera,V(theta.sin(),vertical,theta.cos()).unit());
            let mut src=mv(pose,ray);
            if ray.2< -0.015 {let p=pos.add(ray.mul(-pos.2/ray.2));if p.0>=0.&&p.0<=length&&p.1>=0.&&p.1<=width{src=mv(pose,p.sub(c).unit());}}
            let (sx,sy)=project(src,lens);let xx=sx.round() as isize;let yy=sy.round() as isize;
            if xx>=0&&yy>=0&&xx<1024&&yy<1024&&(sx-lens[0]).hypot(sy-lens[1])<lens[5]{let k=(yy as usize*1024+xx as usize)*3;image[(y*w+x)*3..(y*w+x)*3+3].copy_from_slice(&background[k..k+3]);}
        }}
        let verts:Vec<Vertex>=states[frame].iter().enumerate().map(|(i,&p)|pixel(p,camera,pos,focal,w,h,color(colors[frame][i]))).collect();
        for face in &faces {triangle(face.map(|i|verts[i]),&mut image,&mut zbuf,w,h);}
        for &v in &verts {dot(v,1,&mut image,&mut zbuf,w,h);}
        for &(a,b) in &goals {for k in 0..100{let p=a.add(b.sub(a).mul(k as f64/99.));let v=pixel(p,camera,pos,focal,w,h,[235,238,230]);let radius=(focal*0.035/v.z).round().clamp(1.,4.) as i32;dot(v,radius,&mut image,&mut zbuf,w,h);}}
        if let Some(p)=balls[frame]{let v=pixel(p,camera,pos,focal,w,h,[250,250,240]);let radius=(focal*0.11/v.z).round().clamp(2.,10.) as i32;dot(v,radius,&mut image,&mut zbuf,w,h);}
        video.write_all(&image)?;
    }video.flush()?;
    let mut meta=output(&out.join("scene.json"))?;
    let per_actor:Vec<usize>=(0..na).map(|a|chosen.iter().filter(|&&i|i/(gw*gh)==a).count()).collect();
    writeln!(meta,"{{\"status\":\"completed\",\"frames\":{},\"vertices\":{},\"triangles\":{},\"players\":{},\"vertices_per_player\":{:?},\"elapsed_seconds\":{},\"quantization_max_error_m\":{},\"rejected_warps\":{},\"ball_visible_frames\":{},\"background\":\"photograph with orientation/ground-plane image warp, no stored background depth\",\"ball_height\":\"grounded assumption, unverified\",\"goals_L_W_g_width_height\":[{},{},{},{},{}]}}",nf,chosen.len(),faces.len(),na,per_actor,started.elapsed().as_secs_f64(),error,rejected,balls.iter().filter(|x|x.is_some()).count(),length,width,g,goal_w,goal_h)?;meta.flush()?;
    if let Ok(io)=fs::read_to_string("/proc/self/io"){let mut f=output(&out.join("engine-io.txt"))?;f.write_all(io.as_bytes())?;}
    Ok(())
}

#[cfg(test)] mod tests {
    use super::*;
    #[test] fn local_quantization_roundtrip_and_wrapping_delta(){let origin=-4.;let step=8./65535.;let mut prev=0u16;let mut decoded=0u16;for v in [-3.,3.,0.2,-2.9]{let q=quantize(v,origin,step);let d=q.wrapping_sub(prev);prev=q;decoded=decoded.wrapping_add(d);assert_eq!(decoded,q);assert!((origin+decoded as f64*step-v).abs()<=step/2.+1e-10);}}
    #[test] fn palette_covers_black_white_and_color(){assert_eq!(palette([0,0,0]),0);assert_eq!(palette([255,255,255]),255);assert!(color(palette([40,70,230]))[2]>150);}
    #[test] fn pannini_keeps_goalpost_vertical(){let camera=[V(1.,0.,0.),V(0.,1.,0.),V(0.,0.,1.)];let a=pixel(V(8.,0.,10.),camera,V(0.,0.,0.),260.,720,540,[255;3]);let b=pixel(V(8.,2.,10.),camera,V(0.,0.,0.),260.,720,540,[255;3]);assert!((a.x-b.x).abs()<1e-12);assert!(b.y>a.y);assert!(a.x<720.);}
}
