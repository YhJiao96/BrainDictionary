# BrainDictionary

> **BrainDictionary — see where a brain region is while you read.** Paste a sentence from a paper, a region name or abbreviation (DLPFC, sgACC, BA46, 8Av) or an MNI/Talairach coordinate, and BrainDictionary shows it on a 3D brain and MNI slices, lists how different atlases define it, and draws the white-matter bundles connected to it. It runs entirely in the browser; nothing is installed or uploaded.
>
> **Try it: <https://yhjiao96.github.io/BrainDictionary/?lang=en>** · [English README](README.en.md)

中文 | [English](README.en.md)

**读文献时，随手看脑区在哪。**

读到 “left DLPFC”、“8Av 区” 或 (−38, 44, 26)，不确定具体在哪？把这句话、脑区名或坐标粘进 BrainDictionary，就能在 3D 大脑和 MNI 切片上看到位置。

👉 在线使用：<https://yhjiao96.github.io/BrainDictionary/>（可以用 `?q=left%20DLPFC` 直接带上要查的文字）

主站或图谱数据源打不开时，可以试镜像：<https://braindictionary-mirror.netlify.app/>（内容与主站相同，图谱数据经该站转发；更新可能比主站稍晚）。

- **识别文字里的脑区名、缩写和坐标**：DLPFC、sgACC、BA46、8Av 等 HCP-MMP 分区，MNI 或 Talairach 坐标。
- **并列显示各种定义**：10 个图谱（Harvard-Oxford、Schaefer、HCP-MMP、Brainnetome、Brodmann、Julich-Brain、Melbourne 皮层下、小脑、丘脑核团）加文献靶点坐标，约 1700 个分区、680 个术语；每个定义都能导出 mask。
- **告诉你这个位置是什么**：在每个图谱里属于哪个分区、哪个网络（Yeo 7、Cole-Anticevic），以及 BrainMap 的行为域和范式类别。
- **纤维束追踪**：画出与该脑区相连的白质纤维束（HCP-1065 图谱），列出它们连到哪里。
- **头皮视图**：把靶点投到头皮上，做 TMS 时方便参考。
- **不用安装，内容不上传**：全部在浏览器里运行；另有 Chrome 插件（划选文字 → 右键 → 侧边栏查看）。

它是阅读辅助，不是分析工具：范围是近似的，纤维束的终点只是粗略示意（见下面的“已知问题”）。查询框下面有“没识别出想找的脑区？反馈”按钮：填上想识别的词或句子，点“提交”就会发给开发者，不需要账号；也欢迎直接在 Issues 里反馈和补充缺的脑区。

核心是一份**术语词典**：解剖学名称 / 缩写 → 图谱分区组合或坐标球。

界面有中文和英文两种，右上方的「中文 / EN」切换（默认跟随浏览器语言，也可以用 `?lang=en`）。

## Chrome 插件

在任意网页上划选文字 → 右键“在 BrainDictionary 中查看”（或按 Alt+B）→ 侧边栏里打开查看器。

安装（未上架应用商店，需手动加载）：

