#!/usr/bin/env bash

set -e

echo "=== Installing SysCORE System-wide ==="

# Build binary if not built yet
if [ ! -f "dist/syscore" ]; then
    echo "Binary dist/syscore not found. Running build.sh first..."
    ./build.sh
fi

# Copy binary to system path
echo "Copying binary to /usr/local/bin/syscore..."
sudo cp dist/syscore /usr/local/bin/syscore
sudo chmod +x /usr/local/bin/syscore

# Create desktop entry for Ubuntu Application Menu
echo "Creating application shortcut (/usr/share/applications/syscore.desktop)..."
cat <<EOF | sudo tee /usr/share/applications/syscore.desktop > /dev/null
[Desktop Entry]
Name=SysCORE
Comment=System & Hardware Control Panel for Linux
Exec=/usr/local/bin/syscore
Icon=utilities-system-monitor
Terminal=false
Type=Application
Categories=System;Monitor;
EOF

echo "=== Installation Complete! ==="
echo "You can now launch SysCORE from your Application Menu or run 'syscore' in terminal."
