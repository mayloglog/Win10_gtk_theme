# Win10 theme (基于 Win11-gtk-theme 微调)

在 [Win11-gtk-theme](https://github.com/mayloglog/Win11-gtk-theme) 基础上改为 Windows 10 风格：

- **直角标题栏**：取消窗口/标题栏圆角（`$window-radius` / `$corner-radius` 归零），Metacity 窗口边框圆角归零，标题按钮改为方形；如需圆角仍可使用 `--tweaks round`。
- **标题栏染色**：标题栏（GTK3/GTK4 CSD 与 Cinnamon/Muffin SSD 窗口）统一使用可选 Windows 强调色，文字颜色按亮度自动适配黑白。
- **独立主题名**：默认安装名 `Win10`（`Win10`、`Win10-Light`、`Win10-Dark` 及 `-compact` 变体），不会与本机已安装的 `Win11*` 冲突。

### 选择 Windows 标题栏颜色

提供与 Windows 设置一致的 7×5 共 35 种强调色：

```sh
# 图形化选色器（推荐）
./set-titlebar-color.sh --gui

# 命令行选色：序号 1-35 / #RRGGBB / 中文名 / 英文关键字
./set-titlebar-color.sh --list
./set-titlebar-color.sh 蓝          # 或 14 / #0078D7 / blue
./set-titlebar-color.sh "#E81123"
./set-titlebar-color.sh default     # 恢复原版未染色标题栏
```

选色后会重新编译 CSS、更新 `~/.themes/Win10*` 下的主题，并自动重载 GTK 与 Cinnamon 窗口管理器；无需重启会话。
编译依赖 `sassc` 或 Python `libsass`（本环境已安装 `libsass`）。

> Cinnamon 用户请把「窗口边框」主题也设为对应的 `Win10*`，以获得 SSD 窗口的染色标题栏。

### Donate

If you like my project, you can buy me a coffee:

<span class="paypal"><a href="https://www.paypal.me/yeyushengfan258" title="Donate to this project using Paypal"><img src="https://www.paypalobjects.com/webstatic/mktg/Logo/pp-logo-100px.png" alt="PayPal donate button" /></a></span>


#### Blur version requirement

- [Blur My Shell](https://github.com/aunetx/blur-my-shell)

## Requirements

- GTK `>=3.20`
- `gnome-themes-extra` (or `gnome-themes-standard`)
- Murrine engine — The package name depends on the distro.
  - `gtk-engine-murrine` on Arch Linux
  - `gtk-murrine-engine` on Fedora
  - `gtk2-engine-murrine` on openSUSE
  - `gtk2-engines-murrine` on Debian, Ubuntu, etc.
- `sassc` — build dependency

## Installation

### Manual Installation

Run the following commands in the terminal:

```sh
./install.sh
```

> Tip: `./install.sh` allows the following options:

```
-d, --dest DIR          Specify destination directory (Default: /usr/share/themes)

-n, --name NAME         Specify theme name (Default: Win11)

-t, --theme VARIANT     Specify theme color variant(s) [default|purple|pink|red|orange|yellow|green|grey|teal|all] (Default: blue)

-c, --color VARIANT     Specify color variant(s) [standard|light|dark] (Default: All variants)

-s, --size VARIANT      Specify size variant [standard|compact] (Default: All variants)

-i, --icon VARIANT      Specify icon variant(s) for shell panel
                        [default|apple|simple|gnome|ubuntu|arch|manjaro|fedora|debian|void|opensuse|popos|mxlinux|zorin|endeavouros|tux|nixos]
                        (Default: Windows icon)

-l, --libadwaita        Install link to gtk4 config for theming libadwaita

-u, --uninstall         Uninstall themes or link for libadwaita

--tweaks                Specify versions for tweaks [solid|float|round|blur|noborder|square]
                        solid:    no transparency version
                        float:    floating panel
                        round:    rounded windows
                        blur:     blur version for 'Blur-Me'
                        noborder: windows and menu with no border
                        square:   square windows button

-h, --help              Show help
```

> For more information, run: `./install.sh --help`


### Flatpak Installation

Automatically install your host GTK+ theme as a Flatpak.

- [pakitheme](https://github.com/refi64/pakitheme)

## Preview:
![preview-01](preview-01.jpg?raw=true)
![preview-02](preview-02.jpg?raw=true)
![preview-03](preview-03.jpg?raw=true)
![preview-04](preview-04.jpg?raw=true)



