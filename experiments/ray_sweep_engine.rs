//! Std-only CPU ray-domain comparison engine. Binary input packed by optical_sweep.py.
use std::{
    env,
    fs::{self, File, OpenOptions},
    io::{self, BufReader, BufWriter, Read, Write},
    path::Path,
    time::{Duration, Instant},
};
#[path = "ray_replay.rs"]
mod replay;
#[path = "ray_replay_mesh.rs"]
mod replay_mesh;
#[path = "ray_shadows.rs"]
mod shadows;
#[path = "ray_hybrid.rs"]
mod hybrid;
#[path = "ray_match.rs"]
mod match_video;
#[path = "ray_tactics.rs"]
mod tactics;
#[path = "ray_standing.rs"]
mod standing;
#[derive(Clone, Copy, Debug)]
struct V(f64, f64, f64);
impl V {
    fn dot(self, b: V) -> f64 {
        self.0 * b.0 + self.1 * b.1 + self.2 * b.2
    }
    fn mul(self, s: f64) -> V {
        V(self.0 * s, self.1 * s, self.2 * s)
    }
    fn add(self, b: V) -> V {
        V(self.0 + b.0, self.1 + b.1, self.2 + b.2)
    }
    fn sub(self, b: V) -> V {
        self.add(b.mul(-1.))
    }
    fn unit(self) -> V {
        self.mul(1. / self.dot(self).sqrt().max(1e-12))
    }
    fn cross(self, b: V) -> V {
        V(
            self.1 * b.2 - self.2 * b.1,
            self.2 * b.0 - self.0 * b.2,
            self.0 * b.1 - self.1 * b.0,
        )
    }
}
type Mat = [V; 3]; // columns: view -> source camera
fn mv(m: Mat, v: V) -> V {
    m[0].mul(v.0).add(m[1].mul(v.1)).add(m[2].mul(v.2))
}
fn mt(m: Mat, v: V) -> V {
    V(m[0].dot(v), m[1].dot(v), m[2].dot(v))
}
fn rotate(b: Mat, y: f64, p: f64) -> Mat {
    let (sy, cy) = y.sin_cos();
    let (sp, cp) = p.sin_cos();
    [
        mv(b, V(cy, 0., -sy)),
        mv(b, V(sy * sp, cp, cy * sp)),
        mv(b, V(sy * cp, -sp, cy * cp)),
    ]
}
fn look(b: Mat, pos: V, target: V) -> Mat {
    let f = target.sub(pos).unit();
    let r = f.cross(b[1].mul(-1.)).unit();
    [r, f.cross(r).unit(), f]
}
fn median(v: &mut [f64]) -> f64 {
    v.sort_by(|a, b| a.total_cmp(b));
    let n = v.len();
    if n % 2 == 1 {
        v[n / 2]
    } else {
        (v[n / 2 - 1] + v[n / 2]) * 0.5
    }
}
fn unproject(x: f64, y: f64, l: [f64; 6]) -> V {
    let dx = x - l[0];
    let dy = y - l[1];
    let r = dx.hypot(dy);
    let q = r / l[2];
    let mut th = q;
    for _ in 0..16 {
        let t2 = th * th;
        th -= (th * (1. + l[3] * t2 + l[4] * t2 * t2) - q)
            / (1. + 3. * l[3] * t2 + 5. * l[4] * t2 * t2);
    }
    if r < 1e-10 {
        V(0., 0., 1.)
    } else {
        V(th.sin() * dx / r, th.sin() * dy / r, th.cos())
    }
}
fn project(v: V, l: [f64; 6]) -> (f64, f64) {
    let r = v.0.hypot(v.1);
    let th = r.atan2(v.2);
    let rad = l[2] * th * (1. + l[3] * th * th + l[4] * th.powi(4));
    (
        l[0] + rad * v.0 / r.max(1e-12),
        l[1] + rad * v.1 / r.max(1e-12),
    )
}
fn u32r(r: &mut impl Read) -> io::Result<usize> {
    let mut a = [0; 4];
    r.read_exact(&mut a)?;
    Ok(u32::from_le_bytes(a) as usize)
}
fn f64r(r: &mut impl Read) -> io::Result<f64> {
    let mut a = [0; 8];
    r.read_exact(&mut a)?;
    Ok(f64::from_le_bytes(a))
}
struct View {
    range: Vec<f32>,
    mask: Vec<u8>,
    rgb: Vec<u8>,
}
fn view(r: &mut impl Read, n: usize) -> io::Result<View> {
    let mut bytes = vec![0; 4 * n];
    r.read_exact(&mut bytes)?;
    let range = bytes
        .chunks_exact(4)
        .map(|a| f32::from_le_bytes(a.try_into().unwrap()))
        .collect();
    let mut mask = vec![0; n];
    r.read_exact(&mut mask)?;
    let mut rgb = vec![0; 3 * n];
    r.read_exact(&mut rgb)?;
    Ok(View { range, mask, rgb })
}
fn sample(v: &View, ray: V, rot: Mat, w: usize, h: usize, fx: f64) -> Option<(f64, [u8; 3], f64)> {
    let q = mt(rot, ray);
    if q.2 <= 0. {
        return None;
    }
    let x = (q.0 / q.2 * fx + w as f64 / 2.).floor() as isize;
    let y = (q.1 / q.2 * fx + h as f64 / 2.).floor() as isize;
    if x < 1 || y < 1 || x >= w as isize - 1 || y >= h as isize - 1 {
        return None;
    }
    let i = y as usize * w + x as usize;
    let r = v.range[i] as f64;
    if v.mask[i] == 0 || !r.is_finite() || r <= 0. {
        return None;
    }
    for j in [i - 1, i + 1, i - w, i + w] {
        let a = v.range[j] as f64;
        if v.mask[j] == 0 || !a.is_finite() || a <= 0. || (a - r).abs() > 0.04 * a.min(r) {
            return None;
        }
    }
    Some((r, [v.rgb[3 * i], v.rgb[3 * i + 1], v.rgb[3 * i + 2]], q.2))
}
fn solve(mut a: Vec<Vec<f64>>, mut b: Vec<f64>) -> Option<Vec<f64>> {
    let n = b.len();
    for c in 0..n {
        let row = (c..n).max_by(|&i, &j| a[i][c].abs().total_cmp(&a[j][c].abs()))?;
        if a[row][c].abs() < 1e-10 {
            return None;
        }
        a.swap(c, row);
        b.swap(c, row);
        let d = a[c][c];
        for j in c..n {
            a[c][j] /= d
        }
        b[c] /= d;
        for i in 0..n {
            if i == c {
                continue;
            }
            let m = a[i][c];
            for j in c..n {
                a[i][j] -= m * a[c][j]
            }
            b[i] -= m * b[c];
        }
    }
    Some(b)
}
fn graph_scales(ranges: &[Vec<f64>], centre: usize) -> (Vec<f64>, usize) {
    let n = ranges.len();
    let mut a = vec![vec![0.; n]; n];
    let mut b = vec![0.; n];
    let mut edges = 0;
    for i in 0..n {
        for j in i + 1..n {
            let mut d: Vec<f64> = ranges[i]
                .iter()
                .zip(&ranges[j])
                .filter_map(|(&x, &y)| {
                    if x.is_finite() && y.is_finite() {
                        Some((y / x).ln())
                    } else {
                        None
                    }
                })
                .collect();
            if d.len() < 500 {
                continue;
            }
            let weight = d.len().min(10000) as f64;
            let m = median(&mut d);
            a[i][i] += weight;
            a[j][j] += weight;
            a[i][j] -= weight;
            a[j][i] -= weight;
            b[i] += weight * m;
            b[j] -= weight * m;
            edges += 1;
        }
    }
    // Fix only the graph gauge; preserve actual frame-to-frame differences.
    a[centre][centre] += 1e6;
    let x = solve(a, b).unwrap_or_else(|| vec![f64::NAN; n]);
    (x.iter().map(|v| v.exp()).collect(), edges)
}
fn render(
    rays: &[V],
    ranges: &[f64],
    colors: &[[u8; 3]],
    camera: Mat,
    pos: V,
    w: usize,
    h: usize,
) -> Vec<u8> {
    let mut image = vec![0; w * h * 3];
    for px in image.chunks_mut(3) {
        px.copy_from_slice(&[20, 29, 25]);
    }
    let mut zbuf = vec![f64::INFINITY; w * h];
    let fx = w as f64 / (2. * (40f64.to_radians()).tan());
    for i in 0..rays.len() {
        let d = ranges[i];
        if !d.is_finite() || d <= 0. {
            continue;
        }
        let q = mt(camera, rays[i].mul(d).sub(pos));
        if q.2 <= 1e-4 {
            continue;
        }
        let x = (fx * q.0 / q.2 + w as f64 / 2.).round() as isize;
        let y = (fx * q.1 / q.2 + h as f64 / 2.).round() as isize;
        // Fixed four-pixel splats visualize the coarse common-ray grid in all variants.
        for (dx, dy) in (-1..=2).flat_map(|dy| (-1..=2).map(move |dx| (dx, dy))) {
            let (xx, yy) = (x + dx, y + dy);
            if xx < 0 || yy < 26 || xx >= w as isize || yy >= h as isize {
                continue;
            }
            let k = yy as usize * w + xx as usize;
            if q.2 < zbuf[k] {
                zbuf[k] = q.2;
                image[3 * k..3 * k + 3].copy_from_slice(&colors[i]);
            }
        }
    }
    image
}
fn output(path: &Path) -> io::Result<BufWriter<File>> {
    Ok(BufWriter::with_capacity(
        8 << 20,
        OpenOptions::new().write(true).create_new(true).open(path)?,
    ))
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = env::args().collect();
    if args.len()==4&&args[1]=="--continuity"{return standing::continuity::run(Path::new(&args[2]),Path::new(&args[3]));}
    if args.len()==6&&args[1]=="--continuity-flow"{return standing::continuity::flow(Path::new(&args[2]),Path::new(&args[3]),Path::new(&args[4]),Path::new(&args[5]));}
    if args.len()==5&&args[1]=="--ball-proxy"{return standing::continuity::ball(Path::new(&args[2]),Path::new(&args[3]),Path::new(&args[4]));}
    if args.len()==4 && args[1]=="--standing" {
        return standing::run(Path::new(&args[2]),Path::new(&args[3]),false);
    }
    if args.len()==4 && args[1]=="--standing-probe" {
        return standing::run(Path::new(&args[2]),Path::new(&args[3]),true);
    }
    if args.len()==5 && args[1]=="--replay-mesh" {
        return replay::run_mesh(Path::new(&args[2]),Path::new(&args[3]),Path::new(&args[4]));
    }
    if args.len()==5 && args[1]=="--replay-shadow-color" {
        return replay::run_shadow_color(Path::new(&args[2]),Path::new(&args[3]),Path::new(&args[4]));
    }
    if args.len()==5 && args[1]=="--replay-shadow" {
        return replay::run_shadow(Path::new(&args[2]),Path::new(&args[3]),Path::new(&args[4]));
    }
    if args.len()==4 && args[1]=="--shirt-maps" {
        return tactics::shirt_maps(Path::new(&args[2]),Path::new(&args[3]));
    }
    if args.len()==4 && args[1]=="--tactics" {
        return tactics::run(Path::new(&args[2]),Path::new(&args[3]));
    }
    if args.len()==4 && args[1]=="--match-stream" {
        return match_video::run(Path::new(&args[2]),Path::new(&args[3]));
    }
    if args.len()==4 && args[1]=="--hybrid" {
        return hybrid::run(Path::new(&args[2]),Path::new(&args[3]));
    }
    if args.len()==4 && args[1]=="--shadow-fixtures" {
        return shadows::run(Path::new(&args[2]),Path::new(&args[3]));
    }
    if (args.len() == 4 || (args.len() == 5 && args[4] == "--raised")) && args[1] == "--replay" {
        return replay::run(Path::new(&args[2]), Path::new(&args[3]), args.len() == 5);
    }
    let dense_depth = args.len()==4 && args[3]=="--dense-depth";
    let points_only = dense_depth || (args.len() == 4 && args[3] == "--points-only");
    if args.len() != 3 && !points_only {
        eprintln!("Usage: ray_sweep_engine INPUT_BLOCK NEW_OUTPUT_DIR [--points-only]");
        std::process::exit(2)
    }
    let started = Instant::now();
    let mut last_flush = Instant::now();
    let mut input = BufReader::with_capacity(8 << 20, File::open(&args[1])?);
    let mut magic = [0; 8];
    input.read_exact(&mut magic)?;
    if &magic != if dense_depth {b"FSWEEP02"} else {b"FSWEEP01"} {
        return Err("Wrong interchange version".into());
    }
    let nf = u32r(&mut input)?;
    let nv = u32r(&mut input)?;
    let w = u32r(&mut input)?;
    let h = u32r(&mut input)?;
    let grid = u32r(&mut input)?;
    let centre = u32r(&mut input)?;
    if (dense_depth && (nf!=2 || w!=1024 || h!=768 || grid!=1024)) ||
       (!dense_depth && (nf!=8 || grid!=256)) || nv != 9 || w > 1024 || h > 1024 || w < 4 || h < 4 || centre >= nv {
        return Err("Pilot bounds changed".into());
    }
    let mut lens = [0.; 6];
    for v in &mut lens {
        *v = f64r(&mut input)?;
    }
    let fov = f64r(&mut input)?;
    if !lens.iter().all(|x| x.is_finite()) || lens[2] <= 0. || fov <= 0. || fov >= 170. {
        return Err("Invalid lens/FOV".into());
    }
    let mut rotations = Vec::new();
    for _ in 0..nv {
        let mut rows = [0.; 9];
        for v in &mut rows {
            *v = f64r(&mut input)?;
        }
        rotations.push([
            V(rows[0], rows[3], rows[6]),
            V(rows[1], rows[4], rows[7]),
            V(rows[2], rows[5], rows[8]),
        ]);
    }
    let n = grid * grid;
    let mut rays = vec![V(0., 0., 1.); n];
    let mut valid = vec![false; n];
    for y in 0..grid {
        for x in 0..grid {
            let xx = (x as f64 + 0.5) * 1024. / grid as f64;
            let yy = (y as f64 + 0.5) * 1024. / grid as f64;
            let i = y * grid + x;
            valid[i] = (xx - lens[0]).hypot(yy - lens[1]) < lens[5] - 2.;
            rays[i] = unproject(xx, yy, lens);
        }
    }
    let out = Path::new(&args[2]);
    fs::create_dir(out)?;
    let mut optical = if points_only {
        None
    } else {
        Some(output(&out.join("optical.rgb"))?)
    };
    let mut inspection = if points_only {
        None
    } else {
        Some(output(&out.join("inspection.rgb"))?)
    };
    let mut clouds = if points_only {
        Some(output(&out.join(if dense_depth {"depth.bin"} else {"consensus.bin"}))?)
    } else {
        None
    };
    if let Some(file) = clouds.as_mut() {
        file.write_all(if dense_depth {b"FSDEP001"} else {b"FSWPC001"})?;
        file.write_all(&(nf as u32).to_le_bytes())?;
        if dense_depth {
            file.write_all(&(grid as u32).to_le_bytes())?;
            for value in lens {file.write_all(&value.to_le_bytes())?;}
        }
        for column in rotations[centre] {
            for value in [column.0, column.1, column.2] {
                file.write_all(&value.to_le_bytes())?;
            }
        }
    }
    let panel_w = 432;
    let panel_h = 324;
    let fx = w as f64 / (2. * (fov.to_radians() / 2.).tan());
    let base = rotations[centre];
    let mut scales = vec![1.; nv];
    let mut reference = 0.;
    let mut frame_metrics = Vec::new();
    let mut edges = 0;
    for frame in 0..nf {
        if started.elapsed() > Duration::from_secs(300) {
            return Err("CPU wall budget exhausted".into());
        }
        let time = f64r(&mut input)?;
        let mut views = Vec::new();
        for _ in 0..nv {
            views.push(view(&mut input, w * h)?)
        }
        let mut ranges = vec![vec![f64::NAN; n]; nv];
        let mut view_colors = vec![vec![[0; 3]; n]; nv];
        let mut scores = vec![vec![-1.; n]; nv];
        for i in 0..n {
            if !valid[i] {
                continue;
            }
            for v in 0..nv {
                if let Some((r, c, s)) = sample(&views[v], rays[i], rotations[v], w, h, fx) {
                    ranges[v][i] = r;
                    view_colors[v][i] = c;
                    scores[v][i] = s;
                }
            }
        }
        if frame == 0 {
            let result = graph_scales(&ranges, centre);
            scales = result.0;
            edges = result.1;
            if !scales.iter().all(|x| x.is_finite() && *x > 0.) {
                return Err("Disconnected view-overlap scale graph".into());
            }
            let mut d: Vec<f64> = ranges[centre]
                .iter()
                .copied()
                .filter(|x| x.is_finite())
                .collect();
            if d.is_empty() {
                return Err("No valid central range".into());
            }
            reference = median(&mut d);
        }
        let mut methods = vec![vec![f64::NAN; n]; 3];
        let mut colors = vec![vec![[0; 3]; n]; 3];
        let mut multi = 0;
        let mut residuals = Vec::new();
        let mut owners = vec![0u8; n];
        let mut contributors=vec![0u8;n];
        for i in 0..n {
            methods[0][i] = ranges[centre][i];
            colors[0][i] = view_colors[centre][i];
            let owner = (0..nv)
                .max_by(|&a, &b| scores[a][i].total_cmp(&scores[b][i]))
                .unwrap();
            if scores[owner][i] < 0. {
                continue;
            }
            owners[i] = owner as u8;
            methods[1][i] = ranges[owner][i];
            colors[1][i] = view_colors[owner][i];
            colors[2][i] = view_colors[owner][i];
            let mut values: Vec<f64> = (0..nv)
                .filter_map(|v| {
                    if ranges[v][i].is_finite() {
                        Some(ranges[v][i] * scales[v])
                    } else {
                        None
                    }
                })
                .collect();
            if values.len() > 1 {
                multi += 1;
            }
            contributors[i]=values.len() as u8;
            let m = median(&mut values);
            for d in &values {
                residuals.push((d / m).ln().abs());
            }
            methods[2][i] = m;
        }
        let covered: Vec<usize> = methods
            .iter()
            .map(|r| r.iter().filter(|x| x.is_finite()).count())
            .collect();
        let residual = if residuals.is_empty() {
            0.
        } else {
            median(&mut residuals)
        };
        frame_metrics.push(format!("{{\"requested_seconds\":{},\"source_grid_valid\":{},\"covered\":[{},{},{}],\"multi_contributor_rays\":{},\"consensus_median_abs_log_residual\":{}}}",time,valid.iter().filter(|x|**x).count(),covered[0],covered[1],covered[2],multi,residual));
        if let Some(file) = clouds.as_mut() {
            if frame == 0 {
                file.write_all(&reference.to_le_bytes())?;
            }
            file.write_all(&time.to_le_bytes())?;
            if dense_depth {
                for distance in &methods[2] {file.write_all(&(*distance as f32).to_le_bytes())?;}
                file.write_all(&contributors)?;
                if last_flush.elapsed()>Duration::from_secs(3) {file.flush()?;last_flush=Instant::now();}
                continue;
            }
            file.write_all(&(covered[2] as u32).to_le_bytes())?;
            for i in 0..n {
                let distance = methods[2][i];
                if !distance.is_finite() {
                    continue;
                }
                let p = rays[i].mul(distance);
                for value in [p.0, p.1, p.2] {
                    file.write_all(&(value as f32).to_le_bytes())?;
                }
                file.write_all(&colors[2][i])?;
                file.write_all(&[owners[i]])?;
            }
            if last_flush.elapsed() > Duration::from_secs(3) {
                file.flush()?;
                last_flush = Instant::now();
            }
            continue;
        }
        for sub in 0..12 {
            let video = frame * 12 + sub;
            let u = video as f64 / (nf * 12 - 1) as f64;
            let yaw = (-40. + 80. * u).to_radians();
            let pitch = (15. * (2. * std::f64::consts::PI * u).sin()).to_radians();
            let rot = rotate(base, yaw, pitch);
            let lateral = base[0]
                .mul(reference * 0.22 * (2. * std::f64::consts::PI * u).sin())
                .add(base[2].mul(-reference * 0.12));
            let inspection_rot = look(base, lateral, base[2].mul(reference));
            let mut row_o = vec![0; panel_w * 3 * panel_h * 3];
            let mut row_i = vec![0; row_o.len()];
            for variant in 0..3 {
                let a = render(
                    &rays,
                    &methods[variant],
                    &colors[variant],
                    rot,
                    V(0., 0., 0.),
                    panel_w,
                    panel_h,
                );
                let b = render(
                    &rays,
                    &methods[variant],
                    &colors[variant],
                    inspection_rot,
                    lateral,
                    panel_w,
                    panel_h,
                );
                for y in 0..panel_h {
                    let dst = (y * panel_w * 3 + variant * panel_w) * 3;
                    row_o[dst..dst + panel_w * 3]
                        .copy_from_slice(&a[y * panel_w * 3..(y + 1) * panel_w * 3]);
                    row_i[dst..dst + panel_w * 3]
                        .copy_from_slice(&b[y * panel_w * 3..(y + 1) * panel_w * 3]);
                }
            }
            optical.as_mut().unwrap().write_all(&row_o)?;
            inspection.as_mut().unwrap().write_all(&row_i)?;
            if last_flush.elapsed() > Duration::from_secs(3) {
                optical.as_mut().unwrap().flush()?;
                inspection.as_mut().unwrap().flush()?;
                last_flush = Instant::now();
            }
        }
    }
    if let Some(file) = optical.as_mut() {
        file.flush()?;
    }
    if let Some(file) = inspection.as_mut() {
        file.flush()?;
    }
    if let Some(file) = clouds.as_mut() {
        file.flush()?;
    }
    let mut tail = [0; 1];
    if input.read(&mut tail)? != 0 {
        return Err("Unexpected trailing interchange data".into());
    }
    let mut report = output(&out.join("metrics.json"))?;
    if dense_depth {
        writeln!(report,"{{\"status\":\"completed\",\"mode\":\"native-ray-depth\",\"frames\":{},\"grid\":{},\"graph_edges\":{},\"frozen_scales\":{:?},\"first_central_reference\":{},\"elapsed_seconds\":{},\"frame_metrics\":[{}]}}",nf,grid,edges,scales,reference,started.elapsed().as_secs_f64(),frame_metrics.join(","))?;
    } else {
        write!(report,"{{\"status\":\"completed\",\"points_only\":{},\"frames\":8,\"fps_geometry\":2,\"fps_video\":24,\"video_frames\":{},\"width\":1296,\"height\":324,\"graph_edges\":{},\"frozen_scales\":{:?},\"first_central_reference\":{},\"elapsed_seconds\":{},\"frame_metrics\":[{}]}}\n",points_only,if points_only {0} else {96},edges,scales,reference,started.elapsed().as_secs_f64(),frame_metrics.join(","))?;
    }
    report.flush()?;
    // Snapshot after the large buffered writes, before exit removes /proc/self/io.
    if let Ok(counters) = fs::read_to_string("/proc/self/io") {
        let mut io_report = output(&out.join("engine-io.txt"))?;
        io_report.write_all(counters.as_bytes())?;
        io_report.flush()?;
    }
    println!("completed optical sweep comparison");
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn calibrated_ray_roundtrip() {
        let l = [514.7, 508.2, 421.8, -0.0778, 0., 504.2];
        for (x, y) in [(100., 400.), (800., 400.), (514.7, 508.2), (500., 40.)] {
            let r = unproject(x, y, l);
            let p = project(r, l);
            assert!((p.0 - x).abs() < 1e-7 && (p.1 - y).abs() < 1e-7);
            assert!((r.dot(r) - 1.).abs() < 1e-10)
        }
    }
    #[test]
    fn scale_graph_recovers_known_scaling() {
        let r = vec![vec![2.; 600], vec![4.; 600], vec![1.; 600]];
        let (s, e) = graph_scales(&r, 0);
        assert_eq!(e, 3);
        assert!((s[0] - 1.).abs() < 1e-9);
        assert!((s[1] - 0.5).abs() < 1e-9);
        assert!((s[2] - 2.).abs() < 1e-9);
    }
    #[test]
    fn ownership_uses_only_valid_samples() {
        let rot = [V(1., 0., 0.), V(0., 1., 0.), V(0., 0., 1.)];
        let mut view = View {
            range: vec![2.; 36],
            mask: vec![1; 36],
            rgb: vec![128; 108],
        };
        assert!(sample(&view, V(0., 0., 1.), rot, 6, 6, 3.).is_some());
        view.mask[21] = 0;
        assert!(sample(&view, V(0., 0., 1.), rot, 6, 6, 3.).is_none());
        view.mask[21] = 1;
        view.range[20] = 10.;
        assert!(sample(&view, V(0., 0., 1.), rot, 6, 6, 3.).is_none());
    }
    #[test]
    fn disconnected_graph_is_rejected() {
        let (scales, _) = graph_scales(&[vec![1.; 600], vec![f64::NAN; 600]], 0);
        assert!(scales.iter().any(|x| !x.is_finite()));
    }
    #[test]
    fn look_rotation_preserves_ray_geometry() {
        let b = [V(1., 0., 0.), V(0., 1., 0.), V(0., 0., 1.)];
        let r = look(b, V(1., 0., 0.), V(0., 0., 5.));
        assert!(r[0].dot(r[1]).abs() < 1e-10);
        assert!(r[1].dot(r[2]).abs() < 1e-10);
        assert!((r[0].dot(r[0]) - 1.).abs() < 1e-10);
        let v = V(0.3, -0.2, 2.);
        let p = mt(r, mv(r, v));
        assert!((p.sub(v)).dot(p.sub(v)) < 1e-20);
    }
}
