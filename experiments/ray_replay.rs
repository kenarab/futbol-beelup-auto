//! Video-rate surface replay. Sparse depths remain inferred between keyframes.
use super::{f64r, look, mt, output, project, u32r, unproject, Mat, V};
use std::{
    fs,
    io::{BufReader, Read, Write},
    path::Path,
    time::{Duration, Instant},
};

fn floats(r: &mut impl Read, count: usize) -> std::io::Result<Vec<f32>> {
    let mut bytes = vec![0; count * 4];
    r.read_exact(&mut bytes)?;
    Ok(bytes
        .chunks_exact(4)
        .map(|v| f32::from_le_bytes(v.try_into().unwrap()))
        .collect())
}
fn grid_sample(
    values: &[f32],
    size: usize,
    channels: usize,
    x: f64,
    y: f64,
    channel: usize,
) -> f64 {
    if x < 0. || y < 0. || x > (size - 1) as f64 || y > (size - 1) as f64 {
        return f64::NAN;
    }
    let x0 = x.floor() as usize;
    let y0 = y.floor() as usize;
    let x1 = (x0 + 1).min(size - 1);
    let y1 = (y0 + 1).min(size - 1);
    let mut sum = 0.;
    let mut weight = 0.;
    for (xx, yy, w) in [
        (x0, y0, (1. - x.fract()) * (1. - y.fract())),
        (x1, y0, x.fract() * (1. - y.fract())),
        (x0, y1, (1. - x.fract()) * y.fract()),
        (x1, y1, x.fract() * y.fract()),
    ] {
        let v = values[(yy * size + xx) * channels + channel] as f64;
        if v.is_finite() && w > 0. {
            sum += w * v;
            weight += w;
        }
    }
    if weight > 0.25 {
        sum / weight
    } else {
        f64::NAN
    }
}
fn depth(depth: &[f32], flow: &[f32], x: f64, y: f64, guided: bool) -> f64 {
    let (dx, dy) = if guided && grid_sample(flow, 256, 3, x, y, 2) > 0.5 {
        (
            grid_sample(flow, 256, 3, x, y, 0),
            grid_sample(flow, 256, 3, x, y, 1),
        )
    } else {
        (0., 0.)
    };
    grid_sample(depth, 256, 1, x + dx, y + dy, 0)
}
fn blend(a: f64, b: f64, t: f64) -> f64 {
    match (a.is_finite(), b.is_finite()) {
        (true, true) => a * (1. - t) + b * t,
        (true, false) => a,
        (false, true) => b,
        _ => f64::NAN,
    }
}
#[derive(Clone, Copy)]
pub(super) struct Vertex {
    pub(super) x: f64,
    pub(super) y: f64,
    pub(super) z: f64,
    pub(super) c: [u8; 3],
    pub(super) range: f64,
}
fn edge(a: Vertex, b: Vertex, x: f64, y: f64) -> f64 {
    (b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x)
}
pub(super) fn triangle(v: [Vertex; 3], image: &mut [u8], zbuffer: &mut [f64], w: usize, h: usize) -> usize {
    if v.iter().any(|p| !p.z.is_finite() || p.z <= 0.001) {
        return 0;
    }
    let lo = v.iter().map(|p| p.range).fold(f64::INFINITY, f64::min);
    let hi = v.iter().map(|p| p.range).fold(0., f64::max);
    if hi > lo * 1.15 {
        return 0;
    }
    let area = edge(v[0], v[1], v[2].x, v[2].y);
    if area.abs() < 0.01 {
        return 0;
    }
    let minx = v
        .iter()
        .map(|p| p.x)
        .fold(f64::INFINITY, f64::min)
        .floor()
        .max(0.) as usize;
    let maxx = v
        .iter()
        .map(|p| p.x)
        .fold(f64::NEG_INFINITY, f64::max)
        .ceil()
        .min(w as f64 - 1.) as isize;
    let miny = v
        .iter()
        .map(|p| p.y)
        .fold(f64::INFINITY, f64::min)
        .floor()
        .max(0.) as usize;
    let maxy = v
        .iter()
        .map(|p| p.y)
        .fold(f64::NEG_INFINITY, f64::max)
        .ceil()
        .min(h as f64 - 1.) as isize;
    if maxx < minx as isize || maxy < miny as isize {
        return 0;
    }
    // Reject giant projected cells rather than stretching unreliable boundary samples.
    if (maxx - minx as isize) > 32 || (maxy - miny as isize) > 32 {
        return 0;
    }
    for y in miny..=maxy as usize {
        for x in minx..=maxx as usize {
            let a = edge(v[1], v[2], x as f64 + 0.5, y as f64 + 0.5) / area;
            let b = edge(v[2], v[0], x as f64 + 0.5, y as f64 + 0.5) / area;
            let c = 1. - a - b;
            if a < -1e-7 || b < -1e-7 || c < -1e-7 {
                continue;
            }
            let weights = [a / v[0].z, b / v[1].z, c / v[2].z];
            let iz = weights.iter().sum::<f64>();
            let z = 1. / iz;
            let pixel = y * w + x;
            if z < zbuffer[pixel] {
                zbuffer[pixel] = z;
                for k in 0..3 {
                    image[3 * pixel + k] = (weights
                        .iter()
                        .enumerate()
                        .map(|(i, t)| t * v[i].c[k] as f64)
                        .sum::<f64>()
                        * z)
                        .round()
                        .clamp(0., 255.) as u8;
                }
            }
        }
    }
    1
}
fn render(
    rays: &[V],
    ranges: &[f64],
    rgb: &[u8],
    camera: Mat,
    pos: V,
    w: usize,
    h: usize,
) -> (Vec<u8>, usize, usize) {
    let size = 512;
    let focal = w as f64 / (2. * 40f64.to_radians().tan());
    let vertices: Vec<Vertex> = rays
        .iter()
        .zip(ranges)
        .enumerate()
        .map(|(i, (ray, &range))| {
            let q = mt(camera, ray.mul(range).sub(pos));
            Vertex {
                x: q.0 / q.2 * focal + w as f64 / 2.,
                y: q.1 / q.2 * focal + h as f64 / 2.,
                z: q.2,
                c: [rgb[i * 3], rgb[i * 3 + 1], rgb[i * 3 + 2]],
                range,
            }
        })
        .collect();
    let mut image = vec![0; w * h * 3];
    for p in image.chunks_mut(3) {
        p.copy_from_slice(&[22, 30, 25]);
    }
    let mut zbuffer = vec![f64::INFINITY; w * h];
    let mut triangles = 0;
    for y in 0..size - 1 {
        for x in 0..size - 1 {
            let a = y * size + x;
            let b = a + 1;
            let c = a + size;
            let d = c + 1;
            triangles += triangle(
                [vertices[a], vertices[b], vertices[c]],
                &mut image,
                &mut zbuffer,
                w,
                h,
            );
            triangles += triangle(
                [vertices[b], vertices[d], vertices[c]],
                &mut image,
                &mut zbuffer,
                w,
                h,
            );
        }
    }
    let filled = zbuffer.iter().filter(|z| z.is_finite()).count();
    (image, triangles, filled)
}
pub fn run(input_path: &Path, out: &Path, raised: bool) -> Result<(), Box<dyn std::error::Error>> {
    run_inner(input_path,out,raised,None,false)
}
pub fn run_shadow(input_path:&Path, shadow:&Path, out:&Path)->Result<(),Box<dyn std::error::Error>> {
    run_inner(input_path,out,true,Some((shadow,true)),false)
}
pub fn run_shadow_color(input_path:&Path, shadow:&Path, out:&Path)->Result<(),Box<dyn std::error::Error>> {
    run_inner(input_path,out,true,Some((shadow,false)),false)
}
pub fn run_mesh(input_path:&Path,shadow:&Path,out:&Path)->Result<(),Box<dyn std::error::Error>> {
    run_inner(input_path,out,true,Some((shadow,false)),true)
}
fn run_inner(input_path:&Path,out:&Path,raised:bool,shadow_path:Option<(&Path,bool)>,mesh:bool)->Result<(),Box<dyn std::error::Error>> {
    let started = Instant::now();
    let mut input = BufReader::with_capacity(8 << 20, fs::File::open(input_path)?);
    let mut magic = [0; 8];
    input.read_exact(&mut magic)?;
    if &magic != b"FSRPLY01" {
        return Err("Invalid replay input".into());
    }
    let nf = u32r(&mut input)?;
    let size = u32r(&mut input)?;
    let flow_size = u32r(&mut input)?;
    let w = u32r(&mut input)?;
    let h = u32r(&mut input)?;
    let fps = f64r(&mut input)?;
    if nf != 100 || size != 512 || flow_size != 256 || w != 720 || h != 540 || fps != 25. {
        return Err("Replay bounds changed".into());
    }
    let mut lens = [0.; 6];
    for a in &mut lens {
        *a = f64r(&mut input)?;
    }
    if !lens.iter().all(|a| a.is_finite()) || lens[2] <= 0. {
        return Err("Invalid replay lens".into());
    }
    let cloud_len = u32r(&mut input)?;
    if cloud_len > 16 << 20 {
        return Err("Cloud block too large".into());
    }
    let mut bytes = vec![0; cloud_len];
    input.read_exact(&mut bytes)?;
    let mut cloud = &bytes[..];
    cloud.read_exact(&mut magic)?;
    if &magic != b"FSWPC001" || u32r(&mut cloud)? != 8 {
        return Err("Invalid sparse cloud".into());
    }
    let mut basis = [V(0., 0., 0.); 3];
    for p in &mut basis {
        *p = V(f64r(&mut cloud)?, f64r(&mut cloud)?, f64r(&mut cloud)?);
    }
    let reference = f64r(&mut cloud)?;
    if !reference.is_finite() || reference <= 0. {
        return Err("Invalid cloud reference".into());
    }
    let mut depths = Vec::new();
    let mut recovered = Vec::new();
    for _ in 0..8 {
        let _requested = f64r(&mut cloud)?;
        let n = u32r(&mut cloud)?;
        if n > 65536 {
            return Err("Cloud count exceeded".into());
        }
        let mut grid = vec![f32::NAN; 256 * 256];
        for _ in 0..n {
            let record = floats(&mut cloud, 3)?;
            let p = V(record[0] as f64, record[1] as f64, record[2] as f64);
            let mut color = [0; 4];
            cloud.read_exact(&mut color)?;
            let (x, y) = project(p, lens);
            let x = (x / 4.).floor() as isize;
            let y = (y / 4.).floor() as isize;
            if x < 0 || x >= 256 || y < 0 || y >= 256 {
                return Err("Cloud outside source grid".into());
            }
            let i = y as usize * 256 + x as usize;
            if grid[i].is_finite() {
                return Err("Duplicate source ray".into());
            }
            grid[i] = p.dot(p).sqrt() as f32;
        }
        recovered.push(grid.iter().filter(|a| a.is_finite()).count());
        depths.push(grid);
    }
    if !cloud.is_empty() {
        return Err("Trailing sparse cloud data".into());
    }
    let rays: Vec<V> = (0..size * size)
        .map(|i| {
            unproject(
                ((i % size) as f64 + 0.5) * 2.,
                ((i / size) as f64 + 0.5) * 2.,
                lens,
            )
        })
        .collect();
    fs::create_dir(out)?;
    let mut fixed = output(&out.join("fixed.rgb"))?;
    let mut guided = output(&out.join("flow.rgb"))?;
    let mut original = output(&out.join("source.rgb"))?;
    let mut shadows=match shadow_path {Some((path,flatten))=>Some(super::shadows::Sequence::open(path,&out.join("accepted-shadow-masks.bin"),flatten)?),None=>None};
    let mut mesh_export=if mesh {Some(super::replay_mesh::Export::new(out,reference,basis)?)}else{None};
    let mut measurements = Vec::new();
    let mut previous = f64::NEG_INFINITY;
    let mut last_flush = Instant::now();
    for frame in 0..nf {
        if started.elapsed() > Duration::from_secs(180) {
            return Err("Replay wall budget exhausted".into());
        }
        let pts = f64r(&mut input)?;
        let a = u32r(&mut input)?;
        let b = u32r(&mut input)?;
        let alpha = f64r(&mut input)?;
        if !pts.is_finite()
            || pts <= previous
            || a > 7
            || b > 7
            || !alpha.is_finite()
            || !(0.0..=1.0).contains(&alpha)
        {
            return Err("Invalid temporal metadata".into());
        }
        previous = pts;
        let mut rgb = vec![0; size * size * 3];
        input.read_exact(&mut rgb)?;
        let fa = floats(&mut input, 256 * 256 * 3)?;
        let fb = floats(&mut input, 256 * 256 * 3)?;
        if fa.iter().chain(&fb).any(|v| !v.is_finite()) {
            return Err("Invalid optical flow".into());
        }
        let u = frame as f64 / (nf - 1) as f64;
        let pos = if raised {
            basis[0]
                .mul(reference * 0.10 * (2. * std::f64::consts::PI * u).sin())
                .add(basis[1].mul(-reference * 0.10))
                .add(basis[2].mul(-reference * 0.08))
        } else {
            basis[0]
                .mul(reference * 0.04 * (2. * std::f64::consts::PI * u).sin())
                .add(basis[1].mul(reference * 0.01 * (2. * std::f64::consts::PI * u).cos()))
        };
        let camera = look(basis, pos, basis[2].mul(reference));
        let mut filled = [0; 3];
        let mut triangle_count = [0; 3];
        for method in 0..3 {
            if shadows.is_some()&&method!=0{continue;}
            let mut ranges: Vec<f64> = (0..size * size)
                .map(|i| {
                    let px = ((i % size) as f64 + 0.5) * 2.;
                    let py = ((i / size) as f64 + 0.5) * 2.;
                    if (px - lens[0]).hypot(py - lens[1]) >= lens[5] - 2. {
                        return f64::NAN;
                    }
                    if method == 2 {
                        return reference;
                    }
                    let x = ((i % size) as f64 + 0.5) / 2. - 0.5;
                    let y = ((i / size) as f64 + 0.5) / 2. - 0.5;
                    blend(
                        depth(&depths[a], &fa, x, y, method == 1),
                        depth(&depths[b], &fb, x, y, method == 1),
                        alpha,
                    )
                })
                .collect();
            if let Some(clean)=shadows.as_mut(){clean.apply(pts,&rays,&mut ranges,&mut rgb,reference)?;}
            if let Some(export)=mesh_export.as_mut(){
                export.frame(frame,pts,&rays,&ranges,&rgb)?;
                triangle_count[0]=*export.counts.last().unwrap();
                continue;
            }
            let (image, triangles, pixels) = render(
                &rays,
                &ranges,
                &rgb,
                if method == 2 { basis } else { camera },
                if method == 2 { V(0., 0., 0.) } else { pos },
                w,
                h,
            );
            filled[method] = pixels;
            triangle_count[method] = triangles;
            match method {
                0 => fixed.write_all(&image)?,
                1 => guided.write_all(&image)?,
                _ => original.write_all(&image)?,
            };
        }
        measurements.push(format!("{{\"pts\":{},\"keys\":[{},{}],\"alpha\":{},\"filled_pixels\":{:?},\"triangles\":{:?}}}",pts,a,b,alpha,filled,triangle_count));
        if last_flush.elapsed() > Duration::from_secs(3) {
            fixed.flush()?;
            guided.flush()?;
            original.flush()?;
            last_flush = Instant::now();
        }
    }
    fixed.flush()?;
    guided.flush()?;
    original.flush()?;
    if let Some(export)=mesh_export.as_mut(){export.finish()?;}
    if let Some(clean)=shadows.as_mut(){clean.finish(&out.join("shadow-metrics.json"))?;}
    let mut tail = [0; 1];
    if input.read(&mut tail)? != 0 {
        return Err("Trailing replay data".into());
    }
    let mut report = output(&out.join("metrics.json"))?;
    write!(report,"{{\"status\":\"completed\",\"camera_profile\":\"{}\",\"frames\":100,\"fps\":25,\"width\":720,\"height\":540,\"recovered_key_counts\":{:?},\"elapsed_seconds\":{},\"measurements\":[{}]}}\n",if raised{"raised"}else{"small"},recovered,started.elapsed().as_secs_f64(),measurements.join(","))?;
    report.flush()?;
    if let Ok(counters) = fs::read_to_string("/proc/self/io") {
        let mut io = output(&out.join("engine-io.txt"))?;
        io.write_all(counters.as_bytes())?;
        io.flush()?;
    }
    println!("completed native-frame surface replay");
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn flow_direction_and_depth_blending() {
        let values: Vec<f32> = (0..65536).map(|i| (i % 256 + 1) as f32).collect();
        let mut flow = vec![0.; 65536 * 3];
        for p in flow.chunks_mut(3) {
            p[0] = 1.;
            p[2] = 1.;
        }
        assert_eq!(depth(&values, &flow, 2., 2., true), 4.);
        assert_eq!(depth(&values, &flow, 2., 2., false), 3.);
        assert_eq!(blend(2., 4., 0.25), 2.5);
        assert_eq!(blend(f64::NAN, 4., 0.3), 4.);
    }
    #[test]
    fn triangle_preserves_nearer_surface_and_rejects_depth_edges() {
        let vertex = |x, y, z, c| Vertex {
            x,
            y,
            z,
            c,
            range: z,
        };
        let front = [
            vertex(1., 1., 1., [220, 20, 20]),
            vertex(6., 1., 1., [220, 20, 20]),
            vertex(1., 6., 1., [220, 20, 20]),
        ];
        let back = front.map(|p| Vertex {
            z: 2.,
            range: 2.,
            c: [0, 0, 200],
            ..p
        });
        let mut image = vec![0; 8 * 8 * 3];
        let mut z = vec![f64::INFINITY; 64];
        triangle(front, &mut image, &mut z, 8, 8);
        triangle(back, &mut image, &mut z, 8, 8);
        assert_eq!(&image[(2 * 8 + 2) * 3..(2 * 8 + 2) * 3 + 3], &[220, 20, 20]);
        let mut bad = front;
        bad[2].range = 4.;
        assert_eq!(triangle(bad, &mut image, &mut z, 8, 8), 0);
    }
}
