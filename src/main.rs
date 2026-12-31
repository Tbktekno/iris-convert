use iris::formats;
use std::os::unix::ffi::OsStrExt;
use std::{
    env,
    fs::{self, DirBuilder, OpenOptions},
    io::{self, ErrorKind},
    os::unix::fs::DirBuilderExt,
    path::{Path, PathBuf},
    process::Command,
};

fn fail(s: &str) -> io::Error {
    io::Error::new(ErrorKind::Other, s)
}
fn choices(p: &Path) -> Vec<&'static str> {
    formats(
        &p.extension()
            .unwrap_or_default()
            .to_string_lossy()
            .to_ascii_lowercase(),
    )
}
fn convert(input: &Path, to: &str) -> io::Result<PathBuf> {
    let options = choices(input);
    if !input.is_file() || !options.contains(&to) {
        return Err(fail("Format tidak didukung"));
    }
    let dir = input.parent().ok_or_else(|| fail("Folder tidak valid"))?;
    let tmp = dir.join(format!(".iris-{}", std::process::id()));
    DirBuilder::new().mode(0o700).create(&tmp)?;
    let result = (|| {
        let output = tmp.join(format!("input.{to}"));
        let mut cmd = if options.contains(&"pdf") {
            let source = tmp.join("input").with_extension(input.extension().unwrap());
            fs::copy(input, &source)?;
            let mut c = Command::new("libreoffice");
            let uri: String = tmp
                .as_os_str()
                .as_bytes()
                .iter()
                .map(|&b| {
                    if b == b'/' || b.is_ascii_alphanumeric() {
                        (b as char).to_string()
                    } else {
                        format!("%{b:02X}")
                    }
                })
                .collect();
            c.arg(format!("-env:UserInstallation=file://{uri}/profile"))
                .args(["--headless", "--convert-to", to, "--outdir"])
                .arg(&tmp)
                .arg(source);
            c
        } else {
            let mut c = Command::new("convert");
            let source = tmp.join("input").with_extension(input.extension().unwrap());
            fs::copy(input, &source)?;
            c.current_dir(&tmp)
                .arg(format!(
                    "{}[0]",
                    source.file_name().unwrap().to_string_lossy()
                ))
                .arg("-auto-orient")
                .arg(output.file_name().unwrap());
            c
        };
        let r = cmd.output()?;
        if !r.status.success() || output.metadata().map_or(true, |m| m.len() == 0) {
            eprintln!("{}", String::from_utf8_lossy(&r.stderr));
            return Err(fail(
                "Konversi gagal. Periksa format dan aplikasi pendukung.",
            ));
        }
        for i in 0..10000 {
            let mut name = input.file_stem().unwrap().to_owned();
            if i > 0 {
                name.push(format!(" ({i})"))
            }
            name.push(format!(".{to}"));
            let dest = dir.join(name);
            match OpenOptions::new().write(true).create_new(true).open(&dest) {
                Ok(mut f) => {
                    if let Err(e) = fs::File::open(&output)
                        .and_then(|mut src| io::copy(&mut src, &mut f))
                        .and_then(|_| f.sync_all())
                    {
                        let _ = fs::remove_file(&dest);
                        return Err(e);
                    }
                    return Ok(dest);
                }
                Err(e) if e.kind() == ErrorKind::AlreadyExists => continue,
                Err(e) => return Err(e),
            }
        }
        Err(fail("Nama berkas penuh"))
    })();
    let _ = fs::remove_dir_all(tmp);
    result
}
fn main() {
    let args: Vec<_> = env::args_os().collect();
    if args.len() != 3 {
        eprintln!("iris FILE pdf | iris --formats FILE");
        std::process::exit(2)
    }
    if args[1] == "--formats" {
        println!("{}", choices(Path::new(&args[2])).join(" "));
        return;
    }
    let path = env::current_dir().unwrap().join(&args[1]);
    match convert(&path, &args[2].to_string_lossy().to_lowercase()) {
        Ok(p) => println!("{}", p.display()),
        Err(e) => {
            eprintln!("{e}");
            std::process::exit(1)
        }
    }
}