1. 在 [Releases](https://github.com/YhJiao96/BrainDictionary/releases/latest) 下载 `BrainDictionary-extension-x.y.z.zip` 并解压，得到 `BrainDictionary-extension` 文件夹。
2. Chrome 打开 `chrome://extensions`，右上角打开“开发者模式”。
3. 点“加载已解压的扩展程序”，选这个文件夹。

更新插件：下载新的 zip，解压后覆盖原文件夹，再在 `chrome://extensions` 里点这个插件的“重新加载”。（也可以直接用仓库里的 [extension](extension) 文件夹。）

说明：

- 插件只有右键菜单和侧边栏，不往网页里注入内容；侧边栏里嵌的是在线的查看器（紧凑布局），网页更新后插件自动跟着更新。
- 选中的文字只在浏览器本地传给侧边栏，不放进网址，也不上传。
- 首次打开要下载约 11 MB 的模板；之后选新的文字不会重新加载 3D。
- 本地 PDF（`file://`）要在插件详情里打开“允许访问文件网址”；Chrome 内置 PDF 阅读器里快捷键读不到选区，请用右键菜单。
- 网页版在窄窗口（宽度 < 760 px）或加 `?compact=1` 时也用同样的紧凑布局。
- 当前插件版本 0.3.1（0.3.0 及以前名为 BrainDict，仍可使用）。网页的新功能不需要重装插件；只有插件自身文件更新时（版本号变了），才需要按上面的“更新插件”做一次。

## 本地使用

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs   # 打开 http://localhost:8765
```

改词典或导出 mask 时才需要 Python（numpy、nibabel、scipy）：

```bash
python3 scripts/braindict.py fetch     # 下载模板和图谱到 data/raw/（约 13 MB，不入库）
python3 scripts/braindict.py build     # 重新生成 docs/data/dictionary.json
python3 scripts/braindict.py tracts    # 由 HCP-1065 纤维束图谱生成抽样简化版 docs/data/tracts.bin
python3 scripts/braindict.py export "DLPFC" --hemi L   # 每个定义导出一个 NIfTI mask 到 masks/
```

## 数据与许可

仓库里只带两份第三方数据：HCP-MMP 的表面标签文件（按 HCP 开放数据条款再分发，见 [docs/data/atlas/README.md](docs/data/atlas/README.md)）和下面说的纤维束简化版。其余图谱和模板都不入库。网页打开时由浏览器直接从官方源读取：模板、Harvard-Oxford、丘脑核团来自
TemplateFlow，其余图谱来自各自的公开仓库（见下表）；标签投影到表面、皮层下结构的 3D 网格都在浏览器里现算。
文字解析也在本地完成，粘贴的内容不会上传（例外：在“反馈”里点了“提交”时，反馈栏里的两栏内容会经 [Web3Forms](https://web3forms.com) 转成邮件发给开发者）。`docs/vendor/niivue.js` 是 NiiVue 0.69.0（BSD-2-Clause）。
这些数据源不可用时网页会无法加载。

`docs/data/tracts.bin` 是 [HCP-1065 群体纤维束图谱](https://brain.labsolver.org/hcp_trk_atlas.html)
（Yeh 2022, Nat Commun）的抽样简化版：每束最多 300 条流线（胼胝体 900 条），重采样成 24 个点，只用于示意。
原图谱以 CC BY-SA 4.0 发布，这份派生数据沿用同一许可；原始数据来自 Human Connectome Project
（WU-Minn Consortium，PI: David Van Essen 和 Kamil Ugurbil；1U54MH091657）。

## 能查到什么

- **坐标**：在每个图谱里属于哪个分区、该分区属于哪个网络。
- **纤维束名称**：输入白质纤维束的名称（如 fornix、arcuate fasciculus、corpus callosum、CST、IFOF、SLF II，或中文的 穹窿、弓状束、胼胝体、皮质脊髓束、上纵束 II、丘脑前辐射、小脑中脚；常见的不同译法如 视放射 / 视辐射、皮层 / 皮质 也能识别）会直接画出整条束的示意流线（HCP-1065 图谱的 77 条束，可写 left / right），并列出两端到达的区域，点区域名可继续跳转。Cingulum、thalamic radiation 这类名称会把它的几段一起显示，也可以点其中一段单独看。纤维束没有 mask 导出。
- **白质部位和通路**：内囊前肢 / 膝部 / 后肢（ALIC、PLIC）、放射冠、大脑脚、小脑脚，以及 联络 / 投射 / 连合纤维、边缘系统纤维束、Papez 环路、语言背侧 / 腹侧通路、CSTC 环路、皮质-脑桥-小脑和小脑-丘脑-皮质通路。图谱里没有以它们命名的束，查到时显示经过该部位（或组成该通路）的那几条束，并注明包含哪些、缺哪些；画的是整条束，不只是位于该部位的那一段。
- **脑叶和大分区**：额叶、前额叶、外侧前额叶、顶叶、后顶叶、颞叶、内侧颞叶、枕叶、视觉皮层、感觉运动皮层、扣带回，按 Harvard-Oxford 脑回（部分另有 Brodmann / HCP-MMP 定义）组合，都是近似范围。
- **点选脑区（反向查询）**：打开 3D 工具栏的“点选脑区”后，单击大脑表面的任意一点（拖动仍是旋转），右上角会显示该点的 MNI 坐标、它在各图谱里所属的分区和所属网络；点分区名直接跳到该分区（双击大脑表面则直接跳到该处的 Harvard-Oxford 解剖分区），也可以打开这个坐标的完整说明。切片的十字线同时移到该点。选到的是表面顶点；半球内侧面中间没有皮层的部分会对应到下方的皮层下结构。
- **网络占比**：没开纤维束追踪时，3D 图右上角有一个网络归属框：一条按 Yeo 7 网络分色的占比条，下面列出各网络的百分比（点网络名可查看整个网络）；再下面是同样形式的 Yeo 17 网络占比条，名称同样可以点开查看整个网络（并可在 17 个网络之间切换）。条的下面还有两栏，点开才显示：Cole-Anticevic 12 网络的占比条（按所覆盖的 HCP-MMP 分区，网络名可点），以及 BrainMap 行为域（该区域中有多大比例落在与某行为域显著相关的 Brainnetome 分区里；单个坐标则列出所在分区的关联强度）。网络标签取自 Schaefer 2018 的 400 分区（7 网络版和 17 网络版），在 fs_LR 32k 表面上按顶点统计。脑区按所含分区的表面顶点加权；坐标取该点所在的 Schaefer 400 分区；皮层下结构没有皮层网络归属。
- **分区**：所属网络（Yeo 7 网络按表面顶点重叠的百分比；HCP-MMP 另有 Cole-Anticevic 12 网络）、
  包含它的术语和图谱（母集）、同一位置在其他图谱里的分区。这些都是链接，点进去后可以逐级返回。
- **行为域 / 范式类别**：BrainMap 数据库对实验的两种分类——研究的心理功能（如 Cognition › Memory › Working）
  和使用的任务类型（如 n-back）。数据取自 Brainnetome 图谱为每个分区给出的显著结果；其他图谱的分区和坐标
  按所在位置对应到 Brainnetome 分区。
- **纤维束面板**（可开关）：画出与当前脑区相连的流线，列出所属纤维束和主要连接区。
  皮层分区和纤维束的关系用 Yeh 2022 的束—分区概率表核对（`docs/data/tract_regions.json`，CC BY-SA 4.0）：
  百分数是人群概率，即 1065 名 HCP 被试中该束连到该 HCP-MMP 分区的比例，低于 10% 的不显示；
  连接区的百分数取两端概率中较小的一个。表里没有的束（胼胝体、皮质脑桥束、小脑束等）和皮层下连接区仍按流线末端位置推断。
  连接区统一用 HCP-MMP 分区命名，并附 Brodmann 区、解剖名和常用术语（缩写 + 中文）。
  单击连接区后只显示它和当前选区之间的流线，两个区分别涂成实心蓝 / 红；双击跳转过去。流线是抽样示意，百分比不代表连接强度。
- **3D 工具栏**：最前面是“纤维束追踪”开关，其后是视角和“双侧”；其余显示设置收在“显示选项”下拉菜单里。
- **出图**：3D 工具栏的“出图”菜单（在 3D 图上点右键也能打开）把当前画面存成 PNG 或复制到剪贴板：只要 3D 图（不带文字），或完整图：3D 图 + 右侧的图例 / 网络归属面板 + 切片 + 一行标题；还可以在左侧再加一栏说明（画的是哪个脑区、用的哪个定义 / 图谱、网络构成等，即左栏里当前显示的内容，不含输入的原文）。勾上“高清”后按约 4 倍像素重新渲染再导出。图片都在浏览器里生成。
- **右键菜单**：在 3D 图上点右键（按住拖动不会弹出）：查看鼠标所指那一点的 MNI 坐标和所属分区、复制坐标；返回上一步、恢复默认视角、恢复全部默认显示设置；纤维束追踪 / 双侧 / 皮层半透明 / 头皮 / 切片的开关；出图；重新加载页面（保留输入的文字）。
- **3D 显示**（“显示选项”菜单）：“表面：标准 / 平滑”切换中厚表面和填平脑沟的平滑表面（由中厚表面在浏览器里平滑得到，位置仍在 MNI 空间，但只是近似）；“头皮”加一层半透明的头部外形（由带头的 MNI 模板现算，模板视野以外的部分——两侧和下方——是截平的）；“切片”可以收起下方的三个切面，把空间全留给 3D。
  “所属纤维束”按图中示意流线的条数排序，条数后面的绿色百分数才是人群概率（两者不是一回事：概率高的束可能只抽到一两条流线）。概率表没有收录的束（如 Cingulum (Parolfactory)、胼胝体）标“无概率数据”。纤维束打开时，自动视角保留两个半球。
  单击某一束：只显示这束的流线，下方列表换成这束连到的区域（流线另一端落在哪里，按条数排），并在图上涂成蓝色；再点一次恢复。
  选中一束或一个连接区时，3D 图右上角有图例：红 = 起点（当前选区），蓝 = 终点（带条数），以及当前的纤维束；单击终点名称只把这个区用黄色、不透明标出来（3D 和切片里都标，切片十字线移过去；再点一次取消；切片右上角的“⌖ 回到目标”把十字线移回当前目标），双击进入该分区的说明，界面左上角的“← 返回”（或按 Esc）可以回来。
  3D 图右上角的“← 返回”（或按 Esc）一步步退回上一个画面：黄色终点 → 这一束的全部终点 → 全部纤维束 → 上一个脑区。
- **双侧 / 头皮投影**：3D 上方的“双侧”把写明左 / 右的脑区按两侧同时显示（等同左栏“半球：双侧”，再点一次恢复；自动视角下会切到顶视图）。打开头皮后出现“头皮投影”开关：从目标点（坐标、坐标球中心，或选区在每个半球的质心）到头皮上**最近的一点**画连线和标记，右下角给出该点的 MNI 坐标和距离。头皮是模板头的外形，不是个体头皮，结果只作粗略参考；纤维束不做投影。
- 左栏各小节默认折叠，只显示一句摘要，点标题展开（页面会记住展开过哪些）；“显示”勾选框决定列出哪些信息。
- 一个术语有多个定义时，先列图谱分区，再列文献坐标；只有选中的那个定义显示说明和分区列表。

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

**整理反馈**：网页上提交的“没识别出”反馈经 Web3Forms 发到开发者邮箱，标题以 `[BrainDictionary missing]` 开头；发送失败时读者可以改提带 `missing-term` 标签的 issue（模板在 [.github/ISSUE_TEMPLATE/missing-term.yml](.github/ISSUE_TEMPLATE/missing-term.yml)）。
定期在邮箱里按标题筛出来，并用 `gh issue list --label missing-term` 列出 issue，把该加的词写进 `terms.toml`，重新 `build`，然后关掉对应的 issue。

图谱自带的名称会自动成为术语。加新术语只需要在 `terms.toml` 里加一段，然后重新 `build`；
正则匹配不到分区时 build 会报错。

## 已收录

| 图谱 | 内容 | 体积 | 表面 | 来源 |
|---|---|---|---|---|
| Harvard-Oxford 皮层 | 48 个脑回 × 左右 | 原生 | 由体积投影 | TemplateFlow |
| Harvard-Oxford 皮层下 | 丘脑、基底节、海马等 | 原生 | 3D 网格 | TemplateFlow |
| Schaefer 2018 | 400 分区，7 网络 | MNI 版 | 原生 fs_LR | TemplateFlow / CBIG |
| HCP-MMP 1.0（Glasser） | 180 分区 × 左右，如 8Av、9-46d、p32 | 近似版（DSI Studio 图谱库） | 原生 fs_LR | 公开镜像（官方为 BALSA）；网络归属来自 ColeAnticevicNetPartition |
| Brainnetome（Fan 2016） | 210 皮层 + 36 皮层下分区，如 A9/46d、rHipp；带行为域 / 范式类别 | DSI Studio 图谱库 | 原生 fs_LR（CHCP 仓库） | atlas.brainnetome.org |
| Brodmann | BA1–48（缺 12–16、31、33；13、31、33 另用 HCP-MMP / Julich-Brain / 岛叶近似） | MRIcron 模板 | 由体积投影 | MRIcron 仓库 |
| Julich-Brain 3.1 | 细胞构筑图谱 200 个区 × 左右：海马亚区（CA1–3、DG、下托）、杏仁核和丘脑核团、黑质、红核、STN、基底前脑等 | MNI2009c | 皮层区由体积投影，其余 3D 网格 | EBRAINS 公开存储（CC BY-NC-SA） |
| 小脑（Diedrichsen 2009，SUIT） | 28 个小叶分区 + 6 个深部核团 | 原生 | 3D 网格 | TemplateFlow（CC BY） |
| Melbourne 皮层下（Tian 2020，S4） | 54 个亚区：海马头 / 体 / 尾、丘脑、纹状体、杏仁核、苍白球、伏隔核壳 / 核 | 原生 | 3D 网格 | 作者仓库 |
| 丘脑核团（Najdenovska 2018） | 7 组核团 × 左右 | MNI2009c | 3D 网格 | TemplateFlow |

文中可以直接识别的写法：解剖名和缩写（mPFC、sgACC）、Brodmann 区（BA46、Brodmann area 46、area 46）、
HCP-MMP 分区名（8Av、area 46、8A = 8Av + 8Ad）、皮层下亚区（NAc shell、pulvinar、THA-VPm）。
很短的分区名（如 PF、H、A46）单独出现时也会列出，但带 “?” 和提示，说明不一定是要找的分区；
纯数字（如 46）只在输入很短时才这样匹配，整段文字里的数字不会被当成分区。
名称的常见写法变体会自动识别：dorsolateral / dorso-lateral / dorsal lateral，pre-frontal、orbito-frontal，以及 cortices、gyri、nuclei 等复数。

## 已知问题

- Fox et al. 2012 的坐标已对照原文 Table 1（PMC4120275）；DLPFC 坐标球的 10 mm 半径是本项目为显示设定的，不是原文的 ROI 大小。
- Talairach → MNI 用 Lancaster 2007 的 icbm_other2tal 矩阵求逆，矩阵已对照 brainmap.org 的脚本；换算本身有几毫米误差。
- TemplateFlow 的 Harvard-Oxford 名称表缺 44 个带逗号 / 括号的名称，脚本里按 FSL 顺序补全，
  并用表里现有的 52 个名称逐条核对过顺序。
- Schaefer 的体积版和表面版来自不同来源，命名版本不同（编号一致），统一用 CBIG 当前命名。
  把表面顶点直接采样到体积版，标签一致率约 81%。
- HCP-MMP 的体积版是投到 ICBM152 模板上的近似版本，和表面版不完全对应。
- 皮层下终点是按“流线末端 4 mm 内最近的结构”判定的，而皮层下图谱里没有下丘脑、乳头体、隔区，所以穹窿（Fornix）前端的终点会被归到最近的苍白球或丘脑，不代表真的连到那里。末端贴着中线（|x| < 4 mm）时，单侧的束按它自己所在的一侧算。
- 纤维束图谱只含主要的深部纤维束（每束抽样少量流线），短的皮层间联络纤维不在内；皮层下连接区和概率表里没有的束，按流线另一端 4 mm 内最近的分区统计，只是粗略示意。
- Cole-Anticevic 网络划分和 Brainnetome 图谱为非商业许可，网页只在使用时在线读取。
- Brodmann 图谱是在单个模板脑上的近似划分；丘脑核团图谱原在 MNI152NLin2009cAsym 空间，有约 1–2 mm 偏差。
- HCP-MMP 的 22 个区组取自公开整理表（HCP-MMP1_UniqueRegionList.csv），个别分区的归属可能与 Glasser 2016 补充材料略有出入；DLPFC 区组的 13 个分区已核对。
- 坐标识别会把形如 `n = 24, 12, 3` 的数字误认成坐标；缩写（如 SN）也可能有歧义。
