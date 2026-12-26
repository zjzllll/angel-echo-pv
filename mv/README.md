> 公开版请先看[仓库说明](../README.md)和[实际发布的素材清单](assets/CREDITS.md)。**开箱即可看全片无声预览**：[`previews/Reliquary.mp4`](../previews/Reliquary.mp4)（已替换早期 20 秒节选）；交互查看器 `storyboard/storyboard_viewer.html` 内嵌播放器并可按镜头跳转。

# Silentroom — Angel Echo · 全曲 MV 工程《残光圣物匣 / Reliquary of Residual Light》

本工程为 Silentroom 纯器乐电音 **Angel Echo**（全长 4:59.19，95 BPM / 190 双时值演绎，D♭ 小调）制作的非官方全曲离线渲染 MV。
视觉与剪辑语法学习 HeDokiDoki 同人版本（`angel/video_Angel Echo_0.mp4`）的**伪纪录片证据链、宽银幕中心构图、微闪字与几何印记退远**手法，但所有画面内容、符号徽记（原创 `Æ·0` 双椭圆相位环）、文字文案与素材均为独立原创或公共领域/CC 授权。

## 1. 成片规格
- 画幅：**1920×816（约 40:17，与参考片 1280×544 同比例）**
- 帧率：**24 fps**（严格跟随参考片 24fps 帧网格；全片 7180 帧 = 299.1667s，末尾对齐原曲 295.0s 起的数字静音）
- 内部合成：1280×544（字体/徽记/网屏半调最佳物理尺寸），FFmpeg Lanczos + 轻度 unsharp 超采样至 1920×816
- 编码：H.264 `libx264` CRF 14–16，yuv420p，音轨原曲 MP3 转 AAC 320 kbps 48 kHz

## 2. 音乐分析与卡点依据
- 文件：`analysis/`（`music_structure.json`、`curves_24fps.npz`、`pcm_rms_24fps.npz`）与 `ref_study/`（参考片逐帧切点、接触表）。
- 关键结论：
  - 参考片 139s 内 293 个切点，中位镜长 7 帧（0.29s），38.2% 为 1–4 帧微闪；80.5% 切点落在 16 分网格（78.95ms）±30ms 内。
  - 参考片 139s 内完整 28 帧 `C H A P T E R` 黑卡仅 1 次（track 39.28–40.45s，恰好卡在 39.92s 真实气口上）；121.78s 大间奏后有 121 帧（5.04s）低亮度长停镜。
  - 用 PCM 重解码核实精确瞬态：0–0.44s 数字静音，0.464s 第一声；第一主重拍在 **20.667s**（frame 496，PCM -18→-4 dBFS）；40.875s（frame 981）气口后大爆发；121.083–121.167s 低音圣窟下潜；240.458s 白垩崩塌；243.333s 余灰风暴重拍；285.3s 起混响尾声；**295.00s 起至结尾为纯数字静音**。
  - 全曲只设 **5 张 28 帧 `CHAPTER` 卡**（罗马数字 I–V，对应 5 个大乐章组），均铺在真实鼓组抽空/衰减气口内；其余色彩小章边界用 3–5 帧黑呼吸与极小罗马数字字卡切分，避免黑卡打断高潮。

## 3. 视觉体系与原创 Design Token
见 `design/design_tokens.json` 与 `design/DESIGN_SYSTEM.md`。
- 世界观：一座收藏“声音离去后残留在物质里微光”的地下自然史/光学圣物匣档案馆。
- 色板：`void_ink #050607`（大面积负空间）、`bone #D8D2C4`（骨白字与刻线，禁纯白泛滥）、`verdigris #4E7C7A`、`amber_ember #C67B3C`、`ochre_rust #8B432B`、稀有点缀 `cobalt_oxide #2447B8`、`spore_sage #7E9478`、`bruise_violet #574A78`。
- 构图 Token：`full_bleed_center`、`inner_window`、`triptych`、`specimen_sheet`（2×2/3×2 不同源标本格）、`circular_optic`、`negative_strip`、`deep_field_trace`。
- 运镜曲线按音乐角色区分：`linear`（显微扫描/走廊横移）、`ease_in`（吸入性推进，落在切点前）、`ease_out`（重拍落地回稳）、`ease_in_out`（圣物慢环绕/长停镜）、`exp`（尺度揭示拉远）、`stepped`（物镜转盘档位跳变）。

