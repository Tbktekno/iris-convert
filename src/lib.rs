use std::f64::consts::PI;

pub fn formats(ext: &str) -> Vec<&'static str> {
    let group = match ext {
        "doc" | "docx" | "odt" | "rtf" | "txt" => "pdf docx odt rtf",
        "xls" | "xlsx" | "ods" => "pdf xlsx ods",
        "ppt" | "pptx" | "odp" => "pdf pptx odp",
        "png" | "jpg" | "jpeg" | "webp" | "bmp" | "tif" | "tiff" => "png jpg webp bmp",
        _ => "",
    };
    group
        .split_whitespace()
        .filter(|&s| s != ext && !(ext == "jpeg" && s == "jpg"))
        .collect()
}

#[no_mangle]
pub extern "C" fn iris_pick(x: f64, y: f64, n: i32) -> i32 {
    let radius = x.hypot(y);
    if x < 0.0 || !(21.0..=104.0).contains(&radius) || !(1..=4).contains(&n) {
        return -1;
    }
    let step = PI / n as f64;
    let angle = y.atan2(x) + PI / 2.0;
    let index = ((angle / step) as i32).min(n - 1);
    let local = angle - index as f64 * step;
    let delta = local.min(step - local);
    // Match the Cairo path and its 5 px rounded stroke on the nearest edge.
    let side = radius * delta.sin();
    if radius.clamp(26.0, 99.0) * delta.sin() < 8.0 {
        let along = radius * delta.cos();
        let nearest = along.clamp((26_f64.powi(2) - 64.).sqrt(), (99_f64.powi(2) - 64.).sqrt());
        if (along - nearest).hypot(side - 8.) > 5.0 {
            return -1;
        }
    }
    index
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pizza() {
        for (x, y, k) in [
            (42., -90., 0),
            (90., 0., 1),
            (42., 90., 2),
            (0., 0., -1),
            (-50., 0., -1),
            (105., 0., -1),
            (20., 0., -1),
            (60., 35., -1),
            (60., 30., 1),
            (60., 40., 2),
        ] {
            assert_eq!(iris_pick(x, y, 3), k);
        }
    }
    #[test]
    fn targets() {
        assert_eq!(formats("docx"), ["pdf", "odt", "rtf"]);
        assert!(!formats("jpeg").contains(&"jpg"));
        assert!(formats("exe").is_empty());
    }
}
