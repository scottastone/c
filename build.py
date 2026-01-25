import argparse
import subprocess
import sys
import shutil
import os


def check_for_uv() -> bool:
    try:
        subprocess.check_call(
            ["uv", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("uv not found. Please install uv.")
        return False


def check_for_nuitka() -> bool:
    try:
        subprocess.check_call(
            ["uv", "run", "nuitka", "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except subprocess.CalledProcessError:
        print(
            "Nuitka not found via uv. Please install nuitka by running: uv add nuitka --dev"
        )
        return False


def install():
    print("\nInstalling...")
    source_dist = "c.dist"

    # Destination paths
    install_base = os.path.expanduser("~/.local/share/c-calculator")
    bin_dir = os.path.expanduser("~/.local/bin")
    bin_symlink = os.path.join(bin_dir, "c")

    # 1. Install distribution folder
    if os.path.exists(install_base):
        print(f"Removing existing installation at {install_base}")
        shutil.rmtree(install_base)

    print(f"Copying {source_dist} to {install_base}")
    # ensure parent dir exists
    os.makedirs(os.path.dirname(install_base), exist_ok=True)
    shutil.copytree(source_dist, install_base)

    # 2. Create symlink
    os.makedirs(bin_dir, exist_ok=True)

    # If symlink exists, remove it
    if os.path.lexists(bin_symlink):
        print(f"Removing existing symlink at {bin_symlink}")
        os.remove(bin_symlink)

    # Nuitka in standalone mode produces a binary named after the script (c) or c.bin or c.exe
    # We check for 'c.bin' first as per previous output, then 'c', then 'c.exe'
    target_binary = os.path.join(install_base, "c.bin")
    if not os.path.exists(target_binary):
        target_binary = os.path.join(install_base, "c")
    if not os.path.exists(target_binary):
        target_binary = os.path.join(install_base, "c.exe")

    if not os.path.exists(target_binary):
        print(
            f"Error: Could not find binary in {install_base}. Found: {os.listdir(install_base)}"
        )
        return

    print(f"Linking {target_binary} to {bin_symlink}")
    try:
        os.symlink(target_binary, bin_symlink)
        print(f"\nSuccessfully installed to {bin_symlink}")
        print(
            "You can now run 'c' from anywhere (ensure ~/.local/bin is in your PATH)."
        )

        # ZSH specific advice
        shell = os.environ.get("SHELL", "")
        if "zsh" in shell:
            print("\n\033[1mZSH User Tip:\033[0m")
            print(
                "To prevent ZSH from trying to expand '*' (e.g. in 'c 2 * 3'), add this alias to your ~/.zshrc:"
            )
            print("  alias c='noglob c'")
            print("Then run: source ~/.zshrc")
        else:
            print(
                "\nTip: If you use ZSH, add \"alias c='noglob c'\" to your config to handle '*' without quotes."
            )
    except OSError as e:
        print(f"Error creating symlink: {e}")


def build() -> None:
    if not check_for_uv() or not check_for_nuitka():
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Build and install c calculator")
    parser.add_argument(
        "--install", action="store_true", help="Install to ~/.local/bin"
    )
    args = parser.parse_args()

    # Clean previous build artifacts
    for path in ["c.dist", "c.build"]:
        if os.path.exists(path):
            print(f"Cleaning {path}...")
            shutil.rmtree(path)

    nuitka_cmd = [
        "uv",
        "run",
        "nuitka",
        # Optimizations
        "--standalone",  # Folder mode (faster startup, avoids onefile unpacking)
        "--lto=yes",  # Link Time Optimization (slower build, faster code)
        "--python-flag=no_docstrings",  # Strip docstrings
        "--python-flag=-S",
        # Build config
        "--remove-output",  # Clean temp build directory
        "--assume-yes-for-downloads",  # Auto-download ccache/depends if needed
        "--output-filename=c",
        # Target
        "c.py",
    ]

    print(f"Running build command:\n{' '.join(nuitka_cmd)}\n")
    try:
        subprocess.check_call(nuitka_cmd)
        print("\nBuild successful!")

        if args.install:
            install()
        else:
            print("Executable is located at: c.dist/c (or c.dist/c.exe on Windows)")
            print("To verify speed, try: hyperfine 'c.dist/c 2 + 2'")
            print("To install, run: uv run build.py --install")

        # run c.dist/c once to ensure it works
        subprocess.check_call(
            ["c.dist/c", "2 + 2"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    except subprocess.CalledProcessError as e:
        print(f"\nBuild failed with exit code {e.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    build()
