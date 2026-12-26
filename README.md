# Angel Echo · PV 工程集

三套围绕 Silentroom《Angel Echo》制作的非官方视觉工程。仓库包含剪辑表、可编辑工程、程序化场景、图像素材和无声预览。

**观看提示**　部分段落含高对比度快速闪切。所有预览均已移除音轨。下载整个仓库后，可用浏览器打开场记页，按镜头跳转。

| 版本 | 无声预览 | 工程入口 |
| --- | --- | --- |
| Angel Echo | [全片](previews/Angel%20Echo.mp4) · [场记](场记.html) | [制作说明](production/README.md) · [剪辑表](production/shots.csv) |
| Angel Echo II | [全片](previews/Angel%20Echo%20II.mp4) · [场记](场记%20II.html) | [AE 工程](EchoII/Echo_II.aep) · [Blender 场景和脚本](EchoII/README.md) |
| 残光圣物匣 | [第 121 至 141 秒节选](previews/Reliquary.mp4) | [制作说明](mv/README.md) · [852 镜分镜表](mv/storyboard/STORYBOARD.md) · [交互查看器](mv/storyboard/storyboard_viewer.html) |

[![Angel Echo II 封面](Angel%20Echo%20II.jpg)](previews/Angel%20Echo%20II.mp4)

## 打开和重建

1. 下载或克隆整个仓库，保留目录结构。GitHub 网页显示 HTML 源码，下载后在浏览器里打开即可使用交互功能。
2. 第一版的静帧、着色器与剪辑脚本在 `production/`。第二版同样依赖此目录。保留的 `env.npy` 是渲染用的五路动态特征。
3. 第二版使用 Blender 5.3 和 After Effects 25.3。先按 [EchoII 工程说明](EchoII/README.md) 重建三维帧和 `Clean.mov`。打开工程后重新链接本地文件。也可用 `composite.jsx` 在空白工程中重建合成。发布副本的主机名和绝对路径已替换。
4. 第三套工程包含 Three.js、GLSL、Blender 和图像生成任务清单。请在仓库根目录运行 `mv/tools/` 下的脚本。Three.js 依赖在 `mv/web/` 下执行 `npm ci` 安装。可通过 `BLENDER_EXE` 和 `CHROME_EXE` 设置可执行文件位置。运行全片渲染前需重建帧缓存，补齐未收录的素材或替换相应镜头。

原始制作记录中提到的本地依赖、参考片、音频、带声成片、缓存、模型权重和字体文件不随仓库分发。实际配乐请自行取得授权。场记页已指向仓库内的无声预览。重建前请备份手动修改过的分镜表及工程，制作脚本可能覆盖同名输出。

## 素材与署名

- [发布素材清单](mv/assets/CREDITS.md) 逐项列出 119 张档案图及其缩略图、41 段无声视频的来源、作者和许可。文件沿用各自的许可条件。
- [制作阶段的来源记录](mv/ATTRIBUTION.md) 包含候选素材。部分只保留元数据，未收录文件或缩略图。交互查看器保留全部镜头参数和 522 张原创场景缩略图。
- [设计规范](mv/design/DESIGN_SYSTEM.md) 与 [MOSS 提示词及参数](mv/comfy/moss_jobs.json) 可用于研究画面生成过程。原曲及第三方作品的权利归各自权利人所有。
