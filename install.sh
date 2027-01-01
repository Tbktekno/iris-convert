#!/bin/bash
set -eu
cd "$(dirname "$0")"
lib="$HOME/.local/lib/iris"
ext="${XDG_DATA_HOME:-$HOME/.local/share}/nemo-python/extensions"
launcher="${XDG_DATA_HOME:-$HOME/.local/share}/applications/iris-settings.desktop"
if [ "${1:-}" = uninstall ]; then
    rm -f "$launcher" "$lib/glass.py" "$lib/settings.py" "$ext/Iris.py" "$lib/iris" "$lib/libiris.so"
else
    cargo test --offline
    cargo build --release --offline
    install -Dm755 target/release/iris "$lib/iris"
    install -Dm644 target/release/libiris.so "$lib/libiris.so"
    install -m644 glass.py settings.py "$lib/"
    mkdir -p "$(dirname "$launcher")"
    sed "s|/usr/lib/iris-convert/settings.py|\"$lib/settings.py\"|" iris-settings.desktop > "$launcher"
    install -Dm644 Iris.py "$ext/Iris.py"
fi
echo 'Selesaikan operasi berkas, lalu jalankan nemo -q dan buka kembali Nemo.'
