# Win10-gtk-theme

[English](README.md) | 简体中文

一款 Windows 10 风格的朴素桌面主题，提供经典的直角窗口、原版Windows10的标题栏颜色，以及配套的亮色 / 暗色开始菜单。

在「系统设置 → 主题」中即可按颜色直接挑选，共 35 种 Windows 强调色 × 亮/暗两套，合计 70 套配色，无需额外配置。

## 安装

### 方式一：一键安装到系统（推荐，适合定制 ISO / 多用户）

```sh
sudo ./install.sh
```

以管理员权限运行即可一次装好 6 个基础主题 + 35 种强调色 × 亮 / 暗共 70 套配色（合计 76 套）到 `/usr/share/themes`，全系统共享，之后新建的用户也能直接在主题设置里选用。需要 `python3` 以及 `sassc` 或 `python3-sass` 来编译配色 CSS（Ubuntu/Debian 可执行 `sudo apt install sassc python3-sass`）。

### 方式二：仅安装到当前用户（无需管理员权限）

```sh
./install.sh
```

普通用户运行时会装到 `~/.themes`，同样包含全部 76 套主题。

### 方式三：生成安装包

deb / RPM / Arch 三种平台的预编译安装包已上传至 [Releases](https://github.com/mayloglog/Win10_gtk_theme/releases)，可直接下载对应平台的包安装，主题都会安装到 `/usr/share/themes`。

RPM 包已使用 GPG 签名，公钥为 [RPM-GPG-KEY-win10-gtk-theme](RPM-GPG-KEY-win10-gtk-theme)（指纹 `F350 EB57 09FC 1FBF FA0F E352 6356 A641 C833 9976`）。Fedora 等默认校验签名的发行版请先导入公钥：

```sh
sudo rpm --import RPM-GPG-KEY-win10-gtk-theme
```

再按发行版安装：

```sh
# Debian / Ubuntu
sudo dpkg -i win10-gtk-theme_1.0.1_all.deb
# RPM 系（Fedora / RHEL / openSUSE），dnf 会自动安装 zstd 依赖并校验签名
sudo dnf install ./win10-gtk-theme-1.0.1-1.noarch.rpm
# Arch 系
sudo pacman -U win10-gtk-theme-1.0.1-1-any.pkg.tar.zst
```

如需从源码自行生成安装包，在项目根目录执行：

```sh
./scripts/build-deb.sh 1.0.1 # 生成 deb 包（输出到 dist/）
./scripts/build-rpm.sh       # 生成 RPM 包（输出到 dist/，缺少 sassc / zstd / rpmbuild 时会自动安装）
./scripts/build-arch.sh      # 生成 Arch 包（输出到 dist/，缺少 sassc / zstd 时会自动安装）
```

### 启用主题

打开 **系统设置 → 主题**：

- **应用程序**：点选任意 `Win10-XX-颜色` 即可按颜色切换标题栏与整体外观。
- **桌面（Cinnamon 主题）**：选择同名的 `Win10-XX-颜色`，开始菜单选中色才会与标题栏一致。
- **窗口边框（WM 主题）**：设为任意 `Win10*`，让所有窗口标题栏都跟随主题色。

### libadwaita / GTK4 应用

基于 libadwaita 的 GTK4 应用（如 `gnome-calculator`、`gnome-control-center`）会在 GTK 主题之上额外叠加自带的 Adwaita 样式，因此仅把主题装到 `/usr/share/themes` 时可能只部分生效。把当前主题的 GTK4 样式链接到 `~/.config/gtk-4.0` 作为用户样式即可覆盖：

```sh
./scripts/link-libadwaita.sh                    # 自动读取当前 gsettings 主题
./scripts/link-libadwaita.sh Win10-24-Blue-Grey # 也可显式指定主题名
```

链接后请重启对应的 GTK4 应用。若是通过 `./install.sh` 安装的，`./install.sh -l` 也会创建这些链接（固定链接到 `Win10-Light` 基础变体）。

在 GNOME 下，GTK4 主题跟随 `org.gnome.desktop.interface color-scheme` 切换明暗（暗色为 `prefer-dark`）；在 Cinnamon 下，则由所选主题的亮 / 暗变体决定 GTK4 外观。请保持 `org.cinnamon.desktop.interface gtk-theme` 与 `org.gnome.desktop.interface gtk-theme` 一致，以便 GTK4 应用选对主题。

## 卸载

按安装方式选择对应命令：

| 安装方式 | 卸载命令 |
| --- | --- |
| `sudo ./install.sh`（系统级） | `sudo ./install.sh -u` |
| `./install.sh`（当前用户） | `./install.sh -u` |
| deb 包 | `sudo dpkg -r win10-gtk-theme`（或 `sudo apt remove win10-gtk-theme`） |
| RPM 包 | `sudo rpm -e win10-gtk-theme`（或 `sudo dnf remove win10-gtk-theme` / `sudo zypper remove win10-gtk-theme`） |
| Arch 包 | `sudo pacman -R win10-gtk-theme` |

若安装 `install.sh` 时使用了自定义参数（`-d`、`-n`、`-t`、`-c`、`-s`），卸载时请带上相同参数，以便准确删除对应目录。`install.sh -u` 同时会清理 `~/.config/gtk-4.0` 下的 libadwaita 链接；通过安装包安装的用户可执行 `./scripts/link-libadwaita.sh -u` 单独移除链接。RPM 与 Arch 包在卸载时会自动清除已安装的主题文件。

## 效果展示

### 亮色 · 经典蓝

直角染色标题栏，Nemo 的菜单栏、路径栏与状态栏保持纯净白色，侧边栏强调线与缩放滑块随主题色变化。

![亮色 Nemo 效果](preview-01.jpg)

开始菜单采用半透明白底，选中项与搜索框聚焦边框为当前主题色，选中项文字自动反色；左下角锁定、注销、关机为圆形按钮，关机为红色。

![亮色开始菜单效果](preview-02.jpg)

### 暗色 · 正红

暗色窗口同样支持直角染色标题栏，功能栏保持深灰，强调色随所选颜色同步。

![暗色 Nemo 效果](preview-03.jpg)

暗色开始菜单以不活动窗口色为底，选中项为当前主题色，文字自动反色，搭配圆形电源按钮与红色关机按钮。

![暗色开始菜单效果](preview-04.jpg)

## 主要特点

- **Win10 直角窗口**：标题栏与窗口按钮为方形直角，告别圆角。
- **标题栏随心染色**：提供 35 种 Windows 强调色，标题栏、路径下划线、侧边栏强调线、滑块等细节同步匹配。
- **纯净的 Nemo 功能栏**：仅标题栏染色，菜单栏、路径栏与状态栏保持主题底色；亮色为白、暗色为深灰。
- **配套开始菜单**：亮 / 暗开始菜单均随主题色联动，选中项、说明文字、搜索框与圆形电源按钮完整适配。
- **主题预览图同步**：主题选择器中的缩略图也按对应强调色绘制，所见即所得。

## 测试环境

本主题**仅在 Cinnamon 6.8.7 桌面环境中测试过**，其他桌面环境或 Cinnamon 版本未做适配验证，如有差异请理解为环境区别。

## 致谢与来源

本主题基于 [yeyushengfan258/Win11-gtk-theme](https://github.com/yeyushengfan258/Win11-gtk-theme) 微调而来，在此向原作者 **yeyushengfan258** 致以诚挚感谢——正是其用心维护的原作为本项目提供了扎实的基础。

同时感谢开源社区与各位使用者的反馈和建议，让主题在细节上不断完善。若你发现任何问题或有改进想法，欢迎提出 issue 或贡献代码，共同把主题做得更好。
