# BrainDict

读文献时，把一段文字、脑区名或坐标粘进来，直接在 3D 大脑和切片上看到位置。
核心是一份**术语词典**：解剖学名称 / 缩写 → 图谱分区组合或坐标球，每个定义都能给出 mask。

在线使用：<https://yhjiao96.github.io/BrainDict/>（可以用 `?q=left%20DLPFC` 直接带上要查的文字）

## 本地使用

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs   # 打开 http://localhost:8765
```

改词典或导出 mask 时才需要 Python（numpy、nibabel、scipy）：

```bash
python3 scripts/braindict.py fetch     # 下载模板和图谱到 data/raw/（约 13 MB，不入库）
python3 scripts/braindict.py build     # 重新生成 docs/data/dictionary.json
python3 scripts/braindict.py export "DLPFC" --hemi L   # 每个定义导出一个 NIfTI mask 到 masks/
```

## 数据与许可

仓库里**不含任何图谱或模板数据**。网页打开时由浏览器直接从官方源读取：模板和 Harvard-Oxford 来自
TemplateFlow，Schaefer 2018 来自 CBIG 仓库；标签投影到表面、皮层下结构的 3D 网格都在浏览器里现算。
文字解析也在本地完成，粘贴的内容不会上传。`docs/vendor/niivue.js` 是 NiiVue 0.69.0（BSD-2-Clause）。
这些数据源不可用时网页会无法加载。

## 统一空间

| 用途 | 标准 |
|---|---|
| 体积、坐标、皮层下 | MNI152NLin6Asym，1 mm |
| 皮层表面 | fs_LR 32k 中厚表面 |

## 词典结构

- **图谱分区层**（自动生成）：每个图谱的每个分区，带半球、质心、体积、表面顶点数。
- **术语层**（[terms.toml](terms.toml)，人工维护）：一个术语可以有多个并列定义，每个定义标明类型：
  - `exact` 图谱分区就是该术语
  - `approx` 近似范围，附说明
  - `sphere` 文献坐标球，附出处

图谱自带的名称会自动成为术语。加新术语只需要在 `terms.toml` 里加一段，然后重新 `build`；
正则匹配不到分区时 build 会报错。

## 已收录

| 图谱 | 体积 | 表面 |
|---|---|---|
| Harvard-Oxford 皮层（分左右，maxprob 25%） | 原生 | 由体积投影（最近的有标签体素，≤ 3 mm） |
| Harvard-Oxford 皮层下（maxprob 25%） | 原生 | 不适用；3D 里显示为独立网格 |
| Schaefer 2018（400 分区，7 网络） | TemplateFlow 的 MNI 版本 | 原生 fs_LR 32k（CBIG） |

## 已知问题

- Fox et al. 2012 的坐标已对照原文 Table 1（PMC4120275）；DLPFC 坐标球的 10 mm 半径是本项目为显示设定的，不是原文的 ROI 大小。
- Talairach → MNI 用 Lancaster 2007 的 icbm_other2tal 矩阵求逆，矩阵已对照 brainmap.org 的脚本；换算本身有几毫米误差。
- TemplateFlow 的 Harvard-Oxford 名称表缺 44 个带逗号 / 括号的名称，脚本里按 FSL 顺序补全，
  并用表里现有的 52 个名称逐条核对过顺序。
- Schaefer 的体积版和表面版来自不同来源，命名版本不同（编号一致），统一用 CBIG 当前命名。
  把表面顶点直接采样到体积版，标签一致率约 81%。
- 坐标识别会把形如 `n = 24, 12, 3` 的数字误认成坐标；缩写（如 SN）也可能有歧义。