## 4. 素材与技术管线
所有画面源在引擎内统一为 `source_kind`：
1. **`moss`（108 张原创底片）**：本地 ComfyUI MOSS-Image（`moss_image_sft_int8_convrot` + `qwen3.5_9b_int8` CLIP + `flux2-vae`，20 步 `er_sde`，CFG 2.5，1344×560），按 13 个色彩章逐一撰写独立意象提示词，批量脚本 `tools/run_moss_batch.py`（支持断点续跑）。
2. **`archive`（约 114 张公共领域图像）**：Wikimedia Commons 分类目录接口下载的 Ernst Haeckel《Kunstformen der Natur》原版石版画、放射虫/硅藻显微摄影、古星图/星盘等。来源、作者、许可 URL 记录在 `assets/archive_stills/manifest.json`。人工筛片剔除了游客照/白页/低质图（`render_engine.py` 内黑名单）。在片中通过铜版雕刻线（`engrave`）、银盐（`silver`）与负片（`negative`）制版融入暗场。
3. **`footage`（人工逐页筛净的 CC/公共领域实拍）**：黑底水母、海月水母、菌菇菌褶微距、摆锤、古铜天文望远镜、椋鸟群舞、极光等。下载与转码脚本 `tools/fetch_motion_parallel.py`，逐帧内存映射 `.npy` 支持任意帧随机访问；黑名单 `assets/motion_blacklist.json` 剔除了主持人、卡通动画、实验器材人手、包装袋、屋顶路灯、路牌等破坏沉浸感的片段。NASA 素材因含新闻播报与 3D 卡通示意图在终版中完全未采用。支持 Ch XI“逆向生长”倒放（`src_speed < 0`）。
4. **`glsl`（12 物理/化学模拟世界 × 2 变体）**：ModernGL 在 RTX 4060 上离线渲染（`tools/render_glsl_worlds.py` + `glsl/worlds.frag` + `glsl/gs_sim.frag`）：薄膜干涉、纹影热对流、铁磁流体 Rosensweig 峰、水池焦散、晶体双折射、Chladni 砂纹、相干条纹、透镜星场、Marangoni 对流、Gray-Scott 反应扩散、等高线玻璃、Airy 衍射。非霓虹万花筒，而是光学暗房现象。
5. **`three`（24 个独立 Three.js 3D 场景）**：`web/scenes.html` + `tools/render_three_worlds.py`（无头 GPU Chrome WebGL2 逐帧截图，1600×680）。含黄铜星仪、哥特骨肋长廊、针群鸟流、斐波那契棱晶螺旋、虫翼静脉网格、声谐圣蛹、玄武岩光束、Droste 门户、摆锤波阵列、标本卡风暴、菌丝隧道、遗物轨道环、烟晶洞、钟楼齿轮、三维 Chladni 跳砂、莫比乌斯链、倒悬管风琴曼陀罗、线框绽放、黑曜石液态波、标本抽屉墙、陨石碎片雨、门格尔废墟、日冕磁力环、碎镜之翼。材质使用 `RoomEnvironment` 预滤波环境反射与 UnrealBloom 后处理。
6. **`blender`（8 个 Blender 5.3 Eevee 英雄场景）**：`blender/hero_scenes.py` + `tools/run_blender_heroes.py`（玻璃钟罩虫翼、黑曜石水面三环、64 载玻片幕帘、碎瓷拼合光孔、黄铜摆锤圣堂、陨石星仪、铁磁流体尖塔、鹦鹉螺隔室螺旋）。
7. **`carcass` 与 P 帧反馈（真 Datamosh）**：
   - `tools/build_carcass_ifdrop.py`：先正常编码 MPEG-2 序列，物理解析 NAL/起始码并**删除第 2 个以后的全部 I 帧**，再让解码器解码，得到真正的跨 GOP 宏块残影与运动矢量涂抹（非后期贴图特效）。
   - `tools/datamosh_engine.py` 内 `PFrameMosh`：16×16 刚性宏块平流 + 旋涡/缩放运动场 + 粗量化残差 + 当前帧轮廓边缘注入（防止越融越黑）+ 随机 Intra 刷新块；支持跨镜头 `mosh_reset=False` 连续涂抹及切后 6 帧尾迹衰减。

