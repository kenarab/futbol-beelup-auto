//! Standing, connected observed silhouettes. Geometry is a stated prior, not recovered backs.
use super::{V,Mat,mv,mt,project,output,f64r,u32r};
use super::hybrid::{mat,ground};
use std::{collections::VecDeque,fs,io::{self,Read,Write,BufReader},path::Path,time::Instant};
const W:usize=64;const H:usize=128;
#[path="ray_continuity.rs"]pub mod continuity;
fn f32r(r:&mut impl Read)->io::Result<f64>{let mut b=[0;4];r.read_exact(&mut b)?;Ok(f32::from_le_bytes(b)as f64)}
fn wf(w:&mut impl Write,x:f64)->io::Result<()>{w.write_all(&(x as f32).to_le_bytes())}
#[derive(Clone)]struct Raw{view:usize,kind:usize,score:f64,b:[f64;4],kp:[[f64;3];17],mask:Vec<u8>}
#[derive(Clone)]struct Body{id:u32,score:f64,foot:V,normal:V,height:f64,flags:u32,b:[f64;4],nodes:Vec<(V,(f64,f64))>,mask:Vec<u8>,pose:[[f64;3];17],view:usize,view_box:[f64;4]}
fn iou(a:[f64;4],b:[f64;4])->f64{
    let s=(a[2].min(b[2])-a[0].max(b[0])).max(0.)*(a[3].min(b[3])-a[1].max(b[1])).max(0.);
    s/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-s).max(1.)
}
fn local(p:[f64;3],b:[f64;4])->(f64,f64){((p[0]-b[0])/(b[2]-b[0])*W as f64,(p[1]-b[1])/(b[3]-b[1])*H as f64)}
fn segment_distance(p:(f64,f64),a:(f64,f64),b:(f64,f64))->f64{
    let d=(b.0-a.0,b.1-a.1);let t=(((p.0-a.0)*d.0+(p.1-a.1)*d.1)/(d.0*d.0+d.1*d.1).max(1e-9)).clamp(0.,1.);
    (p.0-a.0-t*d.0).hypot(p.1-a.1-t*d.1)
}
fn neighbours(i:usize)->impl Iterator<Item=usize>{
    let x=i%W;let y=i/W;[if x>0{Some(i-1)}else{None},if x+1<W{Some(i+1)}else{None},if y>0{Some(i-W)}else{None},if y+1<H{Some(i+W)}else{None}].into_iter().flatten()
}
fn components(m:&[u8])->Vec<Vec<usize>>{
    let mut seen=vec![false;W*H];let mut groups=Vec::new();
    for i in 0..W*H{if m[i]==0||seen[i]{continue;}let mut q=VecDeque::from([i]);seen[i]=true;let mut g=Vec::new();
        while let Some(k)=q.pop_front(){g.push(k);for j in neighbours(k){if m[j]>0&&!seen[j]{seen[j]=true;q.push_back(j);}}}groups.push(g);
    }groups.sort_by_key(|g|std::cmp::Reverse(g.len()));groups
}
fn connected(mut mask:Vec<u8>,kp:&[[f64;3];17],b:[f64;4])->(Vec<u8>,usize,u32){
    let mut visible=0u32;
    for chain in [[5,7,9],[6,8,10],[11,13,15],[12,14,16]]{if chain.iter().all(|&j|kp[j][2]>0.35){visible+=1;}}
    // The observed ankle line excludes a connected cast-shadow tail below feet.
    let ankles:Vec<_>=[15,16].into_iter().filter(|&j|kp[j][2]>0.35).map(|j|local(kp[j],b)).collect();
    let shoe=|x:f64,y:f64|ankles.iter().any(|a|((x-a.0)/10.).powi(2)+((y-a.1)/8.).powi(2)<=1.);
    if !ankles.is_empty(){let bottom=ankles.iter().map(|p|p.1).fold(0.,f64::max)+8.;
        for y in 0..H{for x in 0..W{if y as f64>bottom{mask[y*W+x]=0;}}}
        if kp[11][2]>0.35&&kp[12][2]>0.35{
            let hip=(local(kp[11],b).1+local(kp[12],b).1)/2.;
            let bones:Vec<_>=[[11,13],[13,15],[12,14],[14,16]].into_iter().filter(|p|kp[p[0]][2]>0.35&&kp[p[1]][2]>0.35).map(|p|(local(kp[p[0]],b),local(kp[p[1]],b))).collect();
            if bones.len()==4{for y in 0..H{if y as f64<=hip+5.{continue;}for x in 0..W{
                if !shoe(x as f64+0.5,y as f64+0.5)&&bones.iter().all(|&(a,b)|segment_distance((x as f64+0.5,y as f64+0.5),a,b)>9.){mask[y*W+x]=0;}
            }}}
        }
    }
    let groups=components(&mask);if groups.is_empty(){return(mask,0,visible);}
    let mut main=vec![0u8;W*H];for &i in &groups[0]{main[i]=1;}
    // Bridge only small observed-mask gaps; do not invent an invisible limb.
    let mut distance=vec![usize::MAX;W*H];let mut parent=vec![0;W*H];let mut q=VecDeque::new();
    for &i in &groups[0]{distance[i]=0;q.push_back(i);}
    while let Some(i)=q.pop_front(){if distance[i]>=6{continue;}for j in neighbours(i){if distance[j]==usize::MAX{distance[j]=distance[i]+1;parent[j]=i;q.push_back(j);}}}
    let mut bridged=0;
    for g in groups.iter().skip(1){if g.len()<6{continue;}let &near=g.iter().min_by_key(|&&i|distance[i]).unwrap();
        let limit=if visible>0{6}else{3};if distance[near]<=limit{for &i in g{main[i]=1;}let mut j=near;while distance[j]>0{main[j]=1;j=parent[j];}bridged+=1;}
    }
    (main,bridged,visible)
}
fn torso_seed(pose:&Raw,obs:&Raw)->Option<usize>{
    if ![5,6].iter().any(|&i|pose.kp[i][2]>0.35)||![11,12].iter().any(|&i|pose.kp[i][2]>0.35){return None;}
    let points:Vec<_>=[5,6,11,12].into_iter().filter(|&i|pose.kp[i][2]>0.35).map(|i|pose.kp[i]).collect();
    let p=[points.iter().map(|p|p[0]).sum::<f64>()/points.len()as f64,points.iter().map(|p|p[1]).sum::<f64>()/points.len()as f64,1.];let (x,y)=local(p,obs.b);
    (0..W*H).filter(|&i|obs.mask[i]>0).map(|i|(i,(i%W)as f64+0.5,(i/W)as f64+0.5)).map(|(i,a,b)|(i,(a-x).hypot(b-y))).filter(|(_,d)|*d<10.).min_by(|a,b|a.1.total_cmp(&b.1)).map(|a|a.0)
}
fn partition(mask:&[u8],seeds:&[(usize,usize)])->Vec<Vec<u8>>{
    let mut owner=vec![usize::MAX;W*H];let mut q=VecDeque::new();
    for (j,&(_,i))in seeds.iter().enumerate(){if mask[i]>0&&owner[i]==usize::MAX{owner[i]=j;q.push_back(i);}}
    while let Some(i)=q.pop_front(){for j in neighbours(i){if mask[j]>0&&owner[j]==usize::MAX{owner[j]=owner[i];q.push_back(j);}}}
    let mut result=vec![vec![0;W*H];seeds.len()];for i in 0..W*H{if owner[i]<seeds.len(){result[owner[i]][i]=1;}}result
}
fn observed_parts(raw:&[Raw])->(Vec<(Raw,Option<usize>,bool)>,usize,usize){
    let mut order:Vec<_>=raw.iter().enumerate().filter(|(_,r)|r.kind==0).map(|(i,_)|i).collect();
    let clipped=|b:[f64;4]|b[0]<16.||b[1]<16.||b[2]>1008.||b[3]>752.;
    order.sort_by(|&a,&b|clipped(raw[a].b).cmp(&clipped(raw[b].b)).then(raw[b].score.total_cmp(&raw[a].score)));
    let mut used=Vec::new();let mut result=Vec::new();let mut multi=0;
    for i in order{let obs=&raw[i];
        let mut possible:Vec<_>=raw.iter().enumerate().filter(|(_,p)|p.kind==1&&p.view==obs.view&&iou(p.b,obs.b)>0.15)
            .filter_map(|(j,p)|torso_seed(p,obs).map(|s|(j,s))).collect();
        possible.sort_by(|a,b|raw[b.0].score.total_cmp(&raw[a.0].score));let mut seeds=Vec::new();
        for p in possible{if !seeds.iter().any(|&(_,s):&(usize,usize)|{let dx=(s%W)as f64-(p.1%W)as f64;let dy=(s/W)as f64-(p.1/W)as f64;dx.hypot(dy)<10.}){seeds.push(p);}}
        if seeds.is_empty(){
            let fallback=raw.iter().enumerate().filter(|(j,p)|p.kind==1&&p.view==obs.view&&!used.contains(j)).map(|(j,p)|(j,iou(p.b,obs.b))).filter(|(_,v)|*v>0.35).max_by(|a,b|a.1.total_cmp(&b.1)).map(|a|a.0);
            if fallback.is_some()||obs.score>=0.5{if let Some(j)=fallback{used.push(j);}result.push((obs.clone(),fallback,false));}
            continue;
        }
        let parts=partition(&obs.mask,&seeds);let ambiguous=seeds.len()>1;if ambiguous{multi+=1;}
        for ((j,_),mask)in seeds.into_iter().zip(parts){if used.contains(&j){continue;}let pose=&raw[j];let mut part=obs.clone();part.mask=mask;
            // A single pose's box must not collect another torso outside its observed extent.
            let pad=(pose.b[3]-pose.b[1])*0.05;
            for k in 0..W*H{let x=obs.b[0]+((k%W)as f64+0.5)/W as f64*(obs.b[2]-obs.b[0]);let y=obs.b[1]+((k/W)as f64+0.5)/H as f64*(obs.b[3]-obs.b[1]);if x<pose.b[0]-pad||x>pose.b[2]+pad||y<pose.b[1]-pad||y>pose.b[3]+pad*2.{part.mask[k]=0;}}
            used.push(j);result.push((part,Some(j),ambiguous));
        }
    }
    let unmatched=raw.iter().enumerate().filter(|(j,p)|p.kind==1&&!used.contains(j)).count();(result,multi,unmatched)
}
struct Calibration{lens:[f64;6],c:V,pose:Mat,views:Vec<Mat>,l:f64,w:f64}
fn calibration(config:&Path)->Result<Calibration,Box<dyn std::error::Error>>{
    let mut cfg=BufReader::new(fs::File::open(config)?);let mut magic=[0;8];cfg.read_exact(&mut magic)?;let dynamic=&magic==b"USTAND02";if !dynamic&&&magic!=b"USTAND01"{return Err("Standing config".into());}
    let mut lens=[0.;6];for v in &mut lens{*v=f64r(&mut cfg)?;}let c=V(f64r(&mut cfg)?,f64r(&mut cfg)?,f64r(&mut cfg)?);let pose=mat(&mut cfg)?;let n=if dynamic{u32r(&mut cfg)?}else{3};if n<3||n>9{return Err("View count".into());}let mut views=Vec::new();for _ in 0..n{views.push(mat(&mut cfg)?);}Ok(Calibration{lens,c,pose,views,l:f64r(&mut cfg)?,w:f64r(&mut cfg)?})
}
impl Calibration{
    fn source_ray(&self,view:usize,u:f64,v:f64)->V{let f=512./40f64.to_radians().tan();mv(self.views[view],V((u-512.)/f,(v-384.)/f,1.).unit())}
    fn source_uv(&self,view:usize,u:f64,v:f64)->(f64,f64){project(self.source_ray(view,u,v),self.lens)}
    fn support(&self,view:usize,u:f64,v:f64)->Option<V>{ground(self.source_uv(view,u,v),self.lens,self.pose,self.c).map(|v|v.0)}
    fn make(&self,raw:&Raw,pose:Option<&Raw>)->Option<Body>{
        let kp=pose.map(|p|p.kp).unwrap_or([[0.;3];17]);let (mask,repaired,limbs)=connected(raw.mask.clone(),&kp,raw.b);
        if mask.iter().map(|&v|v as usize).sum::<usize>()<50{return None;}
        let ankles:Vec<_>=[15,16].into_iter().filter(|&j|kp[j][2]>0.35).map(|j|(kp[j][0],kp[j][1])).collect();
        let (uv,ankle)=if ankles.is_empty(){let row=(0..H).rev().find(|&y|mask[y*W..(y+1)*W].iter().any(|&v|v>0))?;
            let xs:Vec<_>=(0..W).filter(|&x|mask[row*W+x]>0).collect();
            (((raw.b[0]+(xs.iter().sum::<usize>() as f64/xs.len() as f64+0.5)/W as f64*(raw.b[2]-raw.b[0])),raw.b[1]+(row as f64+1.)/H as f64*(raw.b[3]-raw.b[1])),false)
        }else{((ankles.iter().map(|a|a.0).sum::<f64>()/ankles.len()as f64,ankles.iter().map(|a|a.1).sum::<f64>()/ankles.len()as f64),true)};
        let foot=self.support(raw.view,uv.0,uv.1)?;
        if foot.0< -1.||foot.0>self.l+1.||foot.1< -1.||foot.1>self.w+1.{return None;}
        let normal=V(foot.0-self.c.0,foot.1-self.c.1,0.).unit();let mut nodes=Vec::new();let mut sb=[f64::INFINITY,f64::INFINITY,f64::NEG_INFINITY,f64::NEG_INFINITY];
        for y in 0..9{for x in 0..5{
            let u=raw.b[0]+(raw.b[2]-raw.b[0])*x as f64/4.;let v=raw.b[1]+(raw.b[3]-raw.b[1])*y as f64/8.;
            let ray=mt(self.pose,self.source_ray(raw.view,u,v));let den=normal.dot(ray);if den<=0.02{return None;}
            let p=self.c.add(ray.mul(normal.dot(foot.sub(self.c))/den));let uv=self.source_uv(raw.view,u,v);
            if !p.0.is_finite()||!p.1.is_finite()||!p.2.is_finite(){return None;}
            sb[0]=sb[0].min(uv.0);sb[1]=sb[1].min(uv.1);sb[2]=sb[2].max(uv.0);sb[3]=sb[3].max(uv.1);nodes.push((p,uv));
        }}
        // Anchor the lowest observed body pixel rather than leaving the person floating.
        let interpolate=|x:f64,y:f64|{let xx=x*4.;let yy=y*8.;let ix=(xx.floor()as usize).min(3);let iy=(yy.floor()as usize).min(7);let a=xx-ix as f64;let b=yy-iy as f64;
            nodes[iy*5+ix].0.mul((1.-a)*(1.-b)).add(nodes[iy*5+ix+1].0.mul(a*(1.-b))).add(nodes[(iy+1)*5+ix].0.mul((1.-a)*b)).add(nodes[(iy+1)*5+ix+1].0.mul(a*b))};
        let mut lo=f64::INFINITY;let mut hi=f64::NEG_INFINITY;
        for i in 0..W*H{if mask[i]>0{let p=interpolate((i%W)as f64/W as f64,(i/W+1)as f64/H as f64);lo=lo.min(p.2);hi=hi.max(p.2);}}
        let height=hi-lo;if !(0.35..3.8).contains(&height){return None;}
        for (p,_) in &mut nodes{p.2-=lo-0.02;}
        let clipped=raw.b[0]<16.||raw.b[1]<16.||raw.b[2]>1008.||raw.b[3]>752.;
        Some(Body{id:0,score:raw.score,foot,normal,height,flags:(pose.is_some()as u32)|((ankle as u32)<<1)|(((repaired>0)as u32)<<2)|((clipped as u32)<<4)|(limbs<<8),b:sb,nodes,mask,pose:kp,view:raw.view,view_box:raw.b})
    }
}
fn write_body(w:&mut impl Write,b:&Body)->io::Result<()>{
    w.write_all(&b.id.to_le_bytes())?;for v in [b.score,b.height,b.foot.0,b.foot.1,b.foot.2]{wf(w,v)?;}w.write_all(&b.flags.to_le_bytes())?;
    for v in b.b{wf(w,v)?;}
    for &(p,uv) in &b.nodes{for v in [p.0,p.1,p.2]{wf(w,v)?;}for v in [uv.0/1024.,1.-uv.1/1024.]{w.write_all(&((v.clamp(0.,1.)*65535.).round()as u16).to_le_bytes())?;}}
    for s in b.mask.chunks(8){let byte=s.iter().enumerate().fold(0u8,|a,(j,&v)|a|((v>0)as u8)<<j);w.write_all(&[byte])?;}
    for v in [b.normal.0,b.normal.1,b.normal.2,0.06]{wf(w,v)?;}Ok(())
}
fn background(c:&Calibration,out:&Path)->Result<(),Box<dyn std::error::Error>>{
    let mut p=Vec::<(V,(f64,f64))>::new();let mut idx=Vec::<u16>::new();
    for surface in 0..4{let (nx,ny)=if surface==0{(40,24)}else{(40,12)};let start=p.len();
        for y in 0..=ny{for x in 0..=nx{let a=x as f64/nx as f64;let b=y as f64/ny as f64;
            let v=match surface{0=>V(a*c.l,b*c.w,0.),1=>V(a*c.l,c.w,b*7.),2=>V(0.,a*c.w,b*7.),_=>V(c.l,a*c.w,b*7.)};
            let uv=project(mv(c.pose,v.sub(c.c)),c.lens);p.push((v,(uv.0/1024.,1.-uv.1/1024.)));
        }}
        for y in 0..ny{for x in 0..nx{let a=start+y*(nx+1)+x;for t in [[a,a+1,a+nx+1],[a+1,a+nx+2,a+nx+1]]{
            if t.iter().all(|&i|{let uv=p[i].1;uv.0>=0.&&uv.0<=1.&&uv.1>=0.&&uv.1<=1.}){idx.extend(t.map(|i|i as u16));}
        }}}
    }
    let mut w=output(&out.join("background.bin"))?;w.write_all(b"UPBG0001")?;w.write_all(&(p.len()as u32).to_le_bytes())?;w.write_all(&(idx.len()as u32).to_le_bytes())?;
    for (v,uv) in p{for a in [v.0,v.1,v.2,uv.0,uv.1]{wf(&mut w,a)?;}}for i in idx{w.write_all(&i.to_le_bytes())?;}w.flush()?;Ok(())
}
pub fn run(config:&Path,out:&Path,probe:bool)->Result<(),Box<dyn std::error::Error>>{
    let started=Instant::now();let mut cfg=BufReader::new(fs::File::open(config)?);let mut magic=[0;8];cfg.read_exact(&mut magic)?;let dynamic=&magic==b"USTAND02";if !dynamic&&&magic!=b"USTAND01"{return Err("Standing config".into());}
    let mut lens=[0.;6];for v in &mut lens{*v=f64r(&mut cfg)?;}let c=V(f64r(&mut cfg)?,f64r(&mut cfg)?,f64r(&mut cfg)?);let pose=mat(&mut cfg)?;
    let nviews=if dynamic{u32r(&mut cfg)?}else{3};if nviews<3||nviews>9{return Err("View count".into());}
    let mut views=Vec::new();for _ in 0..nviews{views.push(mat(&mut cfg)?);}let l=f64r(&mut cfg)?;let width=f64r(&mut cfg)?;let cal=Calibration{lens,c,pose,views,l,w:width};
    let mut input=BufReader::with_capacity(8<<20,io::stdin().lock());input.read_exact(&mut magic)?;
    let nf=u32r(&mut input)?;
    if &magic!=b"UPRAW001"||if probe{nf<1||nf>75}else{nf!=4500}||u32r(&mut input)?!=nviews||u32r(&mut input)?!=64||u32r(&mut input)?!=128{return Err("Standing raw header".into());}
    let head=u32r(&mut input)?;if head>65536{return Err("Raw metadata size".into());}let mut skip=vec![0;head];input.read_exact(&mut skip)?;
    fs::create_dir(out)?;background(&cal,out)?;let mut chunk=None;let mut previous=Vec::<Body>::new();let mut next_id=1u32;let mut last_pts=899.;let mut rows=Vec::new();let mut track_count=0;let mut count_min=usize::MAX;let mut count_max=0;let mut full_four=0;let mut no_ankles=0;
    let mut fit_sequence=if probe{let mut w=output(&out.join("fit-sequence.bin"))?;w.write_all(b"MHRTSEQ1")?;w.write_all(&(nf as u32).to_le_bytes())?;for v in [cal.c.0,cal.c.1,cal.c.2]{w.write_all(&v.to_le_bytes())?;}Some(w)}else{None};
    for frame in 0..nf{
        let source_index=u32r(&mut input)?;let pts=f64r(&mut input)?;let time=f64r(&mut input)?;let n=u32r(&mut input)?;
        if n>nviews*60||pts<=last_pts||!(900.0..1800.0).contains(&pts)||(!probe&&(time-frame as f64/5.).abs()>0.05){return Err("Raw timeline bounds".into());}last_pts=pts;
        let mut raw=Vec::new();
        for _ in 0..n{let view=u32r(&mut input)?;let kind=u32r(&mut input)?;let score=f32r(&mut input)?;let mut b=[0.;4];for v in &mut b{*v=f32r(&mut input)?;}
            let mut kp=[[0.;3];17];for p in &mut kp{for v in p{*v=f32r(&mut input)?;}}
            let mut packed=[0u8;1024];input.read_exact(&mut packed)?;
            if view>=nviews||kind>1||!score.is_finite()||!b.iter().chain(kp.iter().flatten()).all(|v|v.is_finite())||b[2]<=b[0]||b[3]<=b[1]{return Err("Raw observation values".into());}
            let mask=(0..W*H).map(|i|(packed[i/8]>>(i%8))&1).collect();raw.push(Raw{view,kind,score,b,kp,mask});
        }
        let mut candidates=Vec::new();let (parts,multiple_torsos,poses_without_surface)=observed_parts(&raw);
        for (obs,pose,ambiguous)in parts{
            if let Some(mut b)=cal.make(&obs,pose.map(|j|&raw[j])){if ambiguous{b.flags|=32;}candidates.push(b);}
        }
        candidates.sort_by(|a,b|(a.flags&16).cmp(&(b.flags&16)).then(b.score.total_cmp(&a.score)));let mut bodies=Vec::<Body>::new();
        for b in candidates{if !bodies.iter().any(|a|{let d=(a.foot.0-b.foot.0).hypot(a.foot.1-b.foot.1);(d<1.&&iou(a.b,b.b)>0.55)||(d<0.35&&iou(a.b,b.b)>0.35)}){bodies.push(b);}}
        if bodies.len()>28{return Err("Unexpected player count exceeds bounded mesh chunk capacity".into());}
        let mut used=Vec::new();
        for b in &mut bodies{
            let found=previous.iter().filter(|p|!used.contains(&p.id)).map(|p|(p.id,(p.foot.0-b.foot.0).hypot(p.foot.1-b.foot.1))).filter(|(_,d)|*d<2.).min_by(|a,b|a.1.total_cmp(&b.1));
            b.id=if let Some((id,_))=found{id}else{let id=next_id;next_id+=1;track_count+=1;id};used.push(b.id);
            if components(&b.mask).len()!=1{return Err("Disconnected exported body".into());}
            if b.flags>>8==4{full_four+=1;}if b.flags&2==0{no_ankles+=1;}
        }
        if probe{
            let mut bytes=Vec::new();
            for b in &bodies{
                bytes.write_all(&b.id.to_le_bytes())?;bytes.write_all(&b.flags.to_le_bytes())?;for v in [b.score,b.foot.0,b.foot.1,b.foot.2]{wf(&mut bytes,v)?;}
                for v in b.view_box{wf(&mut bytes,v)?;}for p in b.pose{for v in p{wf(&mut bytes,v)?;}}
                let cols=[V(1.,0.,0.),V(0.,1.,0.),V(0.,0.,1.)].map(|v|mt(cal.views[b.view],mv(cal.pose,v)));
                for row in 0..3{for c in cols{let v=[c.0,c.1,c.2][row];bytes.write_all(&v.to_le_bytes())?;}}
            }
            if nf==1{let mut w=output(&out.join("fit-targets.bin"))?;w.write_all(b"MHRTGT01")?;w.write_all(&(bodies.len()as u32).to_le_bytes())?;w.write_all(&pts.to_le_bytes())?;for v in [cal.c.0,cal.c.1,cal.c.2]{w.write_all(&v.to_le_bytes())?;}w.write_all(&bytes)?;w.flush()?;}
            let w=fit_sequence.as_mut().unwrap();w.write_all(&pts.to_le_bytes())?;w.write_all(&time.to_le_bytes())?;w.write_all(&(bodies.len()as u32).to_le_bytes())?;w.write_all(&bytes)?;
        }
        if frame%150==0{if let Some(mut old)=chunk.take(){std::io::BufWriter::<fs::File>::flush(&mut old)?;}
            let mut w=output(&out.join(format!("people-{:03}.bin",frame/150)))?;w.write_all(b"UPMESH01")?;
            for v in [if probe{nf as u32}else{150u32},frame as u32,64,128,5,9]{w.write_all(&v.to_le_bytes())?;}chunk=Some(w);
        }
        let w=chunk.as_mut().unwrap();w.write_all(&(source_index as u32).to_le_bytes())?;w.write_all(&pts.to_le_bytes())?;w.write_all(&time.to_le_bytes())?;w.write_all(&(bodies.len()as u32).to_le_bytes())?;
        for body in &bodies{write_body(w,body)?;}
        count_min=count_min.min(bodies.len());count_max=count_max.max(bodies.len());
        rows.push(format!("{{\"sample\":{frame},\"source_index\":{source_index},\"source_pts\":{pts},\"presentation\":{time},\"people\":{},\"raw\":{n},\"multiple_torso_masks\":{multiple_torsos},\"raw_poses_without_surface\":{poses_without_surface}}}",bodies.len()));previous=bodies;
    }
    if let Some(mut w)=chunk{w.flush()?;}if let Some(mut w)=fit_sequence{w.flush()?;}let mut tail=[0];if input.read(&mut tail)?!=0{return Err("Trailing observations".into());}
    let mut m=output(&out.join("metrics.json"))?;
    write!(m,"{{\"status\":\"completed\",\"samples\":{nf},\"probe\":{probe},\"source_last_pts\":{last_pts},\"people_min\":{count_min},\"people_max\":{count_max},\"track_fragments\":{track_count},\"observations_four_confident_limb_chains\":{full_four},\"observations_without_confident_ankles\":{no_ankles},\"disconnected_exported_bodies\":0,\"floor_uses_moving_person_texture\":false,\"elapsed_seconds\":{},\"rows\":[{}]}}\n",started.elapsed().as_secs_f64(),rows.join(","))?;m.flush()?;
    let mut log=output(&out.join("engine-io.txt"))?;log.write_all(fs::read_to_string("/proc/self/io")?.as_bytes())?;log.flush()?;Ok(())
}
#[cfg(test)]mod tests{use super::*;
    #[test]fn observed_toes_below_ankle_are_not_clipped(){let mut m=vec![0;W*H];for y in 20..107{for x in 27..36{m[y*W+x]=1;}}for y in 104..108{for x in 30..41{m[y*W+x]=1;}}let mut kp=[[0.;3];17];kp[15]=[32.,100.,0.9];kp[16]=[33.,100.,0.9];let (clean,_,_)=connected(m,&kp,[0.,0.,64.,128.]);assert_eq!(clean[106*W+38],1);assert_eq!(clean[120*W+32],0);}
    #[test]fn two_torsos_partition_observed_pixels_exclusively(){let mut m=vec![0;W*H];for y in 20..80{for x in 10..54{m[y*W+x]=1;}}let parts=partition(&m,&[(1,40*W+18),(2,40*W+46)]);assert!(parts.iter().all(|p|p.iter().any(|&v|v>0)));for i in 0..W*H{assert_eq!(parts.iter().map(|p|p[i]as usize).sum::<usize>(),m[i]as usize);}}
    #[test]fn repeated_segmentation_cannot_reuse_one_pose(){let mask=vec![1;W*H];let seg=Raw{view:0,kind:0,score:0.9,b:[0.,0.,64.,128.],kp:[[0.;3];17],mask};let mut pose=seg.clone();pose.kind=1;for j in [5,6,11,12]{pose.kp[j]=[32.,64.,0.9];}let raw=vec![seg.clone(),seg,pose];let (parts,_,_)=observed_parts(&raw);assert_eq!(parts.iter().filter(|(_,p,_)|p.is_some()).count(),1);}
    #[test]fn isolated_noise_is_not_a_disconnected_limb(){let mut m=vec![0;W*H];for y in 20..110{for x in 28..36{m[y*W+x]=1;}}m[0]=1;let (clean,_,_)=connected(m,&[[0.;3];17],[0.,0.,64.,128.]);assert_eq!(components(&clean).len(),1);assert_eq!(clean[0],0);}
    #[test]fn small_observed_gap_is_connected(){let mut m=vec![0;W*H];for y in 10..80{for x in 25..38{m[y*W+x]=1;}}for y in 82..110{for x in 28..34{m[y*W+x]=1;}}let (clean,n,_)=connected(m,&[[0.;3];17],[0.,0.,64.,128.]);assert_eq!(n,1);assert_eq!(components(&clean).len(),1);}
    #[test]fn cast_shadow_below_observed_ankles_is_not_body(){let m=vec![1;W*H];let mut kp=[[0.;3];17];kp[15]=[30.,100.,0.9];kp[16]=[34.,100.,0.9];let (clean,_,_)=connected(m,&kp,[0.,0.,64.,128.]);assert!(clean[110*W..].iter().all(|&p|p==0));}
}
