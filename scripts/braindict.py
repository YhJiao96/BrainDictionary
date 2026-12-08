#!/usr/bin/env python3
"""BrainDict：脑区术语词典 + mask。

    python scripts/braindict.py fetch            下载模板和图谱到 data/raw/（不入库）
    python scripts/braindict.py build            生成 docs/data/dictionary.json（词典；不含任何图谱数据）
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
    "Tian_Subcortex_S4_3T_1mm.nii.gz": TIAN + "Tian_Subcortex_S4_3T_1mm.nii.gz",
    "Tian_Subcortex_S4_3T_label.txt": TIAN + "Tian_Subcortex_S4_3T_label.txt",
    f"{MNI09}_res-01_atlas-MIAL67ThalamicNuclei_dseg.nii.gz": f"{TF}/{MNI09}/{MNI09}_res-01_atlas-MIAL67ThalamicNuclei_dseg.nii.gz",
    f"{MNI09}_atlas-MIAL67ThalamicNuclei_dseg.tsv": f"{TF}/{MNI09}/{MNI09}_atlas-MIAL67ThalamicNuclei_dseg.tsv",
    "brodmann.nii.gz": f"{GH}/neurolabusc/MRIcron/master/Resources/templates/brodmann.nii.gz",
    # HCP-MMP1.0 的官方来源是 BALSA（需登录）；这里用 Yale 公开仓库里的同一文件（git-lfs）
    MMP_NAME: "https://media.githubusercontent.com/media/ULJ-Yale/library/master/data/parcellations/glasser_parcellation/" + MMP_NAME,
}

# 图谱元数据。
#   dseg        体积标签文件（None = 只有表面版本）
#   names       分区名来源：tsv 文件 / txt（每行一个）/ "ba"（按数值生成）/ "cifti"（dlabel 的标签表）
#   value_offset  体积里的值 = 名称表 index + offset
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
        name="Harvard-Oxford 皮层下（maxprob 25%）", short="Harvard-Oxford", kind="subcortical",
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
        dseg=None, names="cifti", surf="native", dlabel=MMP_NAME,
        note="只有表面版本；切片上显示的是表面顶点投出的近似条带",
        citation="Glasser et al. 2016, Nature",
        license="HCP 开放数据使用条款；使用时从公开仓库读取"),
    "Brodmann": dict(
        name="Brodmann 分区（MRIcron 模板）", short="Brodmann", kind="cortical",
        dseg="brodmann.nii.gz", names="ba", lr_offset=100, surf="projected",
        note="在单个模板脑上的近似划分，不是细胞构筑学实测；缺 BA12–16、31、33",
        citation="Rorden & Brett 2000（MRIcron）",
        license="随 MRIcron 分发（BSD）；使用时从 MRIcron 仓库读取"),
    "TianS4": dict(
        name="Melbourne 皮层下图谱（Tian 2020，Scale IV，54 分区）", short="Melbourne S4", kind="subcortical",
        dseg="Tian_Subcortex_S4_3T_1mm.nii.gz", names="Tian_Subcortex_S4_3T_label.txt", value_offset=1,
        citation="Tian et al. 2020, Nat Neurosci",
        license="Melbourne Subcortex Atlas License（可自由使用，需引用原文）；使用时从作者仓库读取"),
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
    if img.shape != shape or not np.allclose(img.affine, affine):
        m = np.linalg.inv(img.affine) @ affine           # 模板体素 → 源体素
        vol = ndimage.affine_transform(vol, m[:3, :3], offset=m[:3, 3], output_shape=shape, order=0)
    if a.get("lr_offset"):
        x = np.arange(shape[0]) + affine[0, 3]
        right = (x > 0)[:, None, None] & (vol > 0)
        vol[right] += a["lr_offset"]
    return vol


def load_surface():
    return {h: nib.load(RAW / f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii").darrays[0].data.astype(np.float32)
            for h in "LR"}


def read_dlabel(name):
    """返回 (全顶点标签 uint16[2*NVERT]，{key: 名称})。内侧壁没有数据的顶点为 0。"""
    c = nib.load(RAW / name)
    data = np.rint(np.asanyarray(c.dataobj)[0]).astype(int)
    out = np.zeros(2 * NVERT, dtype=np.uint16)
    for struct, sl, sub in c.header.get_axis(1).iter_structures():
        out[(0 if "LEFT" in struct else NVERT) + sub.vertex] = data[sl]
    return out, {k: v[0] for k, v in c.header.get_axis(0).label[0].items() if k}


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
    elif a.get("surf") == "projected":
        surf = surface_projected(vol, affine, pts)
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

    def add(self, name, aliases, defs, auto=False):
        """新增术语；如果名称或别名已被占用，把定义并进那个术语（一个术语多个并列定义）。"""
        names = [name, *aliases]
        hit = next((self.index[akey(n)] for n in names if akey(n) in self.index), None)
        if hit is None:
            hit = dict(id=slug(name), name=name, aliases=[], defs=[])
            if auto:
                hit["auto"] = True
            self.terms.append(hit)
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
        T.add(t["name"], t.get("aliases", []), defs)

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

    # 其余图谱：分区名直接成为术语
    for aid in ("HOCPAL", "HOSPA", "TianS4", "ThalMIAL"):
        for base, ids in groups(aid).items():
            short = re.sub(r" \(.*\)", "", base)
            T.add(short, [], [pdef(aid, ids)], auto=True)
    return T.terms


# ───────────────────────── build ─────────────────────────
def build(_args):
    OUT.mkdir(parents=True, exist_ok=True)
    shape, affine = template()
    pts = load_surface()
    atlases, P = [], {}
    for aid, a in ATLASES.items():
        vol, surf, parcels = read_atlas(aid, pts)
        P[aid] = parcels
        msg = f"图谱 {aid}：{len(parcels)} 个分区"
        if surf is not None:
            msg += f"；表面 {(surf > 0).mean():.0%} 顶点有标签，无顶点的分区 {sum(p['nvert'] == 0 for p in parcels)} 个"
        print(msg)
        # 网页不打包图谱：只记下下载地址，浏览器打开时在线读取
        atlases.append(dict(
            id=aid, name=a["name"], short=a["short"], kind=a["kind"], note=a.get("note", ""),
            citation=a["citation"], license=a["license"],
            vol_url=FILES[a["dseg"]] if a["dseg"] else None, lr_offset=a.get("lr_offset", 0),
            surf_method=a.get("surf"), surf_url=FILES[a["dlabel"]] if a.get("surf") == "native" else None,
            parcels=[{k: v for k, v in p.items() if k != "base"} for p in parcels]))

    # 空白 mask 体积和全零顶点层：查看器把选中的区域画在上面（自己生成的，不含第三方数据）
    nib.save(nib.Nifti1Image(np.zeros(shape, np.uint8), affine), OUT / "blank.nii.gz")
    for h in "LR":
        g = nib.GiftiImage(darrays=[nib.gifti.GiftiDataArray(
            np.zeros(NVERT, np.float32), intent="NIFTI_INTENT_SHAPE", datatype="NIFTI_TYPE_FLOAT32")])
        nib.save(g, OUT / f"zeros_{h}.shape.gii")

    terms = build_terms(P)
    dic = dict(
        space=dict(volume="MNI152NLin6Asym", res_mm=1, shape=list(shape),
                   affine=np.asarray(affine).tolist(), surface="fsLR 32k (midthickness)", nvert_hemi=NVERT),
        sources=dict(t1=FILES[f"{MNI}_res-01_T1w.nii.gz"],
                     surf={h: FILES[f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii"] for h in "LR"}),
        atlases=atlases, terms=terms)
    (OUT / "dictionary.json").write_text(json.dumps(dic, ensure_ascii=False, separators=(",", ":")))
    print(f"词典：{len(terms)} 个术语（人工 {sum(not t.get('auto') for t in terms)}），"
          f"{sum(len(a['parcels']) for a in atlases)} 个图谱分区 → {OUT}")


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
    e = sub.add_parser("export")
    e.add_argument("term")
    e.add_argument("--hemi", choices=["L", "R"])
    e.add_argument("--out", default=str(ROOT / "masks"))
    e.set_defaults(fn=export)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
