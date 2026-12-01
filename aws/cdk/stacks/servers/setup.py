import textwrap
from typing import Final

# First boot: Docker with compose and buildx, git, 2 GB swap for builds.
SERVER_SETUP_COMMANDS: Final = textwrap.dedent("""\
    dnf install -y docker git
    systemctl enable --now docker

    plugins=/usr/local/lib/docker/cli-plugins
    mkdir -p "$plugins"
    curl -fsSL -o "$plugins/docker-compose" \\
        https://github.com/docker/compose/releases/download/v2.36.0/docker-compose-linux-aarch64
    curl -fsSL -o "$plugins/docker-buildx" \\
        https://github.com/docker/buildx/releases/download/v0.23.0/buildx-v0.23.0.linux-arm64
    chmod +x "$plugins/docker-compose" "$plugins/docker-buildx"

    dd if=/dev/zero of=/swapfile bs=1M count=2048
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile swap swap defaults 0 0' >> /etc/fstab""")
