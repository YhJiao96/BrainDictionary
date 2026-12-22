#!/usr/bin/env python3
"""BrainDictionary：脑区术语词典 + mask。

    python scripts/braindict.py fetch            下载模板和图谱到 data/raw/（不入库）
    python scripts/braindict.py build            生成 docs/data/dictionary.json（词典；不含任何图谱数据）
    python scripts/braindict.py tracts           生成 docs/data/tracts.bin（HCP-1065 纤维束图谱的抽稀版）
    python scripts/braindict.py export "DLPFC" [--hemi L|R] [--out masks/]
                                                 把某个术语的每个定义导出为 NIfTI mask

统一空间：体积 MNI152NLin6Asym 1 mm；皮层表面 fs_LR 32k。
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
import tomllib
import urllib.request
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "data"
TF = "https://templateflow.s3.amazonaws.com"
MNI = "tpl-MNI152NLin6Asym"
MNI09 = "tpl-MNI152NLin2009cAsym"
GH = "https://raw.githubusercontent.com"
CBIG = (f"{GH}/ThomasYeoLab/CBIG/master/stable_projects/brain_parcellation/"
        "Schaefer2018_LocalGlobal/Parcellations/HCP/fslr32k/cifti/")
TIAN = f"{GH}/yetianmed/subcortex/master/Group-Parcellation/3T/Subcortex-Only/"
JB = "https://data-proxy.ebrains.eu/api/v1/public/buckets/d-f1fe19e8-99bd-44bc-9616-a52850680777/maximum-probability-maps_MPMs_207-areas/"
MMP_NAME = "Q1-Q6_RelatedValidation210.CorticalAreas_dil_Final_Final_Areas_Group_Colors.32k_fs_LR.dlabel.nii"
NVERT = 32492

FILES = {
    **{f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii": f"{TF}/tpl-fsLR/tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii"
       for h in "LR"},
    **{f"{MNI}_{n}": f"{TF}/{MNI}/{MNI}_{n}" for n in (
        "res-01_T1w.nii.gz",
        "res-01_atlas-HOCPAL_desc-th25_dseg.nii.gz", "atlas-HOCPAL_dseg.tsv",
        "res-01_atlas-HOSPA_desc-th25_dseg.nii.gz", "atlas-HOSPA_dseg.tsv",
        "res-01_atlas-Schaefer2018_desc-400Parcels7Networks_dseg.nii.gz",
        "atlas-Schaefer2018_desc-400Parcels7Networks_dseg.tsv",
    )},
    "Schaefer2018_400Parcels_7Networks_order.dlabel.nii": CBIG + "Schaefer2018_400Parcels_7Networks_order.dlabel.nii",
    "Schaefer2018_400Parcels_17Networks_order.dlabel.nii": CBIG + "Schaefer2018_400Parcels_17Networks_order.dlabel.nii",
    "Tian_Subcortex_S4_3T_1mm.nii.gz": TIAN + "Tian_Subcortex_S4_3T_1mm.nii.gz",
    "Tian_Subcortex_S4_3T_label.txt": TIAN + "Tian_Subcortex_S4_3T_label.txt",
    f"{MNI09}_res-01_atlas-MIAL67ThalamicNuclei_dseg.nii.gz": f"{TF}/{MNI09}/{MNI09}_res-01_atlas-MIAL67ThalamicNuclei_dseg.nii.gz",
    f"{MNI09}_atlas-MIAL67ThalamicNuclei_dseg.tsv": f"{TF}/{MNI09}/{MNI09}_atlas-MIAL67ThalamicNuclei_dseg.tsv",
    # 小脑：Diedrichsen 2009 的 SUIT 解剖分区（TemplateFlow 上已重采样到本项目模板）
    f"{MNI}_res-01_atlas-Diedrichsen2009_dseg.nii.gz": f"{TF}/{MNI}/{MNI}_res-01_atlas-Diedrichsen2009_dseg.nii.gz",
    f"{MNI}_res-01_atlas-Diedrichsen2009_dseg.tsv": f"{TF}/{MNI}/{MNI}_res-01_atlas-Diedrichsen2009_dseg.tsv",
    # Julich-Brain 3.1 细胞构筑图谱：左右半球各一个最大概率图（EBRAINS 公开存储），名称表取自 siibra 的配置
    "JulichBrainAtlas_3.1_207areas_MPM_lh_MNI152.nii.gz": JB + "JulichBrainAtlas_3.1_207areas_MPM_lh_MNI152.nii.gz",
    "JulichBrainAtlas_3.1_207areas_MPM_rh_MNI152.nii.gz": JB + "JulichBrainAtlas_3.1_207areas_MPM_rh_MNI152.nii.gz",
    "mni152-jba31-labelled.json": f"{GH}/FZJ-INM1-BDA/siibra-configurations/master/maps/mni152-jba31-labelled.json",
    "brodmann.nii.gz": f"{GH}/neurolabusc/MRIcron/master/Resources/templates/brodmann.nii.gz",
    # Brainnetome：体积版取自 DSI Studio 图谱库，表面版取自 Chinese HCP 仓库；行为域 / 范式画像在官网
    "Brainnectome.nii.gz": f"{GH}/frankyeh/data-atlas/main/human/Brainnectome.nii.gz",
    "Brainnectome.txt": f"{GH}/frankyeh/data-atlas/main/human/Brainnectome.txt",
    "fsaverage.BN_Atlas.32k_fs_LR.dlabel.nii": f"{GH}/ChineseHCP/CHCP/main/share/Jiang_BN_Atlas/BN_Atlas_freesurfer/fsaverage/fsaverage_LR32k/fsaverage.BN_Atlas.32k_fs_LR.dlabel.nii",
    # 体积版 HCP-MMP 来自 DSI Studio 的图谱仓库（ICBM152 2009a 空间；左 1–180，右 181–360）
    "HCP-MMP.nii.gz": f"{GH}/frankyeh/data-atlas/main/human/HCP-MMP.nii.gz",
    # Cole-Anticevic 网络划分：360 个 HCP-MMP 分区各属于 12 个网络中的哪一个（网页运行时读取）
    "cortex_parcel_network_assignments.txt": f"{GH}/ColeLab/ColeAnticevicNetPartition/master/cortex_parcel_network_assignments.txt",
    # HCP-MMP1.0 的官方来源是 BALSA（需登录）；这里用 Yale 公开仓库里的同一文件（git-lfs）
    MMP_NAME: "https://media.githubusercontent.com/media/ULJ-Yale/library/master/data/parcellations/glasser_parcellation/" + MMP_NAME,
}

# 图谱元数据。
#   dseg        体积标签文件（None = 只有表面版本）
#   names       分区名来源：tsv 文件 / txt（每行一个）/ "ba"（按数值生成）/ "cifti"（dlabel 的标签表）
#   value_offset  体积里的值 = 名称表 index + offset
#   remap       "swap180"：体积文件里左 1–180、右 181–360，而表面文件相反，统一成表面文件的编号
#   lr_offset   图谱不分左右时，把 x > 0 的体素加上这个偏移，拆成左右两个分区
#   surf        表面标签："native"（dlabel 文件，见 dlabel）/ "projected"（由体积投影）/ None
ATLASES = {
    "HOCPAL": dict(
        name="Harvard-Oxford 皮层（分左右，maxprob 25%）", short="Harvard-Oxford", kind="cortical",
        dseg=f"{MNI}_res-01_atlas-HOCPAL_desc-th25_dseg.nii.gz", names=f"{MNI}_atlas-HOCPAL_dseg.tsv",
        value_offset=1, surf="projected",
        citation="Desikan et al. 2006; Makris et al. 2006; Frazier et al. 2005; Goldstein et al. 2007",
        license="随 FSL 分发，条款见 FSL 许可；使用时从 TemplateFlow 读取"),
    "HOSPA": dict(
        name="Harvard-Oxford 皮层下（maxprob 25%）", short="HO 皮层下", kind="subcortical",
        dseg=f"{MNI}_res-01_atlas-HOSPA_desc-th25_dseg.nii.gz", names=f"{MNI}_atlas-HOSPA_dseg.tsv",
        skip=r"Background|Cerebral White Matter|Cerebral Cortex",
        citation="同 Harvard-Oxford 皮层图谱",
        license="随 FSL 分发，条款见 FSL 许可；使用时从 TemplateFlow 读取"),
    "Schaefer400": dict(
        name="Schaefer 2018（400 分区，7 网络）", short="Schaefer", kind="cortical",
        dseg=f"{MNI}_res-01_atlas-Schaefer2018_desc-400Parcels7Networks_dseg.nii.gz",
        names=f"{MNI}_atlas-Schaefer2018_desc-400Parcels7Networks_dseg.tsv",
        surf="native", dlabel="Schaefer2018_400Parcels_7Networks_order.dlabel.nii",
        citation="Schaefer et al. 2018, Cereb Cortex",
        license="MIT（CBIG 仓库）；使用时从 TemplateFlow / CBIG 读取"),
    "HCPMMP": dict(
        name="HCP-MMP 1.0（Glasser 360 分区）", short="HCP-MMP", kind="cortical",
        dseg="HCP-MMP.nii.gz", remap="swap180", names="cifti", surf="native", dlabel=MMP_NAME,
        surf_local="data/atlas/HCP-MMP1.32k_fs_LR.dlabel.nii",     # 按 HCP 开放数据条款随仓库分发
        note="表面版是原生数据；体积版是投到 ICBM152 2009a 模板上的近似版本（来自 DSI Studio 图谱库）",
        citation="Glasser et al. 2016, Nature",
        license="WU-Minn HCP 开放数据使用条款；表面文件随本仓库分发（条款见 docs/data/atlas/README.md）"),
    "Brainnetome": dict(
        name="Brainnetome（Fan 2016，246 分区）", short="Brainnetome", kind="mixed",
        dseg="Brainnectome.nii.gz", names="Brainnectome.txt", surf="native", dlabel="fsaverage.BN_Atlas.32k_fs_LR.dlabel.nii",
        surf_remap="mod210",      # 表面文件里右半球的编号 = 分区号 + 210
        bd_url="https://atlas.brainnetome.org/js/bnatlasviewer/BDf_FDR05.json",
        pc_url="https://atlas.brainnetome.org/js/bnatlasviewer/PCf_FDR05.json",
        note="210 个皮层分区 + 36 个皮层下分区；每个分区带 BrainMap 行为域和范式类别画像",
        citation="Fan et al. 2016, Cereb Cortex",
        license="Brainnetome Center：非商业使用，需署名并以相同方式共享；使用时从公开仓库和官网读取"),
    "Brodmann": dict(
        name="Brodmann 分区（MRIcron 模板）", short="Brodmann", kind="cortical",
        dseg="brodmann.nii.gz", names="ba", lr_offset=100, surf="projected",
        note="在单个模板脑上的近似划分，不是细胞构筑学实测；缺 BA12–16、31、33（13、31、33 另用其他图谱的分区近似）",
        citation="Rorden & Brett 2000（MRIcron）",
        license="随 MRIcron 分发（BSD）；使用时从 MRIcron 仓库读取"),
    "TianS4": dict(
        name="Melbourne 皮层下图谱（Tian 2020，Scale IV，54 分区）", short="Melbourne S4", kind="subcortical",
        dseg="Tian_Subcortex_S4_3T_1mm.nii.gz", names="Tian_Subcortex_S4_3T_label.txt", value_offset=1,
        citation="Tian et al. 2020, Nat Neurosci",
        license="Melbourne Subcortex Atlas License（可自由使用，需引用原文）；使用时从作者仓库读取"),
    "Julich": dict(
        name="Julich-Brain 3.1（细胞构筑图谱，207 区）", short="Julich-Brain", kind="mixed",
        dseg="JulichBrainAtlas_3.1_207areas_MPM_lh_MNI152.nii.gz", dseg_r="JulichBrainAtlas_3.1_207areas_MPM_rh_MNI152.nii.gz",
        r_offset=300, names="julich", surf="projected",
        note="基于 10 例尸检脑切片的细胞构筑概率图（最大概率版）；含海马亚区、杏仁核和丘脑核团、黑质、红核等。"
             "原图谱在 MNI152 2009c 非线性空间，与本项目模板有约 1–2 mm 偏差；皮层尚未全部覆盖",
        citation="Amunts et al. 2020, Science",
        license="CC BY-NC-SA 4.0；使用时从 EBRAINS 公开存储读取"),
    "Cerebellum": dict(
        name="小脑分叶（Diedrichsen 2009，SUIT）", short="小脑", kind="subcortical",
        dseg=f"{MNI}_res-01_atlas-Diedrichsen2009_dseg.nii.gz", names=f"{MNI}_res-01_atlas-Diedrichsen2009_dseg.tsv",
        note="28 个小叶分区（左、右、蚓部）和 6 个小脑深部核团",
        citation="Diedrichsen et al. 2009, NeuroImage; Diedrichsen et al. 2011",
        license="CC BY；使用时从 TemplateFlow 读取"),
    "ThalMIAL": dict(
        name="丘脑核团（Najdenovska 2018，7 组）", short="丘脑核团", kind="subcortical",
        dseg=f"{MNI09}_res-01_atlas-MIAL67ThalamicNuclei_dseg.nii.gz",
        names=f"{MNI09}_atlas-MIAL67ThalamicNuclei_dseg.tsv",
        note="原图谱在 MNI152NLin2009cAsym 空间，与本项目模板有约 1–2 mm 偏差",
        citation="Najdenovska et al. 2018, Sci Data",
        license="使用时从 TemplateFlow 读取"),
}

# TemplateFlow 的 HOCPAL TSV 漏掉了名称里带逗号 / 括号的分区（体积里 96 个值都在）。
# 这里按 FSL HarvardOxford-Cortical.xml 的顺序补全：左侧 index = 2i，右侧 = 2i + 1。
# read_names 会用 TSV 里现有的名称逐条核对这个列表。
HO_CORTICAL = [
    "Frontal Pole", "Insular Cortex", "Superior Frontal Gyrus", "Middle Frontal Gyrus",
    "Inferior Frontal Gyrus, pars triangularis", "Inferior Frontal Gyrus, pars opercularis",
    "Precentral Gyrus", "Temporal Pole",
    "Superior Temporal Gyrus, anterior division", "Superior Temporal Gyrus, posterior division",
    "Middle Temporal Gyrus, anterior division", "Middle Temporal Gyrus, posterior division",
    "Middle Temporal Gyrus, temporooccipital part",
    "Inferior Temporal Gyrus, anterior division", "Inferior Temporal Gyrus, posterior division",
    "Inferior Temporal Gyrus, temporooccipital part",
    "Postcentral Gyrus", "Superior Parietal Lobule",
    "Supramarginal Gyrus, anterior division", "Supramarginal Gyrus, posterior division", "Angular Gyrus",
    "Lateral Occipital Cortex, superior division", "Lateral Occipital Cortex, inferior division",
    "Intracalcarine Cortex", "Frontal Medial Cortex",
    "Juxtapositional Lobule Cortex (formerly Supplementary Motor Cortex)",
    "Subcallosal Cortex", "Paracingulate Gyrus",
    "Cingulate Gyrus, anterior division", "Cingulate Gyrus, posterior division",
    "Precuneous Cortex", "Cuneal Cortex", "Frontal Orbital Cortex",
    "Parahippocampal Gyrus, anterior division", "Parahippocampal Gyrus, posterior division",
    "Lingual Gyrus",
    "Temporal Fusiform Cortex, anterior division", "Temporal Fusiform Cortex, posterior division",
    "Temporal Occipital Fusiform Cortex", "Occipital Fusiform Gyrus",
    "Frontal Operculum Cortex", "Central Opercular Cortex", "Parietal Operculum Cortex",
    "Planum Polare", "Heschl's Gyrus (includes H1 and H2)", "Planum Temporale",
    "Supracalcarine Cortex", "Occipital Pole",
]


# ───────────────────────── fetch ─────────────────────────
def fetch(_args):
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        dst = RAW / name
        if dst.exists() and dst.stat().st_size > 1000:
            continue
        print("下载", name)
        with urllib.request.urlopen(url, timeout=120) as r, open(dst, "wb") as f:
            shutil.copyfileobj(r, f)
    print("完成：", RAW)


# ───────────────────────── 读取 ─────────────────────────
def template():
    img = nib.load(RAW / f"{MNI}_res-01_T1w.nii.gz")
    return img.shape, img.affine


def load_volume(aid):
    """读体积标签并重采样（最近邻）到模板网格；不分左右的图谱按 x 的正负拆开。"""
    from scipy import ndimage
    a = ATLASES[aid]
    shape, affine = template()
    img = nib.load(RAW / a["dseg"])
    vol = np.rint(np.asanyarray(img.dataobj)).astype(np.uint16)
    if a.get("dseg_r"):           # 左右半球分成两个文件：右半球的编号加上偏移后并进来
        r = np.rint(np.asanyarray(nib.load(RAW / a["dseg_r"]).dataobj)).astype(np.uint16)
        vol = np.where((vol == 0) & (r > 0), r + a["r_offset"], vol).astype(np.uint16)
    if img.shape != shape or not np.allclose(img.affine, affine):
        m = np.linalg.inv(img.affine) @ affine           # 模板体素 → 源体素
        vol = ndimage.affine_transform(vol, m[:3, :3], offset=m[:3, 3], output_shape=shape, order=0)
    if a.get("remap") == "swap180":
        vol = np.where(vol == 0, 0, np.where(vol <= 180, vol + 180, vol - 180)).astype(np.uint16)
    if a.get("lr_offset"):
        x = np.arange(shape[0]) + affine[0, 3]
        right = (x > 0)[:, None, None] & (vol > 0)
        vol[right] += a["lr_offset"]
    return vol


def load_surface():
    return {h: nib.load(RAW / f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii").darrays[0].data.astype(np.float32)
            for h in "LR"}


def read_dlabel(name, colors=False):
    """返回 (全顶点标签 uint16[2*NVERT]，{key: 名称})。内侧壁没有数据的顶点为 0。"""
    c = nib.load(RAW / name)
    data = np.rint(np.asanyarray(c.dataobj)[0]).astype(int)
    out = np.zeros(2 * NVERT, dtype=np.uint16)
    for struct, sl, sub in c.header.get_axis(1).iter_structures():
        out[(0 if "LEFT" in struct else NVERT) + sub.vertex] = data[sl]
    table = c.header.get_axis(0).label[0]
    if colors:
        return out, {k: v for k, v in table.items() if k}
    return out, {k: v[0] for k, v in table.items() if k}


def surface_projected(vol, affine, pts, max_dist=3.0):
    """把体积标签采样到表面顶点：取最近的有标签体素（≤ max_dist mm）。"""
    from scipy import ndimage
    dist, idx = ndimage.distance_transform_edt(vol == 0, return_indices=True)
    inv = np.linalg.inv(affine)
    out = []
    for h in "LR":
        ijk = np.clip(np.rint(nib.affines.apply_affine(inv, pts[h])).astype(int), 0, np.array(vol.shape) - 1)
        i, j, k = ijk.T
        lab = vol[idx[0][i, j, k], idx[1][i, j, k], idx[2][i, j, k]].copy()
        lab[dist[i, j, k] > max_dist] = 0
        out.append(lab)
    return np.concatenate(out).astype(np.uint16)


JULICH_DESC = {}


def read_names(aid, present):
    """返回 [(id, 显示名, 基础名, 半球)]。基础名用于术语匹配，不含左右。"""
    a = ATLASES[aid]
    src, off = a["names"], a.get("value_offset", 0)
    out = []
    if src == "ba":
        for v in sorted(present):
            n, h = (v - a["lr_offset"], "R") if v > a["lr_offset"] else (v, "L")
            out.append((v, f"BA{n} ({h})", f"BA{n}", h))
    elif src == "cifti":
        _, table = read_dlabel(a["dlabel"])
        for k, n in sorted(table.items()):
            m = re.fullmatch(r"([LR])_(.+)_ROI", n)
            out.append((k, f"{m.group(2)} ({m.group(1)})", m.group(2), m.group(1)))
    elif src == "julich":
        idx = json.loads((RAW / "mni152-jba31-labelled.json").read_text())["indices"]
        rows = []
        for full, v in idx.items():
            n, side = full.rsplit(" - ", 1)
            m = re.fullmatch(r"(.+?) \((.+)\)", n)
            if "GapMap" in n:                 # GapMap 是尚未定界皮层的填充区，不算分区
                continue
            rows.append((v[0]["label"] + (a["r_offset"] if side.startswith("right") else 0), m.group(1), m.group(2), side[0].upper()))
        dup = {s for s in {r[1] for r in rows} if len({r[2] for r in rows if r[1] == s}) > 1}       # 如 CM：杏仁核 / 丘脑各一个
        for i, short, desc, h in sorted(rows):
            base = f"{short} {desc.split(',')[0]}" if short in dup else short
            JULICH_DESC[i] = desc
            out.append((i, f"{base} ({h})", base, h))
    elif src == "Brainnectome.txt":
        for line in (RAW / src).read_text().splitlines():
            i, n = line.split()[:2]
            if m := re.fullmatch(r"(.+)_([LR])", n):
                out.append((int(i), f"{m.group(1)} ({m.group(2)})", m.group(1), m.group(2)))
    elif src.endswith(".txt"):
        for i, n in enumerate((RAW / src).read_text().split()):
            m = re.fullmatch(r"(.+)-([lr])h", n)
            h = m.group(2).upper()
            out.append((i + off, f"{m.group(1)} ({h})", m.group(1), h))
    else:
        with open(RAW / src, newline="") as f:
            rows = [(int(r["index"]), r["name"].strip()) for r in csv.DictReader(f, delimiter="\t")]
        if aid == "HOCPAL":
            full = {2 * i + s: f"{side} {n}" for i, n in enumerate(HO_CORTICAL) for s, side in enumerate(("Left", "Right"))}
            bad = [(i, n, full.get(i)) for i, n in rows if full.get(i) != n]
            assert not bad, f"HO_CORTICAL 与 TSV 不一致：{bad}"
            rows = sorted(full.items())
        if aid == "Schaefer400":
            # TemplateFlow 的 TSV 是旧版命名；编号顺序相同，统一用 CBIG 当前命名
            _, new = read_dlabel(a["dlabel"])
            for i, n in rows:
                assert new[i].split("_")[1:3] == n.split("_")[1:3], (n, new[i])
            rows = [(i, new[i]) for i, _ in rows]
        for i, n in rows:
            if a.get("skip") and re.search(a["skip"], n):
                continue
            n = n.replace("Ventrical", "Ventricle")
            if m := re.fullmatch(r"(Left|Right|Vermis)_(.+)", n):         # 小脑：Left_CrusI、Vermis_VI、Right_Dentate
                lob = m.group(2).replace("I_IV", "I–IV").replace("CrusII", "Crus II").replace("CrusI", "Crus I")
                base = lob if lob.startswith("Crus") else f"{lob} nucleus" if lob[0] in "DF" or lob == "Interposed" else f"Lobule {lob}"
                if m.group(1) == "Vermis":
                    out.append((i + off, f"Vermis {lob}", f"Vermis {lob}", None))
                else:
                    out.append((i + off, f"{base} ({m.group(1)[0]})", base, m.group(1)[0]))
                continue
            if m := re.fullmatch(r"(Left|Right) (.*)", n):
                out.append((i + off, n, m.group(2), m.group(1)[0]))
            elif m := re.fullmatch(r"thal-([lr])h-(.*)", n):
                base = m.group(2).replace("-", " ")
                out.append((i + off, f"{base} ({m.group(1).upper()})", base, m.group(1).upper()))
            elif "_LH_" in n or "_RH_" in n:
                out.append((i + off, n, n, "L" if "_LH_" in n else "R"))
            else:
                out.append((i + off, n, n, None))
    return out


def read_atlas(aid, pts):
    """返回 (体积标签或 None, 表面标签或 None, parcels)。"""
    a = ATLASES[aid]
    shape, affine = template()
    vol = load_volume(aid) if a["dseg"] else None
    surf = None
    if a.get("surf") == "native":
        surf, _ = read_dlabel(a["dlabel"])
        if a.get("surf_remap") == "mod210":
            surf = np.where(surf > 210, surf - 210, surf).astype(np.uint16)
    elif a.get("surf") == "projected":
        cort = vol
        if a["names"] == "julich":            # 只把皮层分区（Area …）投到表面
            names = {i: b for i, _, b, _ in read_names(aid, set())}
            deep = np.array([i for i, b in names.items() if not b.startswith("Area ")])
            cort = np.where(np.isin(vol, deep), 0, vol)
        surf = surface_projected(cort, affine, pts)
    present = set(np.unique(vol if vol is not None else surf).tolist()) - {0}
    allpts = np.vstack([pts["L"], pts["R"]])
    parcels = []
    for pid, name, base, hemi in read_names(aid, present):
        if pid not in present:
            print(f"  ! {aid} 分区 {pid} {name} 没有数据，跳过")
            continue
        p = dict(id=pid, name=name, base=base, hemi=hemi)
        if vol is not None:
            ijk = np.argwhere(vol == pid)
            # 质心可能落在分区外（弯曲的结构），c 取离质心最近的分区内体素
            near = ijk[np.argmin(((ijk - ijk.mean(0)) ** 2).sum(1))]
            cen, c, p["vol"] = nib.affines.apply_affine(affine, ijk.mean(0)), nib.affines.apply_affine(affine, near), len(ijk)
        else:
            xyz = allpts[surf == pid]
            cen, p["vol"] = xyz.mean(0), 0
            c = xyz[np.argmin(((xyz - cen) ** 2).sum(1))]
        p["c"] = [round(float(v), 1) for v in c]
        p["centroid"] = [round(float(v), 1) for v in cen]
        if surf is not None:
            p["nvert"] = int((surf == pid).sum())
            if a["kind"] == "mixed" and (p["nvert"] == 0 if a["names"] != "julich" else not base.startswith("Area ")):
                p["sub"] = True          # 混合图谱里的皮层下分区
        if pid in JULICH_DESC and a["names"] == "julich":
            p["desc"] = JULICH_DESC[pid]
        parcels.append(p)
    return vol, surf, parcels


# ───────────────────────── 术语 ─────────────────────────
def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def akey(alias):
    """别名查重用的键：短名称区分大小写（PF ≠ pf），长名称不区分。"""
    return alias if len(alias) <= 4 else alias.lower()


def pdef(aid, ids, type_="exact", label="", note="", source=""):
    return dict(kind="parcels", atlas=aid, ids=sorted(set(ids)), type=type_, label=label, note=note, source=source)


class Terms:
    def __init__(self):
        self.terms, self.index = [], {}

    def add(self, name, aliases, defs, auto=False, caution=""):
        """新增术语；如果名称或别名已被占用，把定义并进那个术语（一个术语多个并列定义）。"""
        names = [name, *aliases]
        hit = next((self.index[akey(n)] for n in names if akey(n) in self.index), None)
        if hit is None:
            hit = dict(id=slug(name), name=name, aliases=[], defs=[])
            if auto:
                hit["auto"] = True
            self.terms.append(hit)
        if caution:
            hit["caution"] = caution
        have = {akey(hit["name"]), *(akey(a) for a in hit["aliases"])}
        for n in names:
            if akey(n) not in have:
                hit["aliases"].append(n)
                have.add(akey(n))
            self.index.setdefault(akey(n), hit)
        for d in defs:      # 同一图谱、同一组分区的定义不重复添加
            same = [e for e in hit["defs"] if e["kind"] == d["kind"] == "parcels" and e["atlas"] == d["atlas"] and e["ids"] == d["ids"]]
            if not same:
                hit["defs"].append(d)


def bare_ok(base):
    """分区名能否不带 “area” 前缀直接在文中匹配：纯数字和一两个字母的名称太容易误判。"""
    return len(base) >= 2 and bool(re.search(r"\d", base)) and bool(re.search(r"[A-Za-z]", base)) or \
        (len(base) >= 3 and not base.isdigit())


def build_terms(P):
    T = Terms()
    with open(ROOT / "terms.toml", "rb") as f:
        raw = tomllib.load(f)["term"]
    for t in raw:
        defs = []
        for d in t["def"]:
            if "sphere" in d:
                x = d["sphere"][0]
                defs.append(dict(kind="sphere", center=d["sphere"], radius=d.get("radius", 10),
                                 hemi="L" if x < 0 else "R" if x > 0 else None, type="sphere",
                                 label=d.get("label", ""), note=d.get("note", ""), source=d.get("source", "")))
                continue
            ids = []
            for pat in d["match"]:
                hit = [p["id"] for p in P[d["atlas"]] if re.search(pat, p["base"])]
                if not hit:
                    raise SystemExit(f"术语 {t['name']}：{d['atlas']} 中没有分区匹配 {pat!r}")
                ids += hit
            defs.append(pdef(d["atlas"], ids, d["type"], d.get("label", ""), d.get("note", ""), d.get("source", "")))
        T.add(t["name"], t.get("aliases", []), defs, caution=t.get("caution", ""))

    def groups(aid):
        g = {}
        for p in P[aid]:
            g.setdefault(p["base"], []).append(p["id"])
        return g

    # Brodmann 区：BA46 / BA 46 / Brodmann area 46 / area 46
    mmp = groups("HCPMMP")
    for base, ids in groups("Brodmann").items():
        n = base[2:]
        T.add(f"Brodmann area {n}", [f"BA{n}", f"BA {n}", f"Brodmann {n}", f"area {n}"], [pdef("Brodmann", ids)], auto=True)
        # HCP-MMP 中以这个编号命名的分区（如 8Av、9-46d、p32），作为该 Brodmann 区的另一种近似
        sub = {b: i for b, i in mmp.items()
               if (m := re.fullmatch(r"[adpsiv]?(\d+)(?:-(\d+))?[A-Za-z]*", b)) and n in m.groups() and b != n}
        if sub:
            T.add(f"Brodmann area {n}", [], [pdef("HCPMMP", sum(sub.values(), []), "approx",
                  label="、".join(sorted(sub)), note=f"HCP-MMP 中以 {n} 命名的分区")])

    # HCP-MMP 分区名；纯数字和一两个字母的名称只在带 “area” 前缀时匹配
    for base, ids in mmp.items():
        aliases = [f"area {base}", f"{base} area"] + ([base] if bare_ok(base) else [])
        T.add(aliases[-1] if bare_ok(base) else f"area {base}", aliases, [pdef("HCPMMP", ids, label=f"{base} 分区")], auto=True)
    # 亚区合并：8Av + 8Ad → 8A，8BL + 8BM → 8B，7AL + 7Am → 7A …
    fam = {}
    for base in mmp:
        if m := re.fullmatch(r"(\d+[A-Z])[A-Za-z]+", base):
            fam.setdefault(m.group(1), []).append(base)
    for k, members in fam.items():
        if len(members) > 1:
            T.add(f"area {k}", [k, f"{k} area"], [pdef("HCPMMP", sum((mmp[b] for b in members), []),
                  label="、".join(sorted(members)), note=f"HCP-MMP 中 {k} 的亚区合并")], auto=True)

    # Brainnetome 分区名（A8m、A9/46d、rHipp …）；太短或纯字母的加 “BN ” 前缀
    for base, ids in groups("Brainnetome").items():
        ok = bare_ok(base) and bool(re.search(r"[a-z]", base)) and bool(re.search(r"[A-Z0-9]", base))
        T.add(base if ok else f"BN {base}", [f"BN {base}"], [pdef("Brainnetome", ids, label=f"{base} 分区")], auto=True)

    # Julich-Brain：Area 33、CA1、STN …；两个字母以内的核团名加 “JB ” 前缀，单独出现时按弱别名处理
    for base, ids in groups("Julich").items():
        ok = bare_ok(base) and len(base) >= 3
        T.add(base if ok else f"JB {base}", [f"JB {base}"], [pdef("Julich", ids, label=f"{base} 分区")], auto=True)

    # 其余图谱：分区名直接成为术语
    for aid in ("HOCPAL", "HOSPA", "TianS4", "ThalMIAL", "Cerebellum"):
        for base, ids in groups(aid).items():
            short = re.sub(r" \(.*\)", "", base)
            T.add(short, [], [pdef(aid, ids)], auto=True)

    # 太短、不能直接匹配的分区名（46、PF、H、A1 …）记成“弱别名”：文中单独出现时也列出来，但提示可能不是它
    for t in T.terms:
        weak = [d["label"][:-3] for d in t["defs"]
                if d["kind"] == "parcels" and d["atlas"] in ("HCPMMP", "Brainnetome", "Julich") and d["label"].endswith(" 分区")]
        have = {t["name"], *t["aliases"]}
        weak = sorted({w for w in weak if w not in have})
        if weak:
            t["weak"] = weak
    return T.terms


# HCP-MMP 的 22 个区组（Glasser 2016 补充材料的分组；这里取自公开整理表 HCP-MMP1_UniqueRegionList.csv，
# 个别分区的归属可能与原文略有出入）
HCP_SECTIONS = {
    "Primary Visual": "V1",
    "MT+ Complex and Neighboring Visual Areas": "MST LO1 LO2 MT PH V4t FST V3CD LO3",
    "Dorsal Stream Visual": "V6 V3A V7 IPS1 V3B V6A",
    "Early Visual": "V2 V3 V4",
    "Ventral Stream Visual": "V8 FFC PIT VMV1 VMV3 VMV2 VVC",
    "Somatosensory and Motor": "4 3b 1 2 3a",
    "Premotor": "FEF PEF 55b 6d 6v 6r 6a",
    "Posterior Cingulate": "RSC POS2 PCV 7m POS1 23d v23ab d23ab 31pv ProS DVT 31pd 31a",
    "Early Auditory": "A1 52 RI PFcm PBelt MBelt LBelt",
    "Temporo-Parieto-Occipital Junction": "PSL STV TPOJ1 TPOJ2 TPOJ3",
    "Dorsolateral Prefrontal": "SFL 8Av 8Ad 8BL 9p 8C p9-46v 46 a9-46v 9-46d 9a i6-8 s6-8",
    "Superior Parietal": "7Pm 7AL 7Am 7Pl 7PC LIPv VIP MIP LIPd AIP",
    "Paracentral Lobular and Mid Cingulate": "5m 5mv 23c 5L 24dd 24dv SCEF 6ma 6mp",
    "Anterior Cingulate and Medial Prefrontal": "p24pr 33pr a24pr p32pr a24 d32 8BM p32 10r 9m 10v 25 s32 pOFC a32pr p24",
    "Orbital and Polar Frontal": "47m 10d a10p 10pp 11l 13l OFC 47s p10p",
    "Inferior Frontal": "44 45 47l a47r IFJa IFJp IFSp IFSa p47r",
    "Posterior Opercular": "43 OP4 OP1 OP2-3 FOP1",
    "Insular and Frontal Opercular": "PoI2 FOP4 MI Pir AVI AAIC FOP3 FOP2 PoI1 Ig FOP5 PI",
    "Auditory Association": "TA2 STGa A5 STSda STSdp STSvp A4 STSva",
    "Inferior Parietal": "PFt PGp IP2 IP1 IP0 PFop PF PFm PGi PGs",
    "Medial Temporal": "EC PreS H PeEc PHA1 PHA3 TF PHA2",
    "Lateral Temporal": "TGd TE1a TE1p TE2a TE2p PHT TGv TE1m",
}


# ───────────────────────── 网络归属 ─────────────────────────
# Yeo 7 网络：Schaefer 分区名里的网络缩写 → 词典里的术语名（terms.toml）
YEO7 = {
    "Vis": "Visual network", "SomMot": "Somatomotor network", "DorsAttn": "Dorsal attention network",
    "SalVentAttn": "Salience / ventral attention network", "Limbic": "Limbic network",
    "Cont": "Frontoparietal control network", "Default": "Default mode network",
}
# Cole-Anticevic 12 网络的编号（network_labelfile.txt）
COLE12 = {1: "Visual1", 2: "Visual2", 3: "Somatomotor", 4: "Cingulo-Opercular", 5: "Dorsal-attention", 6: "Language",
          7: "Frontoparietal", 8: "Auditory", 9: "Default", 10: "Posterior-Multimodal", 11: "Ventral-Multimodal",
          12: "Orbito-Affective"}


def yeo_overlap(P, S):
    """每个皮层分区落在 Yeo 7 网络各占多少（按 fs_LR 顶点数，用 Schaefer 400 的网络标签）。"""
    net_of = {p["id"]: p["name"].split("_")[2] for p in P["Schaefer400"]}
    keys = list(YEO7)
    vnet = np.array([keys.index(net_of[v]) + 1 if v in net_of else 0 for v in range(int(S["Schaefer400"].max()) + 1)])[S["Schaefer400"]]
    for aid, surf in S.items():
        if surf is None:
            continue
        for p in P[aid]:
            c = np.bincount(vnet[surf == p["id"]], minlength=len(keys) + 1)[1:]
            if c.sum():
                pct = 100 * c / c.sum()
                p["yeo"] = [[keys[i], int(round(pct[i]))] for i in np.argsort(-pct) if pct[i] >= 10]


def yeo17_overlap(P, S):
    """同上，Yeo 17 网络：用 Schaefer 400（17 网络版）在 fs_LR 上的网络标签。返回 {缩写: 颜色}（取自标签文件）。"""
    surf, table = read_dlabel("Schaefer2018_400Parcels_17Networks_order.dlabel.nii", colors=True)
    keys, color = [], {}
    for k in sorted(table):
        name, rgba = table[k]
        n = name.split("_")[2]
        if n not in color:
            keys.append(n)
            color[n] = "#%02x%02x%02x" % tuple(int(round(255 * c)) for c in rgba[:3])
    lut = np.zeros(int(surf.max()) + 1, dtype=int)
    for k in table:
        lut[k] = keys.index(table[k][0].split("_")[2]) + 1
    vnet = lut[surf]
    for aid, sf in S.items():
        if sf is None:
            continue
        for p in P[aid]:
            c = np.bincount(vnet[sf == p["id"]], minlength=len(keys) + 1)[1:]
            if c.sum():
                pct = 100 * c / c.sum()
                p["yeo17"] = [[keys[i], int(round(pct[i]))] for i in np.argsort(-pct) if pct[i] >= 5]
    return color


# ───────────────────────── build ─────────────────────────
def build(_args):
    OUT.mkdir(parents=True, exist_ok=True)
    shape, affine = template()
    pts = load_surface()
    atlases, P, S = [], {}, {}
    for aid, a in ATLASES.items():
        vol, surf, parcels = read_atlas(aid, pts)
        P[aid], S[aid] = parcels, surf
    yeo_overlap(P, S)
    yeo17_color = yeo17_overlap(P, S)
    sect_of = {r.lower(): k for k, v in HCP_SECTIONS.items() for r in v.split()}      # 两处大小写写法不同（7Pl / 7PL）
    assert len(sect_of) == 180
    for p in P["HCPMMP"]:
        p["sect"] = sect_of[p["base"].lower()]
    for aid, a in ATLASES.items():
        parcels, surf = P[aid], S[aid]
        msg = f"图谱 {aid}：{len(parcels)} 个分区"
        if surf is not None:
            msg += f"；表面 {(surf > 0).mean():.0%} 顶点有标签，无顶点的分区 {sum(p['nvert'] == 0 for p in parcels)} 个"
        print(msg)
        # 网页不打包图谱：只记下下载地址，浏览器打开时在线读取
        atlases.append(dict(
            id=aid, name=a["name"], short=a["short"], kind=a["kind"], note=a.get("note", ""),
            citation=a["citation"], license=a["license"],
            vol_url=FILES[a["dseg"]] if a["dseg"] else None, lr_offset=a.get("lr_offset", 0), remap=a.get("remap", ""),
            net_url=FILES["cortex_parcel_network_assignments.txt"] if aid == "HCPMMP" else None,
            vol_url_r=FILES[a["dseg_r"]] if a.get("dseg_r") else None, r_offset=a.get("r_offset", 0),
            bd_url=a.get("bd_url"), pc_url=a.get("pc_url"), surf_remap=a.get("surf_remap", ""),
            surf_method=a.get("surf"), surf_url=(a.get("surf_local") or FILES[a["dlabel"]]) if a.get("surf") == "native" else None,
            parcels=[{k: v for k, v in p.items() if k != "base"} for p in parcels]))

    # 空白 mask 体积和全零顶点层：查看器把选中的区域画在上面（自己生成的，不含第三方数据）
    nib.save(nib.Nifti1Image(np.zeros(shape, np.uint8), affine), OUT / "blank.nii.gz")
    for h in "LR":
        g = nib.GiftiImage(darrays=[nib.gifti.GiftiDataArray(
            np.zeros(NVERT, np.float32), intent="NIFTI_INTENT_SHAPE", datatype="NIFTI_TYPE_FLOAT32")])
        nib.save(g, OUT / f"zeros_{h}.shape.gii")

    terms = build_terms(P)
    # 英文版：中文的名称 / 说明按 scripts/en.py 查表，写进 *_en 字段
    sys.path.insert(0, str(Path(__file__).parent))
    from en import to_en
    missing = []
    def add_en(obj, keys):
        for k in keys:
            e = to_en(obj.get(k))
            if e is False:
                missing.append(obj[k])
            elif e:
                obj[k + "_en"] = e
    for a in atlases:
        add_en(a, ("name", "short", "note", "citation", "license"))
    for t in terms:
        add_en(t, ("caution",))
        for d in t["defs"]:
            add_en(d, ("label", "note", "source"))
    if missing:
        print("  ! 这些说明还没有英文（scripts/en.py）：", *sorted(set(missing)), sep="\n    ")
    dic = dict(
        space=dict(volume="MNI152NLin6Asym", res_mm=1, shape=list(shape),
                   affine=np.asarray(affine).tolist(), surface="fsLR 32k (midthickness)", nvert_hemi=NVERT),
        sources=dict(t1=FILES[f"{MNI}_res-01_T1w.nii.gz"],
                     surf={h: FILES[f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii"] for h in "LR"}),
        networks=dict(yeo7=YEO7, cole12=COLE12, yeo17=yeo17_color), atlases=atlases, terms=terms)
    (OUT / "dictionary.json").write_text(json.dumps(dic, ensure_ascii=False, separators=(",", ":")))
    print(f"词典：{len(terms)} 个术语（人工 {sum(not t.get('auto') for t in terms)}），"
          f"{sum(len(a['parcels']) for a in atlases)} 个图谱分区 → {OUT}")


# ───────────────────────── 纤维束 ─────────────────────────
HCP1065 = "https://github.com/frankyeh/data-atlas/releases/download/hcp1065/hcp1065_avg_tracts_tt.zip"
TRACT_NAMES = {
    "AF": "Arcuate Fasciculus", "C_FPH": "Cingulum (Frontal–Parahippocampal)", "C_FP": "Cingulum (Frontal–Parietal)",
    "C_PHP": "Cingulum (Parahippocampal–Parietal)", "C_PH": "Cingulum (Parahippocampal)", "C_PO": "Cingulum (Parolfactory)",
    "EMC": "Extreme Capsule", "FAT": "Frontal Aslant Tract", "IFOF": "Inferior Fronto-Occipital Fasciculus",
    "ILF": "Inferior Longitudinal Fasciculus", "MdLF": "Middle Longitudinal Fasciculus", "PAT": "Parietal Aslant Tract",
    "SLF1": "Superior Longitudinal Fasciculus I", "SLF2": "Superior Longitudinal Fasciculus II",
    "SLF3": "Superior Longitudinal Fasciculus III", "UF": "Uncinate Fasciculus", "VOF": "Vertical Occipital Fasciculus",
    "CB": "Cerebellum", "ICP": "Inferior Cerebellar Peduncle", "MCP": "Middle Cerebellar Peduncle",
    "SCP": "Superior Cerebellar Peduncle", "V": "Vermis", "AC": "Anterior Commissure", "CC": "Corpus Callosum",
    "AR": "Acoustic Radiation", "CBT": "Corticobulbar Tract", "CPT_F": "Corticopontine Tract (Frontal)",
    "CPT_O": "Corticopontine Tract (Occipital)", "CPT_P": "Corticopontine Tract (Parietal)", "CST": "Corticospinal Tract",
    "CS_A": "Corticostriatal Tract (Anterior)", "CS_P": "Corticostriatal Tract (Posterior)",
    "CS_S": "Corticostriatal Tract (Superior)", "DRTT": "Dentatorubrothalamic Tract", "F": "Fornix",
    "ML": "Medial Lemniscus", "OR": "Optic Radiation", "RST": "Reticulospinal Tract",
    "TR_A": "Thalamic Radiation (Anterior)", "TR_P": "Thalamic Radiation (Posterior)", "TR_S": "Thalamic Radiation (Superior)",
}
TRACT_K = 24        # 每条流线重采样成多少个点
TRACT_N = 300       # 每个纤维束最多保留多少条流线（胼胝体多留一些）


def read_tt(raw):
    """读 DSI Studio 的 TinyTrack（.tt.gz）：返回 MNI 毫米坐标的流线列表。"""
    import gzip, io
    import scipy.io as sio
    m = sio.loadmat(io.BytesIO(gzip.decompress(raw)))
    T = m["trans_to_mni"].reshape(4, 4).astype(float)
    buf = m["track"].astype(np.uint8).tobytes()
    out, i = [], 0
    while i < len(buf):
        n = int.from_bytes(buf[i:i + 4], "little")          # 坐标个数 = 点数 × 3
        first = np.frombuffer(buf, "<i4", 3, i + 4)
        delta = np.frombuffer(buf, "i1", n - 3, i + 16).reshape(-1, 3)
        pts = np.vstack([first, first + np.cumsum(delta, axis=0)]) / 32.0
        out.append(pts @ T[:3, :3].T + T[:3, 3])
        i += n + 13
    return out


# 束—分区概率表（Yeh 2022 的 tract-to-region connectome）：列名 → 本项目的纤维束编号
T2R_URL = "https://github.com/frankyeh/data-atlas/releases/download/hcp1065/tract_to_region_connectome_MMP.xlsx"
T2R_COLS = {"FAT": "FAT", "AF": "AF", "PTAT": "PAT", "MdLF": "MdLF", "SLF_III": "SLF3", "SLF_II": "SLF2", "SLF_I": "SLF1",
            "C_FP": "C_FP", "C_FPH": "C_FPH", "C_PHP": "C_PHP", "C_PH": "C_PH", "ILF": "ILF", "IFOF": "IFOF", "UF": "UF",
            "VOF": "VOF", "CST": "CST", "CBT": "CBT", "CStr_A": "CS_A", "CStr_P": "CS_P", "CStr_S": "CS_S",
            "CTh_A": "TR_A", "CTh_P": "TR_P", "CTh_S": "TR_S", "OR": "OR", "F": "F"}      # C_R 在束图谱里没有对应文件


def read_xlsx(path):
    """读 xlsx 的第一张表（只用标准库）。"""
    import zipfile
    import xml.etree.ElementTree as ET
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(path)
    ss = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(ns + "si")]
    rows = []
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(ns + "row"):
        row = {}
        for c in r.findall(ns + "c"):
            v = c.find(ns + "v")
            if v is not None:
                n = 0
                for ch in re.match(r"[A-Z]+", c.get("r")).group(0):
                    n = n * 26 + ord(ch) - 64
                row[n - 1] = ss[int(v.text)] if c.get("t") == "s" else float(v.text)
        rows.append([row.get(i) for i in range(max(row) + 1)] if row else [])
    return rows


def tract_regions():
    """束—分区概率表 → docs/data/tract_regions.json：每个 HCP-MMP 分区连到同侧各条束的人群概率（百分数）。"""
    src = RAW / "hcp1065" / "tract_to_region_connectome_MMP.xlsx"
    if not src.exists():
        with urllib.request.urlopen(T2R_URL, timeout=120) as r, open(src, "wb") as f:
            shutil.copyfileobj(r, f)
    rows = read_xlsx(src)
    assert rows[0][1] == "LEFT" and rows[0][27] == "RIGHT" and rows[1][1:27] == rows[1][27:53]
    cols = rows[1][1:27]
    keep = [i for i, c in enumerate(cols) if c in T2R_COLS]
    name = lambda v: str(int(v)) if isinstance(v, float) else v
    regions = {}
    for r in rows[2:]:
        r = r + [0.0] * (53 - len(r))
        regions[name(r[0]).lower()] = {h: [round(100 * (r[1 + o + i] or 0)) for i in keep] for h, o in (("L", 0), ("R", 26))}
    assert len(regions) == 180
    out = dict(tracts=[T2R_COLS[cols[i]] for i in keep], regions=regions,
               source="Tract-to-region connectome (Yeh 2022, Nat Commun)，HCP-MMP 分区；CC BY-SA 4.0",
               note="数值是人群概率（%）：1065 名 HCP 被试中，该束连到该分区的比例；只含同侧的联络和投射纤维")
    (OUT / "tract_regions.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"束—分区概率表：{len(regions)} 个分区 × {len(keep)} 条束 → {OUT / 'tract_regions.json'}")


def tracts(_args):
    """把 HCP-1065 群体纤维束图谱（Yeh 2022，CC BY-SA 4.0）抽稀成网页用的小文件。"""
    import zipfile
    src = RAW / "hcp1065" / "tt.zip"
    if not src.exists():
        src.parent.mkdir(parents=True, exist_ok=True)
        print("下载 HCP-1065 纤维束图谱（约 150 MB）")
        with urllib.request.urlopen(HCP1065, timeout=600) as r, open(src, "wb") as f:
            shutil.copyfileobj(r, f)
    tract_regions()
    rng = np.random.default_rng(1065)
    z = zipfile.ZipFile(src)
    bundles, chunks, start = [], [], 0
    for name in sorted(z.namelist()):
        if not name.endswith(".tt.gz") or name.startswith("cranial"):
            continue
        group, stem = name.split("/")[0], name.split("/")[1][:-6]
        base, hemi = (stem[:-2], stem[-1]) if stem[-2:] in ("_L", "_R") else (stem, None)
        sl = read_tt(z.read(name))
        keep = min(len(sl), TRACT_N * (3 if base == "CC" else 1))
        pick = rng.choice(len(sl), keep, replace=False)
        arr = np.empty((keep, TRACT_K, 3), np.float32)
        for j, i in enumerate(pick):
            p = sl[i]
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            t = np.linspace(0, d[-1], TRACT_K)
            arr[j] = np.stack([np.interp(t, d, p[:, c]) for c in range(3)], axis=1)
        chunks.append(arr)
        bundles.append(dict(id=stem, name=TRACT_NAMES[base], hemi=hemi, group=group, start=start, count=keep, total=len(sl)))
        start += keep
        print(f"  {stem:8s} {len(sl):6d} → {keep}")
    allpts = np.concatenate(chunks)
    np.rint(allpts * 10).astype("<i2").tofile(OUT / "tracts.bin")       # 0.1 mm 精度
    meta = dict(points_per_streamline=TRACT_K, scale=0.1, n=int(start), bundles=bundles,
                source="HCP-1065 Population-Averaged Tractography Atlas (Yeh 2022, Nat Commun)",
                license="CC BY-SA 4.0；数据源自 Human Connectome Project（WU-Minn HCP 开放数据使用条款）",
                note="每个纤维束随机抽取部分流线并重采样，仅用于示意")
    (OUT / "tracts.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    print(f"共 {start} 条流线，{len(bundles)} 个纤维束 → {OUT / 'tracts.bin'}（{(OUT / 'tracts.bin').stat().st_size / 1e6:.1f} MB）")


# ───────────────────────── export ─────────────────────────
def find_term(dic, q):
    q = q.strip()
    for t in dic["terms"]:
        if akey(q) in {akey(t["name"]), *(akey(a) for a in t["aliases"])}:
            return t
    raise SystemExit(f"词典里没有术语：{q}")


def export(args):
    dic = json.loads((OUT / "dictionary.json").read_text())
    t = find_term(dic, args.term)
    affine = np.array(dic["space"]["affine"])
    shape = tuple(dic["space"]["shape"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for n, d in enumerate(t["defs"], 1):
        if d["kind"] == "sphere":
            xyz = nib.affines.apply_affine(affine, np.indices(shape).reshape(3, -1).T)
            mask = (((xyz - np.array(d["center"])) ** 2).sum(1) <= d["radius"] ** 2).reshape(shape)
            tag = "sphere_" + "_".join(str(v) for v in d["center"])
        else:
            a = next(a for a in dic["atlases"] if a["id"] == d["atlas"])
            if not a["vol_url"]:
                print(f"（跳过定义 {n}：{a['short']} 只有表面版本，没有体积 mask）")
                continue
            ids = [p["id"] for p in a["parcels"]
                   if p["id"] in d["ids"] and (not args.hemi or p["hemi"] in (args.hemi, None))]
            mask = np.isin(load_volume(d["atlas"]), ids)
            tag = d["atlas"]
        hemi = f"_hemi-{args.hemi}" if args.hemi and d["kind"] != "sphere" else ""
        path = out / f"{t['id']}{hemi}_def-{n}_{tag}_{d['type']}_space-MNI152NLin6Asym.nii.gz"
        nib.save(nib.Nifti1Image(mask.astype(np.uint8), affine), path)
        print(f"{path.name}  {int(mask.sum())} mm³  [{d['type']}] {d.get('note', '')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch").set_defaults(fn=fetch)
    sub.add_parser("build").set_defaults(fn=build)
    sub.add_parser("tracts").set_defaults(fn=tracts)
    e = sub.add_parser("export")
    e.add_argument("term")
    e.add_argument("--hemi", choices=["L", "R"])
    e.add_argument("--out", default=str(ROOT / "masks"))
    e.set_defaults(fn=export)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
