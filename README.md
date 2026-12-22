# Win10 theme (基于 Win11-gtk-theme 微调)

在 [Win11-gtk-theme](https://github.com/mayloglog/Win11-gtk-theme) 基础上改为 Windows 10 风格：

- **直角标题栏**：取消窗口/标题栏圆角（`$window-radius` / `$corner-radius` 归零），Metacity 窗口边框圆角归零，标题按钮改为方形；如需圆角仍可使用 `--tweaks round`。
- **标题栏染色**：标题栏（GTK3/GTK4 CSD 与 Cinnamon/Muffin SSD 窗口）统一使用可选 Windows 强调色，文字颜色按亮度自动适配黑白；全局强调色（Nemo 路径下划线、缩放滑块、选中高亮等）同步匹配标题栏颜色。
- **Nemo 纯净功能栏**：仅标题栏染色，菜单栏、路径栏/工具栏与状态栏保持主题底色（亮色为白、暗色为深灰）；路径下划线、侧边栏强调线与缩放滑块圆点均跟随标题栏强调色。
- **Cinnamon 开始菜单**：暗色主题整块背景（含侧边栏）使用不活动窗口背景色（`$titlebar-backdrop`），亮色主题整块背景使用任务栏色（`$panel-solid`），均为 0.98 透明度（与 Win11-dark-compact 一致）；亮/暗选中项均为当前强调色。锁定/注销/关机按钮为圆形，关机按钮为 `#C01C28` 红色。底部搜索框同步适配，直角无圆角。
- **独立主题名**：默认安装名 `Win10`（`Win10`、`Win10-Light`、`Win10-Dark` 及 `-compact` 变体），不会与本机已安装的 `Win11*` 冲突。

### 选择 Windows 标题栏颜色（推荐：直接在系统主题框中选）

已按 Windows 设置中的 7×5 共 35 种强调色生成 **亮色与暗色各 35 个独立主题文件夹**（默认为英文名称，便于国际化）：
- 亮色：`Win10-01-Gold` … `Win10-35-Taupe`
- 暗色：`Win10-Dark-01-Gold` … `Win10-Dark-35-Taupe`

直接打开 **系统设置 → 主题 → 应用程序** 即可点选，无需运行任何脚本或重启：

```sh
# 重新生成/更新亮色与暗色共 70 个颜色主题（基础主题需先安装 ./install.sh -n Win10）
python3 scripts/generate-color-themes.py
# 可选：--light-only / --dark-only / --only 15 / --clean（归档旧目录后重建）
#       --lang en|zh|auto：切换主题文件夹显示语言（auto 按系统 LANG/LC_MESSAGES 判断）
python3 scripts/generate-color-themes.py --lang auto
```

> **关于名称翻译**：Cinnamon 的主题选择器直接使用文件夹名作为显示名（不读取 `index.theme` 的 `Name[zh_CN]` 本地化字段），因此无法随系统语言实时自动切换显示文字。默认使用 ASCII 英文名称以保证国际化兼容；如需中文名称，运行 `python3 scripts/generate-color-themes.py --lang zh`（会自动重命名文件夹并同步当前主题设置），切换回英文用 `--lang en`。`index.theme` 中也写入了 `Name[zh_CN]` 供支持本地化键的工具读取。

各颜色主题共享基础主题的资源文件（硬链接），仅 CSS / gtkrc / 预览缩略图不同，几乎不额外占用磁盘；每个文件夹都包含随颜色编译的 `cinnamon/cinnamon.css`，所以在「系统设置 → 主题 → 桌面（Cinnamon 主题）」里选同一个 `Win10-*` 名称，开始菜单的选中色就会与标题栏一致。主题选择器中的小预览图（Win10 直角强调色标题栏、开始菜单与圆形红色关机按钮等）会随对应主题色生成，由 `scripts/gen_thumbnail.py` 以纯标准库绘制，无需额外图像工具。

### 编译 .deb 安装包（供其他系统安装）

所有脚本集中在 `scripts/` 目录。用 `build-deb.sh` 可从源码一次性打包出包含全部 76 套主题（6 个基础变体 + 亮/暗 70 色）的 `.deb`：

```sh
./scripts/build-deb.sh 1.0          # 输出 win10-gtk-theme_1.0_all.deb 到仓库根目录
OUT=~/Downloads ./scripts/build-deb.sh 1.0   # 指定输出目录
# 在其他 Debian/Ubuntu 系统上：
sudo dpkg -i win10-gtk-theme_1.0_all.deb      # 主题安装到 /usr/share/themes
```

打包依赖 `dpkg-deb` 与 `sassc` 或 Python `libsass`。

> Cinnamon 请先把「窗口边框（WM 主题）」设为任意一个 `Win10*`（如 `Win10-15-Blue`），之后在「应用程序」中切换任意颜色主题，SSD 窗口标题栏也会自动跟随变色（Muffin 通过 `gtk:custom(wm_bg)` 读取当前 GTK 主题的颜色）。

### 其他选色方式

```sh
# 图形化选色器（含 35 色板与自定义颜色）
./scripts/set-titlebar-color.sh --gui

# 命令行选色：序号 1-35 / #RRGGBB / 中文名 / 英文关键字
./scripts/set-titlebar-color.sh --list
./scripts/set-titlebar-color.sh 蓝          # 或 15 / #0078D7 / blue
./scripts/set-titlebar-color.sh "#E81123"
./scripts/set-titlebar-color.sh default     # 恢复原版未染色标题栏
```

这会重新编译 CSS、更新 `~/.themes/Win10*` 基础主题并自动重载 GTK 与 Cinnamon 窗口管理器。编译依赖 `sassc` 或 Python `libsass`（本环境已安装 `libsass`）。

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



