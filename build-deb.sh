#!/bin/bash
set -euo pipefail
umask 022
cd "$(dirname "$0")"
version=$(awk -F'"' '/^version =/ {print $2}' Cargo.toml)
arch=$(dpkg --print-architecture)
stage=$(mktemp -d)
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/DEBIAN" "$stage/usr/lib/iris-convert" "$stage/usr/share/nemo-python/extensions"
rustc --edition=2021 --test src/lib.rs -o "$stage/tests"
"$stage/tests"
rm "$stage/tests"
rustc --edition=2021 -C opt-level=s --crate-name iris --crate-type=rlib,cdylib src/lib.rs --out-dir "$stage"
# Leave optional glibc 2.39 pidfd symbols unresolved so Rust uses its portable spawn fallback.
rustc --edition=2021 -C opt-level=s -C link-arg=-Wl,--wrap=pidfd_spawnp,--wrap=pidfd_getpid src/main.rs --extern iris="$stage/libiris.rlib" -o "$stage/usr/lib/iris-convert/iris"
rm "$stage/libiris.rlib"
mv "$stage/libiris.so" "$stage/usr/lib/iris-convert/"
strip --strip-unneeded "$stage/usr/lib/iris-convert/"*
sed 's|^ROOT = .*|ROOT = Path("/usr/lib/iris-convert")|' Iris.py > "$stage/usr/share/nemo-python/extensions/Iris.py"
install -m644 glass.py settings.py "$stage/usr/lib/iris-convert/"
install -Dm644 iris-settings.desktop "$stage/usr/share/applications/iris-settings.desktop"
cat > "$stage/DEBIAN/control" <<META
Package: iris-convert
Version: $version
Architecture: $arch
Maintainer: Tbktekno <160647369+Tbktekno@users.noreply.github.com>
Homepage: https://github.com/Tbktekno/iris-convert
Depends: libc6 (>= 2.35), libgcc-s1, nemo, nemo-python | python3-nemo, python3-gi-cairo, libreoffice-writer, libreoffice-calc, libreoffice-impress, imagemagick, libnotify-bin
Description: Radial file conversion menu for Nemo on Linux Mint Cinnamon
META
dpkg-deb -Zxz --root-owner-group --build "$stage" "iris-convert_${version}_${arch}.deb"
