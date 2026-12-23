# Win10-gtk-theme

English | [简体中文](readme-zh_cn.md)

A plain Windows 10-inspired desktop theme, featuring classic square-cornered windows, authentic Windows 10 titlebar colors, and matching light / dark Start Menus.

Pick your color directly in **System Settings → Themes**: 35 Windows accent colors × light and dark variants, 70 color schemes in total, with no extra configuration needed.

## Installation

### Option 1: One-command system install (recommended for ISO building / multi-user)

```sh
sudo ./install.sh
```

Running as root installs all 76 themes at once — 6 base variants plus 70 accent color schemes (35 colors × light/dark) — into `/usr/share/themes`. They are shared system-wide, so any newly created user can pick them right away in System Settings → Themes. Requires `python3` plus `sassc` or `python3-sass` to compile the accent CSS (on Ubuntu/Debian: `sudo apt install sassc python3-sass`).

### Option 2: Install for the current user only (no root required)

```sh
./install.sh
```

When run as a regular user, all 76 themes are installed into `~/.themes`.

### Option 3: Build install packages

Prebuilt packages for all three platforms (deb / RPM / Arch) are available on the [Releases](https://github.com/mayloglog/Win10_gtk_theme/releases) page. Download the one for your distribution and install it — all of them place the themes under `/usr/share/themes`.

The RPM package is GPG-signed with [RPM-GPG-KEY-win10-gtk-theme](RPM-GPG-KEY-win10-gtk-theme) (fingerprint `F350 EB57 09FC 1FBF FA0F E352 6356 A641 C833 9976`). On distributions that enforce signature checking by default (such as Fedora), import the public key first:

```sh
sudo rpm --import RPM-GPG-KEY-win10-gtk-theme
```

Then install with the command for your distribution:

```sh
# Debian / Ubuntu
sudo dpkg -i win10-gtk-theme_1.0.1_all.deb
# RPM-based (Fedora / RHEL / openSUSE); dnf also resolves the zstd dependency
sudo dnf install ./win10-gtk-theme-1.0.1-1.noarch.rpm
# Arch-based
sudo pacman -U win10-gtk-theme-1.0.1-1-any.pkg.tar.zst
```

To generate the packages yourself from source, run from the repository root:

```sh
./scripts/build-deb.sh 1.0.1 # build the deb package into dist/
./scripts/build-rpm.sh       # build the RPM package into dist/ (auto-installs missing sassc / zstd / rpmbuild)
./scripts/build-arch.sh      # build the Arch package into dist/ (auto-installs missing sassc / zstd)
```

### Activating the theme

Open **System Settings → Themes**:

- **Applications**: choose any `Win10-XX-Color` to change the titlebar and overall look by color.
- **Desktop (Cinnamon theme)**: choose the same `Win10-XX-Color` so the Start Menu selection matches the titlebar accent.
- **Window Borders (WM theme)**: set to any `Win10*` so every window titlebar follows the accent color.

### libadwaita / GTK4 applications

GTK4 apps built with libadwaita (such as `gnome-calculator` and `gnome-control-center`) overlay their own Adwaita stylesheet on top of the GTK theme, so a theme installed under `/usr/share/themes` alone may only partially apply. Link your active theme's GTK4 stylesheet into `~/.config/gtk-4.0` as a user stylesheet to override it:

```sh
./scripts/link-libadwaita.sh                    # use the active theme from gsettings
./scripts/link-libadwaita.sh Win10-24-Blue-Grey # or specify a theme explicitly
```

Restart the GTK4 application after linking. If you installed with `./install.sh` rather than a package, `./install.sh -l` also creates these links (for the `Win10-Light` base variant).

On GNOME, GTK4 themes follow `org.gnome.desktop.interface color-scheme` (`prefer-dark` for dark mode); on Cinnamon, the chosen light/dark theme variant determines the GTK4 appearance. Keep `org.cinnamon.desktop.interface gtk-theme` in sync with `org.gnome.desktop.interface gtk-theme` so GTK4 apps pick up the right variant.

## Uninstallation

Use the command matching how you installed:

| Installation method | Uninstall command |
| --- | --- |
| `sudo ./install.sh` (system-wide) | `sudo ./install.sh -u` |
| `./install.sh` (current user) | `./install.sh -u` |
| deb package | `sudo dpkg -r win10-gtk-theme` (or `sudo apt remove win10-gtk-theme`) |
| RPM package | `sudo rpm -e win10-gtk-theme` (or `sudo dnf remove win10-gtk-theme` / `sudo zypper remove win10-gtk-theme`) |
| Arch package | `sudo pacman -R win10-gtk-theme` |

If you used custom `install.sh` options (`-d`, `-n`, `-t`, `-c`, `-s`), pass the same options together with `-u` so the matching directories are removed. `install.sh -u` also cleans up the libadwaita links under `~/.config/gtk-4.0`; for package installs, remove just the links with `./scripts/link-libadwaita.sh -u`. RPM and Arch packages remove their installed theme files automatically on uninstall.

## Screenshots

### Light · Classic Blue

Square-cornered accented titlebar, with Nemo's menu bar, path bar and status bar kept clean white; sidebar accent line and zoom slider follow the theme color.

![Light Nemo](preview-01.jpg)

The Start Menu uses a semi-transparent white background; the selected item and search bar focus border take the current accent color, with selected text automatically inverted. The lock, log out and shut down buttons at the bottom-left are circular, with a red shut down button.

![Light Start Menu](preview-02.jpg)

### Dark · Red

Dark windows also support square-cornered accented titlebars, with the toolbar kept dark grey and the accent color synced to your choice.

![Dark Nemo](preview-03.jpg)

The dark Start Menu uses the inactive window color as its background, with the selected item in the current accent color and automatically inverted text, paired with circular power buttons and a red shut down button.

![Dark Start Menu](preview-04.jpg)

## Features

- **Win10 square windows**: square-cornered titlebars and window buttons, no rounded corners.
- **Customizable titlebar color**: 35 Windows accent colors, with matching path underlines, sidebar accent lines and sliders.
- **Clean Nemo toolbar**: only the titlebar is tinted; the menu bar, path bar and status bar keep the theme's base color — white in light mode, dark grey in dark mode.
- **Matching Start Menu**: both light and dark Start Menus follow the accent color, with fully adapted selection, description text, search box and circular power buttons.
- **Synced theme previews**: the thumbnails in the theme chooser are drawn in the corresponding accent color, so what you see is what you get.

## Tested Environment

This theme has **only been tested on Cinnamon 6.8.7**. It has not been verified on other desktop environments or Cinnamon versions; please understand any differences as environment-specific.

## Credits & Attribution

This theme is a modified version based on [yeyushengfan258/Win11-gtk-theme](https://github.com/yeyushengfan258/Win11-gtk-theme). Sincere thanks to the original author **yeyushengfan258** — the well-maintained original work provided a solid foundation for this project.

Thanks also to the open-source community and everyone who has provided feedback and suggestions, helping refine the details over time. If you find any issues or have ideas for improvement, please feel free to open an issue or contribute code to make the theme even better.