## 5. 创意故障 Token（严格禁用粗暴 RGB 分离与横条撕裂）
见 `design_tokens.json` 的 `glitch_tokens.forbidden` / `allowed`：
- `codec_carcass` / `pframe_mosh`（真删 I 帧层与宏块反馈链）
- `bayer_lattice`（Bayer 有序抖动侵蚀为铜绿/钴蓝/琥珀点阵）
- `spot_screen`（15°/45° 等网屏角度的圆点胶印墨网，仅在高光与几何蒙版内显影）
- `droste`（上一镜头残帧透视递归嵌套）
- `field_parity`（奇偶场时间错位，2 帧前奇数行编织）
- `solarize_bleach`（银盐 S 曲线中途曝光反相）
- `lissajous`（从当前帧立体声 L/R 相位实时采样的李萨如细线，非 HUD 贴图）
- 文字 Token：`Æ·0` 双椭圆相位环徽记、`CHAPTER` 超宽字距黑卡、`tiny_center`、`oversize_crop`（中文自动切宋体）、`cutout_patch`（纸片拼贴字）、`margin_note`（画面角落小注释）。

## 6. 多样性与防重复账本（`tools/plan_full_storyboard.py`）
- **家族级去重**：按母源家族（同一原片的多个时间窗、同一 GLSL 世界不同变体）做秒级与镜头数双冷却；相邻 3 镜家族绝不重复；同族冷却不满足时宁可放宽意象冷却也不硬塞重复家族。
- **标本格子独立冷却账本**：`specimen_sheet` 的小格子图另算 50–80s 冷却，既不造成格内重复，也不白白烧掉主镜头寿命额度。
- **使用配额**：MOSS 全屏主镜头全片 ≤2 次且间隔 ≥75s（第二次强制不同构图/调色）；档案图 ≤3 次且间隔 ≥35s；并叠加**意象母题冷却**（同类日蚀/水母/虫翼不密集连出）。
- **文本账本**：短诗句与中文句全片仅 1 次；单词全片 ≤3 次且间隔 ≥45s；同一 `(文字, 字体模式)` 组合永不重复。
- **关键宏观弧线**：
  - 20.667s 第一真重拍 `Æ·0` 徽记 900px 落地 → 随后约 10 秒内背景持续换证据而徽记宽度递减至 ~318px → 8 帧纯黑收束；
  - 121.0s 低音圣窟 4.5 秒低照度单镜慢退长停镜（对应参考片 121 帧长停）；
  - Ch XI 逆向生长与 Droste 记忆递归；
  - Ch XII 白垩极昼渐亮（曝光与亮度上限逐镜抬升）→ 帧 5768–5771 三帧纯骨白闪 → 240.458s 崩塌暗碎片与黑呼吸 → 243.333s 崩黑风暴；
  - Coda 混响长退 + 双行极小署名 + 收缩圆窗曝光淡出 → **295.0s 起纯黑对齐原曲数字静音**。

## 7. 公开仓库直接重渲（开箱即用，已补齐运动素材 MP4 缓存）

