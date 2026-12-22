"""词典里中文说明的英文版。build 时按原文查表，生成 *_en 字段；查不到的会在 build 时列出来。"""
import re

EN = {
    # ── 图谱 ──
    "Harvard-Oxford 皮层（分左右，maxprob 25%）": "Harvard-Oxford cortical (lateralized, maxprob 25%)",
    "随 FSL 分发，条款见 FSL 许可；使用时从 TemplateFlow 读取": "Distributed with FSL under the FSL licence; loaded from TemplateFlow at run time",
    "Harvard-Oxford 皮层下（maxprob 25%）": "Harvard-Oxford subcortical (maxprob 25%)",
    "HO 皮层下": "HO subcortical",
    "同 Harvard-Oxford 皮层图谱": "Same as the Harvard-Oxford cortical atlas",
    "Schaefer 2018（400 分区，7 网络）": "Schaefer 2018 (400 parcels, 7 networks)",
    "MIT（CBIG 仓库）；使用时从 TemplateFlow / CBIG 读取": "MIT (CBIG repository); loaded from TemplateFlow / CBIG at run time",
    "HCP-MMP 1.0（Glasser 360 分区）": "HCP-MMP 1.0 (Glasser, 360 areas)",
    "表面版是原生数据；体积版是投到 ICBM152 2009a 模板上的近似版本（来自 DSI Studio 图谱库）":
        "The surface version is the native data; the volume is an approximate projection onto the ICBM152 2009a template (from the DSI Studio atlas library)",
    "WU-Minn HCP 开放数据使用条款；表面文件随本仓库分发（条款见 docs/data/atlas/README.md）":
        "WU-Minn HCP Open Access Data Use Terms; the surface file is redistributed in this repository (see docs/data/atlas/README.md)",
    "Brainnetome（Fan 2016，246 分区）": "Brainnetome (Fan 2016, 246 regions)",
    "210 个皮层分区 + 36 个皮层下分区；每个分区带 BrainMap 行为域和范式类别画像":
        "210 cortical + 36 subcortical regions; each has a BrainMap behavioral-domain and paradigm-class profile",
    "Brainnetome Center：非商业使用，需署名并以相同方式共享；使用时从公开仓库和官网读取":
        "Brainnetome Center: non-commercial, attribution, share-alike; loaded from public repositories and the atlas website at run time",
    "Brodmann 分区（MRIcron 模板）": "Brodmann areas (MRIcron template)",
    "在单个模板脑上的近似划分，不是细胞构筑学实测；缺 BA12–16、31、33（13、31、33 另用其他图谱的分区近似）":
        "An approximate drawing on a single template brain, not measured cytoarchitecture; BA12–16, 31 and 33 are missing (13, 31 and 33 are approximated with other atlases)",
    "随 MRIcron 分发（BSD）；使用时从 MRIcron 仓库读取": "Distributed with MRIcron (BSD); loaded from the MRIcron repository at run time",
    "Melbourne 皮层下图谱（Tian 2020，Scale IV，54 分区）": "Melbourne Subcortex Atlas (Tian 2020, Scale IV, 54 regions)",
    "Melbourne Subcortex Atlas License（可自由使用，需引用原文）；使用时从作者仓库读取":
        "Melbourne Subcortex Atlas License (free to use with citation); loaded from the authors' repository at run time",
    "Julich-Brain 3.1（细胞构筑图谱，207 区）": "Julich-Brain 3.1 (cytoarchitectonic atlas, 207 areas)",
    "基于 10 例尸检脑切片的细胞构筑概率图（最大概率版）；含海马亚区、杏仁核和丘脑核团、黑质、红核等。原图谱在 MNI152 2009c 非线性空间，与本项目模板有约 1–2 mm 偏差；皮层尚未全部覆盖":
        "Cytoarchitectonic probability maps from 10 post-mortem brains (maximum-probability version); includes hippocampal subfields, amygdala and thalamic nuclei, substantia nigra, red nucleus, etc. The atlas is in MNI152 2009c nonlinear space, about 1–2 mm off this project's template; the cortex is not yet fully covered",
    "CC BY-NC-SA 4.0；使用时从 EBRAINS 公开存储读取": "CC BY-NC-SA 4.0; loaded from EBRAINS public storage at run time",
    "小脑分叶（Diedrichsen 2009，SUIT）": "Cerebellar lobules (Diedrichsen 2009, SUIT)",
    "小脑": "Cerebellum",
    "28 个小叶分区（左、右、蚓部）和 6 个小脑深部核团": "28 lobular regions (left, right, vermis) and 6 deep cerebellar nuclei",
    "CC BY；使用时从 TemplateFlow 读取": "CC BY; loaded from TemplateFlow at run time",
    "丘脑核团（Najdenovska 2018，7 组）": "Thalamic nuclei (Najdenovska 2018, 7 groups)",
    "丘脑核团": "Thalamic nuclei",
    "原图谱在 MNI152NLin2009cAsym 空间，与本项目模板有约 1–2 mm 偏差": "The atlas is in MNI152NLin2009cAsym space, about 1–2 mm off this project's template",
    "使用时从 TemplateFlow 读取": "Loaded from TemplateFlow at run time",
    # ── 术语定义 ──
    "额中回包含 DLPFC，但范围更大（后部含 FEF / 前运动区）": "The middle frontal gyrus contains the DLPFC but is larger (its posterior part includes FEF / premotor cortex)",
    "控制网络的外侧前额叶分区": "Lateral prefrontal parcels of the control network",
    "基于疗效的优化靶点": "Efficacy-based optimized target",
    "由疗效差异种子图得到的最优点": "Optimum derived from the efficacy-difference seed map",
    "sgACC 负相关峰值": "sgACC anticorrelation peak",
    "与膝下扣带种子点功能连接负相关最强处": "Site most anticorrelated with the subgenual cingulate seed",
    "F3 电极位置": "F3 electrode site",
    "Herwig 2003 的 EEG F3 位点": "EEG F3 site from Herwig 2003",
    "BA9 中心": "Center of BA9",
    "BA46 中心": "Center of BA46",
    "5 cm 法平均位置": "Average 5-cm-rule site",
    "Glasser 2016 的 22 个区组中 Dorsolateral Prefrontal 区组的全部 13 个分区（已对照公开整理表核对）；文献里的 DLPFC 范围不统一，所以仍标为近似":
        "All 13 areas of the Dorsolateral Prefrontal section among Glasser 2016's 22 sections (checked against a public table); DLPFC is used inconsistently in the literature, so this is still marked approximate",
    "以额下回（三角部 + 岛盖部）近似，不含眶部": "Approximated by the inferior frontal gyrus (pars triangularis + opercularis), without pars orbitalis",
    "三角部 + 岛盖部（Harvard-Oxford 不单列眶部）": "Pars triangularis + opercularis (Harvard-Oxford has no separate pars orbitalis)",
    "通常指左侧额下回三角部 + 岛盖部（BA44/45）": "Usually the left inferior frontal gyrus, pars triangularis + opercularis (BA44/45)",
    "仅以旁扣带回近似；额上回内侧面未包含": "Approximated by the paracingulate gyrus only; the medial superior frontal gyrus is not included",
    "旁扣带回 + 额内侧皮层；额上回内侧面未包含": "Paracingulate gyrus + frontal medial cortex; the medial superior frontal gyrus is not included",
    "内侧面的 9、8B、10、32 区；不含 24 区（ACC）和 25 区。Glasser 2016 没有单独的 mPFC 区组，这些分区都在 Anterior Cingulate and Medial Prefrontal 区组内（已核对）":
        "Medial areas 9, 8B, 10 and 32; excludes area 24 (ACC) and area 25. Glasser 2016 has no separate mPFC section; these areas all belong to the Anterior Cingulate and Medial Prefrontal section (checked)",
    "额内侧皮层 + 胼胝体下皮层": "Frontal medial cortex + subcallosal cortex",
    "Harvard-Oxford 的额极范围很大，远超 BA10": "The Harvard-Oxford frontal pole is very large, well beyond BA10",
    "中央前回，含 M1 和部分前运动皮层": "Precentral gyrus, including M1 and part of premotor cortex",
    "HCP-MMP 的 4 区（初级运动皮层）": "HCP-MMP area 4 (primary motor cortex)",
    "现有图谱里没有颞下沟的分区。颞下沟是颞中回和颞下回之间的分界，这里显示的是它两侧的两个脑回，只用来指示大致位置。":
        "None of the atlases has a parcel for the inferior temporal sulcus. It is the boundary between the middle and inferior temporal gyri; the two gyri on either side of it are shown here only to indicate roughly where it is.",
    "颞中回 + 颞下回；颞下沟位于两者之间": "Middle + inferior temporal gyri; the inferior temporal sulcus lies between them",
    "Julich-Brain 的腹侧纹状体：伏隔核外侧部、内侧部，加尾状核底和壳核底": "The Julich-Brain ventral striatum: lateral and medial accumbens plus the fundus of the caudate nucleus and of the putamen",
    "伏隔核 + 腹侧尾状核 + 腹内侧壳核；按连接划分，范围比细胞构筑定义大": "Nucleus accumbens + ventral caudate + ventromedial putamen; connectivity-based, so larger than the cytoarchitectonic definition",
    "仅伏隔核（壳 + 核）": "Nucleus accumbens only (shell + core)",
    "背侧尾状核 + 背外侧壳核": "Dorsal caudate + dorsolateral putamen",
    "整个尾状核 + 壳核，含其腹侧部分，范围偏大": "The whole caudate and putamen, including their ventral parts, so somewhat too large",
    "顶内沟内的 8 个细胞构筑区 hIP1–hIP8": "The eight cytoarchitectonic areas hIP1–hIP8 in the intraparietal sulcus",
    "顶内沟内及两壁的分区：IP0–IP2、IPS1 和 AIP、LIPd、LIPv、MIP、VIP": "Areas in and on the banks of the intraparietal sulcus: IP0–IP2, IPS1, AIP, LIPd, LIPv, MIP and VIP",
    "Brainnetome 的 7 区顶内部（A7ip），只覆盖顶内沟的一部分": "The intraparietal part of area 7 in Brainnetome (A7ip); it covers only part of the sulcus",
    "颞上沟的 4 个分区：背侧 / 腹侧 × 前 / 后": "The four areas of the superior temporal sulcus: dorsal / ventral × anterior / posterior",
    "颞上沟前部（aSTS）和后部的喙侧、尾侧（rpSTS、cpSTS）": "Anterior superior temporal sulcus (aSTS) and the rostral and caudal posterior parts (rpSTS, cpSTS)",
    "Julich-Brain 目前绘出的颞上沟细胞构筑区 STS1、STS2，只覆盖颞上沟的一部分": "The cytoarchitectonic areas STS1 and STS2 mapped so far in Julich-Brain; they cover only part of the sulcus",
    "颞上沟后部的喙侧和尾侧分区": "The rostral and caudal regions of the posterior superior temporal sulcus",
    "颞上沟后部的背侧和腹侧分区": "The dorsal and ventral posterior areas of the superior temporal sulcus",
    "额下沟的前、后两个分区": "The anterior and posterior areas of the inferior frontal sulcus",
    "Brainnetome 的额下沟分区": "The Brainnetome inferior frontal sulcus region",
    "额下沟内的 4 个细胞构筑区 IFS1–IFS4": "The four cytoarchitectonic areas IFS1–IFS4 in the inferior frontal sulcus",
    "额下沟与中央前沟交界处的前、后两个分区": "The anterior and posterior areas at the junction of the inferior frontal and precentral sulci",
    "Brainnetome 的额下联合区分区": "The Brainnetome inferior frontal junction region",
    "细胞构筑区 IFJ1、IFJ2": "The cytoarchitectonic areas IFJ1 and IFJ2",
    "额上沟内的细胞构筑区 SFS1、SFS2 和 6d3，只覆盖额上沟的一部分": "The cytoarchitectonic areas SFS1, SFS2 and 6d3 in the superior frontal sulcus; they cover only part of it",
    "顶枕沟内的 POS1、POS2 和背侧视觉过渡区 DVT": "POS1 and POS2 in the parieto-occipital sulcus, plus the dorsal visual transitional area DVT",
    "顶枕沟内侧的背侧和腹侧分区": "The dorsomedial and ventromedial parieto-occipital sulcus regions",
    "顶枕沟内的细胞构筑区 hPO1 和 hOc6": "The cytoarchitectonic areas hPO1 and hOc6 in the parieto-occipital sulcus",
    "侧副沟内的细胞构筑区 CoS1，只覆盖侧副沟的一部分": "The cytoarchitectonic area CoS1 in the collateral sulcus; it covers only part of the sulcus",
    "枕颞沟内的细胞构筑区 OTS1，只覆盖枕颞沟的一部分": "The cytoarchitectonic area OTS1 in the occipitotemporal sulcus; it covers only part of the sulcus",
    "距状沟内的皮层": "The cortex inside the calcarine sulcus",
    "hOc1（V1）大部分位于距状沟内及其两侧，范围比距状沟大": "hOc1 (V1) lies mostly in and around the calcarine sulcus, and is larger than the sulcus",
    "中央沟的前壁（4 区）、沟底（3a）和后壁（3b）；4 区和 3b 还延伸到脑回表面": "The anterior wall (area 4), fundus (3a) and posterior wall (3b) of the central sulcus; areas 4 and 3b also extend onto the gyral crowns",
    "中央沟前壁的 4p、沟底的 3a 和后壁的 3b": "Area 4p on the anterior wall, 3a in the fundus and 3b on the posterior wall of the central sulcus",
    "2 区位于中央后回后缘到中央后沟前壁": "Area 2 lies from the posterior edge of the postcentral gyrus to the anterior wall of the postcentral sulcus",
    "HCP-MMP 的 2 区，位置同上": "HCP-MMP area 2, in the same position",
    "外侧沟上下两壁的皮层：额、中央、顶岛盖和颞上平面（颞极平面、颞横回、颞平面）；不含沟底的岛叶": "The cortex on the two banks of the lateral sulcus: frontal, central and parietal opercula and the supratemporal plane (planum polare, Heschl's gyrus, planum temporale); the insula at its floor is not included",
    "Brainnetome 的枕下回分区（iOccG）": "The Brainnetome inferior occipital gyrus region (iOccG)",
    "Harvard-Oxford 没有单独的枕下回，外侧枕叶皮层下部包含它，但范围更大（还含枕中回下部）":
        "Harvard-Oxford has no separate inferior occipital gyrus; the inferior lateral occipital cortex contains it but is larger (it also covers the lower middle occipital gyrus)",
    "Brainnetome 的枕中回分区（mOccG）": "The Brainnetome middle occipital gyrus region (mOccG)",
    "Brainnetome 的枕上回内侧部和外侧部（msOccG、lsOccG）": "The medial and lateral superior occipital gyrus regions of Brainnetome (msOccG, lsOccG)",
    "Harvard-Oxford 没有单独的枕上回，外侧枕叶皮层上部包含它，但范围大得多（向前延伸到顶叶后部）":
        "Harvard-Oxford has no separate superior occipital gyrus; the superior lateral occipital cortex contains it but is much larger (it extends forward into posterior parietal cortex)",
    "外侧面的 6 区分区（6a、6d 背侧，6v、6r 腹侧）；不含内侧的辅助运动区，也不含 Glasser 的 Premotor 区组里的眼动区 FEF、PEF 和 55b":
        "The lateral area-6 parcels (6a, 6d dorsal; 6v, 6r ventral); excludes the medial supplementary motor area and the eye fields FEF, PEF and 55b of Glasser's Premotor section",
    "Brodmann 6 区；范围更大，内侧面部分是辅助运动区": "Brodmann area 6; larger, and its medial part is the supplementary motor area",
    "6 区的背侧分区 6a、6d": "The dorsal area-6 parcels 6a and 6d",
    "6 区的腹侧分区 6v、6r": "The ventral area-6 parcels 6v and 6r",
    "4 区（初级运动皮层）加外侧面的 6 区分区；不含辅助运动区": "Area 4 (primary motor cortex) plus the lateral area-6 parcels; excludes the supplementary motor area",
    "Brodmann 4 区和 6 区；6 区的内侧面部分是辅助运动区": "Brodmann areas 4 and 6; the medial part of area 6 is the supplementary motor area",
    "“内侧皮层”没有统一的界定，这里取大脑内侧面中线附近的皮层：Glasser 2016 的 Anterior Cingulate and Medial Prefrontal、Posterior Cingulate、Paracentral Lobular and Mid Cingulate 三个区组中位于内侧面的分区（不含内侧颞叶和枕叶内侧面）":
        "“Medial cortex” has no agreed boundary. Here it is the cortex near the midline on the medial surface: the medial-surface areas of Glasser's Anterior Cingulate and Medial Prefrontal, Posterior Cingulate, and Paracentral Lobular and Mid Cingulate sections (medial temporal and medial occipital cortex are not included)",
    "内侧额叶、扣带回、辅助运动区和楔前叶；文献里“内侧皮层”的范围不统一": "Medial frontal cortex, cingulate gyrus, supplementary motor area and precuneus; papers do not use “medial cortex” consistently",
    "Glasser 2016 的 Ventral Stream Visual 区组（V8、FFC、PIT、VVC、VMV1–3），加上相邻的海马旁区 PHA1–3、TF 和颞下的 TE2p；大致是枕颞沟到侧副沟之间的颞叶底面":
        "Glasser's Ventral Stream Visual section (V8, FFC, PIT, VVC, VMV1–3) plus the neighbouring parahippocampal areas PHA1–3, TF and inferior temporal TE2p; roughly the underside of the temporal lobe between the occipitotemporal and collateral sulci",
    "梭状回（颞部和颞枕部）、海马旁回后部和颞下回颞枕部；颞叶底面的近似范围": "Fusiform gyrus (temporal and temporo-occipital parts), posterior parahippocampal gyrus and temporo-occipital inferior temporal gyrus; an approximation of the underside of the temporal lobe",
    "中央后回": "Postcentral gyrus",
    "Harvard-Oxford 中称 Juxtapositional Lobule Cortex；未区分 SMA 与 pre-SMA": "Called Juxtapositional Lobule Cortex in Harvard-Oxford; SMA and pre-SMA are not separated",
    "24 区、33 区及 32 区扣带部分；不含膝下的 25 区": "Areas 24, 33 and the cingulate part of 32; excludes subgenual area 25",
    "整个前扣带回，未单独切出背侧部分": "The whole anterior cingulate gyrus; the dorsal part is not separated",
    "突显网络内侧分区（含部分 SMA / 内侧额叶）": "Medial parcels of the salience network (includes part of SMA / medial frontal cortex)",
    "胼胝体下皮层，范围大于 BA25": "Subcallosal cortex, larger than BA25",
    "sgACC 种子点": "sgACC seed",
    "八个文献坐标的平均；10 mm 半径见 Fox et al. 2013, NeuroImage": "Average of eight published coordinates; 10 mm radius as in Fox et al. 2013, NeuroImage",
    "默认网络的 PCC / 楔前叶分区": "PCC / precuneus parcels of the default network",
    "突显网络的额岛盖 / 前岛分区，含额岛盖": "Frontal operculum / anterior insula parcels of the salience network, including the frontal operculum",
    "缘上回 + 角回": "Supramarginal gyrus + angular gyrus",
    "角回 + 缘上回后部；TPJ 没有公认的解剖边界": "Angular gyrus + posterior supramarginal gyrus; the TPJ has no agreed anatomical boundary",
    "背侧注意网络后部分区，范围大于 IPS": "Posterior parcels of the dorsal attention network, larger than the IPS",
    "颞横回（Heschl 回）": "Transverse temporal (Heschl's) gyrus",
    "通常指左侧颞上回后部；边界没有统一定义": "Usually the left posterior superior temporal gyrus; no agreed boundary",
    "颞叶梭状皮层（前 / 后）+ 颞枕梭状皮层 + 枕叶梭状回": "Temporal fusiform cortex (anterior / posterior) + temporal occipital fusiform cortex + occipital fusiform gyrus",
    "距状沟内皮层；V1 还延伸到枕极": "Intracalcarine cortex; V1 also extends to the occipital pole",
    "Harvard-Oxford 的外侧枕叶皮层范围远大于功能定义的 LOC": "The Harvard-Oxford lateral occipital cortex is much larger than the functionally defined LOC",
    "头（3 个亚区）+ 体 + 尾": "Head (3 subregions) + body + tail",
    "外侧 + 内侧两个亚区": "Lateral + medial subregions",
    "8 个功能亚区": "8 functional subregions",
    "7 组核团合并": "7 nuclear groups combined",
    "未区分内侧部（GPi）和外侧部（GPe）": "Internal (GPi) and external (GPe) segments are not separated",
    "前部 + 后部（不是 GPi / GPe 的划分）": "Anterior + posterior (not the GPi / GPe division)",
    "壳 + 核": "Shell + core",
    "仅伏隔核；腹侧纹状体还包括尾状核和壳核的腹侧部分": "Nucleus accumbens only; the ventral striatum also includes the ventral caudate and putamen",
    "尾状核 + 壳核 + 伏隔核": "Caudate + putamen + nucleus accumbens",
    "壳核 + 苍白球": "Putamen + globus pallidus",
    "不含丘脑底核和黑质（Harvard-Oxford 未收录）": "Excludes the subthalamic nucleus and substantia nigra (not in Harvard-Oxford)",
    "Yeo et al. 2011 七网络划分": "Yeo et al. 2011 seven-network parcellation",
    "海马头的 3 个亚区": "3 subregions of the hippocampal head",
    "海马体 + 尾": "Hippocampal body + tail",
    "功能连接划分的外侧亚区，不等同于基底外侧核群（BLA）": "Lateral subregion from a connectivity-based parcellation; not the same as the basolateral complex (BLA)",
    "功能连接划分的内侧亚区，不等同于中央内侧核群": "Medial subregion from a connectivity-based parcellation; not the same as the centromedial complex",
    "MRIcron 的 Brodmann 模板没有 31 区；这里用 HCP-MMP 中以 31 命名的 3 个分区（后扣带背侧）":
        "The MRIcron Brodmann template has no area 31; the three HCP-MMP areas named 31 (dorsal posterior cingulate) are used instead",
    "Julich-Brain 的细胞构筑 33 区（胼胝体沟内的窄带）": "Cytoarchitectonic area 33 of Julich-Brain (a thin strip in the callosal sulcus)",
    "HCP-MMP 的 33pr 只是 33 区的一部分": "HCP-MMP 33pr is only part of area 33",
    "岛叶": "Insula",
    "Brodmann 的人脑图里没有 13 区。Talairach Daemon 等软件把 BA13 标在岛叶，文献里报告的 BA13 多半指这里":
        "Brodmann's human map has no area 13. Software such as the Talairach Daemon labels the insula as BA13, which is what most papers reporting BA13 mean",
    "眶额 13 区": "Orbitofrontal area 13",
    "另一种用法：Öngür & Price 的眶额皮层 13 区（HCP-MMP 的 13l）": "Alternative usage: orbitofrontal area 13 of Öngür & Price (HCP-MMP 13l)",
    "致密部 + 网状部": "Pars compacta + pars reticulata",
    "胆碱能细胞群 Ch1–3 和 Ch4（Meynert 基底核）": "Cholinergic cell groups Ch1–3 and Ch4 (nucleus basalis of Meynert)",
    "全部小叶分区，不含深部核团": "All lobular regions, without the deep nuclei",
    # ── 脑叶和大分区 ──
    "中央沟以前的皮层：额极、额上 / 中 / 下回、中央前回、内侧额叶、辅助运动区、旁扣带回、眶额和额盖；不含扣带回和岛叶": "Cortex in front of the central sulcus: frontal pole, superior / middle / inferior frontal gyri, precentral gyrus, medial frontal cortex, supplementary motor area, paracingulate gyrus, orbitofrontal cortex and frontal operculum; cingulate gyrus and insula not included",
    "额叶去掉中央前回和辅助运动区；额上回、额中回的后部其实属于前运动区，所以范围偏大": "Frontal lobe without the precentral gyrus and supplementary motor area; the posterior parts of the superior and middle frontal gyri are premotor, so this is somewhat too large",
    "Brodmann 8、9、10、11、32、44、45、46、47 区": "Brodmann areas 8, 9, 10, 11, 32, 44, 45, 46 and 47",
    "额中回加额下回（背外侧 + 腹外侧前额叶）；额中回后部含额眼区 / 前运动区": "Middle plus inferior frontal gyri (dorsolateral + ventrolateral prefrontal); the posterior middle frontal gyrus includes FEF / premotor cortex",
    "中央后回、顶上小叶、缘上回、角回、楔前叶和顶盖": "Postcentral gyrus, superior parietal lobule, supramarginal and angular gyri, precuneus and parietal operculum",
    "顶上小叶加顶下小叶（缘上回、角回）；不含中央后回和楔前叶": "Superior parietal lobule plus inferior parietal lobule (supramarginal and angular gyri); postcentral gyrus and precuneus not included",
    "颞极、颞上 / 中 / 下回、颞横回、颞平面、梭状回和海马旁回；海马和杏仁核属于皮层下图谱，不在这个定义里": "Temporal pole, superior / middle / inferior temporal gyri, Heschl's gyrus, planum polare and temporale, fusiform and parahippocampal gyri; hippocampus and amygdala belong to the subcortical atlas and are not in this definition",
    "海马和杏仁核": "Hippocampus and amygdala",
    "海马旁回（含内嗅、嗅周皮层）": "Parahippocampal gyrus (including entorhinal and perirhinal cortex)",
    "Glasser 2016 的 Medial Temporal 区组：内嗅、前下托、海马、嗅周和海马旁区": "The Medial Temporal section of Glasser 2016: entorhinal, presubiculum, hippocampus, perirhinal and parahippocampal areas",
    "外侧枕叶、枕极、枕部梭状回、舌回、楔叶和距状沟周围皮层": "Lateral occipital cortex, occipital pole, occipital fusiform gyrus, lingual gyrus, cuneus and the cortex around the calcarine sulcus",
    "Brodmann 17、18、19 区（初级视皮层加纹外视皮层）": "Brodmann areas 17, 18 and 19 (primary plus extrastriate visual cortex)",
    "早期视觉区 V1–V4；不含背侧、腹侧视觉通路的高级区": "Early visual areas V1–V4; higher areas of the dorsal and ventral streams not included",
    "中央前回加中央后回": "Precentral plus postcentral gyri",
    "Glasser 2016 的 Somatosensory and Motor 区组：4 区和 3a、3b、1、2 区": "The Somatosensory and Motor section of Glasser 2016: area 4 and areas 3a, 3b, 1 and 2",
    "扣带回前部加后部": "Anterior plus posterior divisions of the cingulate gyrus",
    "Brodmann 23、24、25、32 区（图谱缺 31、33 区）": "Brodmann areas 23, 24, 25 and 32 (areas 31 and 33 are missing from the atlas)",
}

RULES = [      # 自动生成的说明
    (re.compile(r"^(.+) 分区$"), r"area \1"),
    (re.compile(r"^HCP-MMP 中以 (\S+) 命名的分区$"), r"HCP-MMP areas named after \1"),
    (re.compile(r"^HCP-MMP 中 (\S+) 的亚区合并$"), r"HCP-MMP subareas of \1 combined"),
]
ZH = re.compile(r"[一-鿿]")


def to_en(s):
    """中文说明 → 英文；本来就没有中文的返回 None；查不到的返回 False。"""
    if not s or not (ZH.search(s) or "、" in s):
        return None
    if s in EN:
        return EN[s]
    for pat, rep in RULES:
        if pat.match(s):
            return pat.sub(rep, s)
    if not ZH.search(s):
        return s.replace("、", ", ")
    return False
