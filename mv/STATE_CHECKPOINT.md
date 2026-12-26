# Angel Echo 全曲 MV — 已完成交付（2026-12-24 22:01）

项目《残光圣物匣 / Reliquary of Residual Light》全曲 MV 已渲染、封装并通过全片质检，无需续跑。

## 最终交付文件
- 分享版（617.2 MB，CRF 20，播放流畅）：`out/Silentroom_Angel_Echo_MV_1920x816_Share.mp4`（本地带声文件，未入库；公开无声全片预览见仓库根目录 `previews/Reliquary.mp4`）
- 高画质母版（1311.3 MB，CRF 14）：`out/Silentroom_Angel_Echo_MV_ReliquaryOfResidualLight_1920x816.mp4`（本地母版，未入库；可用 `tools/run_full_render_parallel.py --only-render` 重新渲染生成）
- 两部均实测全帧解码 **7180 帧**、1920×816、24fps，音轨 AAC 320k。
- 音画同步：与原曲 MP3 互相关 **lag = 0.0 ms，相关系数 0.99978**。
- 全片平均亮度 **0.129**（参考片 0.151）；≥1 秒冻结段仅 295.0–299.17s 的数字静音纯黑；全片跳色扫描无粉红/荧光绿/高亮蓝偏离。
- 分镜查看器（852 镜，全部带真实渲染缩略图，与终版一致）：`storyboard/storyboard_viewer.html`
- 分镜表与统计：`storyboard/STORYBOARD.md`、`storyboard/storyboard_report.json`
- 规范与溯源：`design/DESIGN_SYSTEM.md`、`design/design_tokens.json`、`README.md`、`ATTRIBUTION.md`

## 资产使用规模
108/108 MOSS 底片、91 张去黑名单档案图、44 个筛净实拍片段、24 个 Three.js 场景、12×2 个 GLSL 世界、8 个 Blender 英雄场景、10 条真删 I 帧 Datamosh 序列，以及实时 P 帧宏块反馈引擎。参考片画面与音频未用于成片。