本仓库已收录发布版 852 个镜头所需的全部素材：
- 108 张原创 MOSS 底片（`assets/moss/`）、119 张公共领域档案图（`assets/archive_stills/`）；
- **全部运动源的 MP4 帧缓存**（`assets/*/clips/*.mp4`）：24 个 GLSL 物理光学世界、24 个 Three.js 场景、8 个 Blender 英雄场景、37 段 CC/公共领域实拍窗口（含 `extra_sources` 标本格用到的全部 ID）、10 条真删 I 帧 Datamosh 序列。各 `manifest.json` 已通过 `video_path` 指向它们，引擎在没有 `.npy` 时会自动从 MP4 解码（带每进程 2 条的 LRU 内存上限）；若你本地重新生成了同名 `.npy`，引擎优先使用无损内存映射。

在**仓库根目录**执行（Python 3.12，依赖 `numpy opencv-python pillow librosa imageio-ffmpeg av scipy`）：

```bash
# 直接按已发布的 852 镜分镜表并行渲染并合成（推荐；跳过重新规划与 dry-run，保留终版剪辑）
py -3.12 mv/tools/run_full_render_parallel.py --workers 3 --only-render

# 可选：把渲染后的无声母版压缩为便于观看/分享的无声预览
py -3.12 mv/tools/build_silent_preview.py mv/out/Silentroom_Angel_Echo_MV_ReliquaryOfResidualLight_1920x816.mp4 preview.mp4
```

### 关于原曲音频与李萨如示波线
- 为遵守音乐版权、控制仓库体积，仓库**不分发原曲 MP3 与带声母版**。未提供 MP3 时，`--only-render` 会自动输出无声母版并通过无声版 QC（跳过音轨互相关检查），不会报错中断。
- 若你合法拥有《Silentroom — Angel Echo》原曲，想还原成片中的立体声相位李萨如线与 AAC 320k 原声混流：设置环境变量 `ANGEL_ECHO_AUDIO` 指向你的 MP3（或把 `Silentroom - Angel Echo.mp3` 放到仓库根目录，即 `mv/` 的上一级），再运行上述命令即可。音画对齐网格已内置于 `shots_full.json` 与 `analysis/` 曲线中。
- 不要用普通模式覆盖分镜表：`run_full_render_parallel.py` 不加 `--only-render` 时会重新调用 `plan_full_storyboard.py` 重新生成剪辑并覆盖 `shots_full.json`；同理 `--dry-run` 会重新生成分镜查看器 HTML（会覆盖内嵌播放器的定制版）。请备份后再运行。如需恢复发布版分镜与定制查看器，从 git 重新检出对应文件即可。

### 如需从零重新生成原创三维/着色器素材（可选，非必需）
```bash
# Three.js 24 场景（需要 Playwright，Chrome 路径用环境变量 CHROME_EXE 指定；先生成 .npy）
python mv/tools/render_three_worlds.py --seconds 6.0
# Blender 8 英雄场景（BLENDER_EXE 指定 blender 可执行文件路径）
py -3.12 mv/tools/run_blender_heroes.py
# GLSL 24 变体（ModernGL）
py -3.12 mv/tools/render_glsl_worlds.py
```
注意：直接重跑 `render_full_mv.py --dry-run` 或重新规划分镜前，请备份已发布的 `storyboard/` 文件。

## 8. 公开版已收录交付物
- 全曲无声预览（1920×816 母版降采样至 1280×544，精确 7180 帧，24fps，无音轨）：[`../previews/Reliquary.mp4`](../previews/Reliquary.mp4)
- 分镜交互查看器（全部 **852** 张真实镜头缩略图、内嵌预览视频同步跳转/高亮、按乐章/构图/文字过滤）：`storyboard/storyboard_viewer.html`
- 发布版分镜数据与文档：`storyboard/shots_full.json`、`storyboard/STORYBOARD.md`
- 终片全帧解码质检报告与总览图：`docs/qc/final_qc_report.json`、`docs/qc/final_qc_overview_sheet.jpg`、`docs/qc/master_overview_p1~4.jpg`
- 本地带声母版（不随仓库分发，可自行用第 7 节方法渲染并混音得到）：`out/Silentroom_Angel_Echo_MV_ReliquaryOfResidualLight_1920x816.mp4`（CRF 14，约 1.31 GB）
