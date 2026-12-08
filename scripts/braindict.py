#!/usr/bin/env python3
"""BrainDict：脑区术语词典 + mask。

    python scripts/braindict.py fetch            下载模板和图谱到 data/raw/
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
CBIG = ("https://raw.githubusercontent.com/ThomasYeoLab/CBIG/master/stable_projects/"
        "brain_parcellation/Schaefer2018_LocalGlobal/Parcellations/HCP/fslr32k/cifti/")

FILES = {
    **{f"tpl-fsLR_den-32k_hemi-{h}_{s}.surf.gii": f"{TF}/tpl-fsLR/tpl-fsLR_den-32k_hemi-{h}_{s}.surf.gii"
       for h in "LR" for s in ("midthickness",)},
    **{f"{MNI}_{n}": f"{TF}/{MNI}/{MNI}_{n}" for n in (
        "res-01_T1w.nii.gz",
        "res-01_atlas-HOCPAL_desc-th25_dseg.nii.gz", "atlas-HOCPAL_dseg.tsv",
        "res-01_atlas-HOSPA_desc-th25_dseg.nii.gz", "atlas-HOSPA_dseg.tsv",
        "res-01_atlas-Schaefer2018_desc-400Parcels7Networks_dseg.nii.gz",
        "atlas-Schaefer2018_desc-400Parcels7Networks_dseg.tsv",
    )},
    "Schaefer2018_400Parcels_7Networks_order.dlabel.nii":
        CBIG + "Schaefer2018_400Parcels_7Networks_order.dlabel.nii",
}

# id → 图谱元数据。value_offset：体积里的值 = TSV index + offset。
ATLASES = {
    "HOCPAL": dict(
        name="Harvard-Oxford 皮层（分左右，maxprob 25%）", kind="cortical",
        dseg=f"{MNI}_res-01_atlas-HOCPAL_desc-th25_dseg.nii.gz", tsv=f"{MNI}_atlas-HOCPAL_dseg.tsv",
        value_offset=1, surf="projected",
        citation="Desikan et al. 2006; Makris et al. 2006; Frazier et al. 2005; Goldstein et al. 2007",
        license="随 FSL 分发，条款见 FSL 许可；本项目不打包，使用时从 TemplateFlow 读取"),
    "HOSPA": dict(
        name="Harvard-Oxford 皮层下（maxprob 25%）", kind="subcortical",
        dseg=f"{MNI}_res-01_atlas-HOSPA_desc-th25_dseg.nii.gz", tsv=f"{MNI}_atlas-HOSPA_dseg.tsv",
        value_offset=0, surf=None, skip=r"Background|Cerebral White Matter|Cerebral Cortex",
        citation="同 Harvard-Oxford 皮层图谱",
        license="随 FSL 分发，条款见 FSL 许可；本项目不打包，使用时从 TemplateFlow 读取"),
    "Schaefer400": dict(
        name="Schaefer 2018（400 分区，7 网络）", kind="cortical",
        dseg=f"{MNI}_res-01_atlas-Schaefer2018_desc-400Parcels7Networks_dseg.nii.gz",
        tsv=f"{MNI}_atlas-Schaefer2018_desc-400Parcels7Networks_dseg.tsv",
        value_offset=0, surf="native",
        citation="Schaefer et al. 2018, Cereb Cortex",
        license="MIT（CBIG 仓库）；本项目不打包，使用时从 TemplateFlow / CBIG 读取"),
}


# TemplateFlow 的 HOCPAL TSV 漏掉了名称里带逗号 / 括号的分区（体积里 96 个值都在）。
# 这里按 FSL HarvardOxford-Cortical.xml 的顺序补全：左侧 index = 2i，右侧 = 2i + 1。
# read_parcels 会用 TSV 里现有的名称逐条核对这个列表。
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
        if dst.exists() and dst.stat().st_size > 0:
            continue
        print("下载", name)
        with urllib.request.urlopen(url, timeout=120) as r, open(dst, "wb") as f:
            shutil.copyfileobj(r, f)
    print("完成：", RAW)


# ───────────────────────── 读取 ─────────────────────────
def read_parcels(aid):
    """返回 (label 体积 uint16, affine, parcels 列表)。"""
    a = ATLASES[aid]
    img = nib.load(RAW / a["dseg"])
    vol = np.asanyarray(img.dataobj).astype(np.uint16)
    parcels = []
    rename = schaefer_surface_names() if aid == "Schaefer400" else {}
    with open(RAW / a["tsv"], newline="") as f:
        rows = [(int(r["index"]), r["name"].strip()) for r in csv.DictReader(f, delimiter="\t")]
    if aid == "HOCPAL":
        full = {2 * i + s: f"{side} {n}" for i, n in enumerate(HO_CORTICAL) for s, side in enumerate(("Left", "Right"))}
        bad = [(i, n, full.get(i)) for i, n in rows if full.get(i) != n]
        assert not bad, f"HO_CORTICAL 与 TSV 不一致：{bad}"
        print(f"  名称表：TSV 有 {len(rows)} 条，全部与 FSL 顺序一致；补全到 {len(full)} 条")
        rows = sorted(full.items())
    if True:
        for index, name in rows:
            row = {"index": index}
            if rename:
                # TemplateFlow 的 TSV 是旧版命名；编号顺序相同，统一用 CBIG 当前命名
                new = rename[int(row["index"])]
                assert new.split("_")[1:3] == name.split("_")[1:3], (name, new)
                name = new
            if a.get("skip") and re.search(a["skip"], name):
                continue
            pid = int(row["index"]) + a["value_offset"]
            m = re.match(r"(Left|Right) (.*)", name)
            if m:
                hemi, base = m.group(1)[0], m.group(2)
            elif "_LH_" in name or "_RH_" in name:
                hemi, base = ("L" if "_LH_" in name else "R"), name
            else:
                hemi, base = None, name
            base = base.replace("Ventrical", "Ventricle")
            parcels.append(dict(id=pid, name=name.replace("Ventrical", "Ventricle"), base=base, hemi=hemi))
    present = set(np.unique(vol).tolist())
    kept = []
    for p in parcels:
        if p["id"] not in present:
            print(f"  ! {aid} 分区 {p['id']} {p['name']} 在体积中没有体素，跳过")
            continue
        ijk = np.argwhere(vol == p["id"])
        c = nib.affines.apply_affine(img.affine, ijk.mean(0))
        # 质心可能落在分区外（弯曲的结构），改取离质心最近的分区内体素
        near = ijk[np.argmin(((ijk - ijk.mean(0)) ** 2).sum(1))]
        p["c"] = [round(float(v), 1) for v in nib.affines.apply_affine(img.affine, near)]
        p["centroid"] = [round(float(v), 1) for v in c]
        p["vol"] = int(len(ijk))  # 1 mm³ 体素
        kept.append(p)
    return vol, img.affine, kept


def load_surface():
    pts, tris = {}, {}
    for h in "LR":
        g = nib.load(RAW / f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii")
        pts[h], tris[h] = g.darrays[0].data.astype(np.float32), g.darrays[1].data
    return pts, tris


def surface_labels_projected(vol, affine, pts, max_dist=3.0):
    """把体积标签采样到 fs_LR 32k 中厚表面顶点：取最近的有标签体素（≤ max_dist mm）。"""
    from scipy import ndimage
    dist, idx = ndimage.distance_transform_edt(vol == 0, return_indices=True)
    inv = np.linalg.inv(affine)
    out = []
    for h in "LR":
        ijk = np.rint(nib.affines.apply_affine(inv, pts[h])).astype(int)
        ijk = np.clip(ijk, 0, np.array(vol.shape) - 1)
        i, j, k = ijk.T
        ni, nj, nk = idx[0][i, j, k], idx[1][i, j, k], idx[2][i, j, k]
        lab = vol[ni, nj, nk].copy()
        lab[dist[i, j, k] > max_dist] = 0
        out.append(lab)
    return np.concatenate(out).astype(np.uint16)


def schaefer_surface_names():
    c = nib.load(RAW / "Schaefer2018_400Parcels_7Networks_order.dlabel.nii")
    return {k: v[0] for k, v in c.header.get_axis(0).label[0].items() if k}


def surface_labels_schaefer(parcels):
    c = nib.load(RAW / "Schaefer2018_400Parcels_7Networks_order.dlabel.nii")
    data = np.asanyarray(c.dataobj)[0].astype(int)
    table = c.header.get_axis(0).label[0]  # key → (name, rgba)
    by_name = {p["name"]: p["id"] for p in parcels}
    remap = np.zeros(max(table) + 1, dtype=np.uint16)
    for key, (name, _) in table.items():
        if key == 0:
            continue
        if name not in by_name:
            raise SystemExit(f"Schaefer 表面标签 {name} 在体积 TSV 中找不到")
        remap[key] = by_name[name]
    bm = c.header.get_axis(1)
    out = np.zeros(2 * 32492, dtype=np.uint16)
    for struct, sl, sub in bm.iter_structures():
        off = 0 if "LEFT" in struct else 32492
        out[off + sub.vertex] = remap[data[sl]]
    return out


# ───────────────────────── 术语 ─────────────────────────
def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def build_terms(parcels_by_atlas):
    with open(ROOT / "terms.toml", "rb") as f:
        raw = tomllib.load(f)["term"]
    terms, taken = [], set()
    for t in raw:
        defs = []
        for d in t["def"]:
            if "sphere" in d:
                x = d["sphere"][0]
                defs.append(dict(kind="sphere", center=d["sphere"], radius=d.get("radius", 10),
                                 hemi="L" if x < 0 else "R" if x > 0 else None,
                                 type="sphere", label=d.get("label", ""),
                                 note=d.get("note", ""), source=d.get("source", "")))
                continue
            ps = parcels_by_atlas[d["atlas"]]
            ids = []
            for pat in d["match"]:
                hit = [p["id"] for p in ps if re.search(pat, p["base"])]
                if not hit:
                    raise SystemExit(f"术语 {t['name']}：{d['atlas']} 中没有分区匹配 {pat!r}")
                ids += hit
            defs.append(dict(kind="parcels", atlas=d["atlas"], ids=sorted(set(ids)), type=d["type"],
                             label=d.get("label", ""), note=d.get("note", ""), source=d.get("source", "")))
        terms.append(dict(id=slug(t["name"]), name=t["name"], aliases=t.get("aliases", []), defs=defs))
        taken |= {t["name"].lower(), *(a.lower() for a in t.get("aliases", []))}

    # 图谱自带名称自动成为术语（精确匹配），已被人工术语占用的名称不重复生成
    for aid in ("HOCPAL", "HOSPA"):
        groups = {}
        for p in parcels_by_atlas[aid]:
            groups.setdefault(p["base"], []).append(p["id"])
        for base, ids in groups.items():
            short = re.sub(r" \(.*\)", "", base)
            if short.lower() in taken:
                continue
            taken.add(short.lower())
            terms.append(dict(id=slug(f"{aid}-{short}"), name=short, aliases=[], auto=True,
                              defs=[dict(kind="parcels", atlas=aid, ids=sorted(ids), type="exact",
                                         label="", note="", source="")]))
    return terms


# ───────────────────────── build ─────────────────────────
def build(_args):
    OUT.mkdir(parents=True, exist_ok=True)
    pts, _ = load_surface()
    atlases, parcels_by_atlas, shape, affine = [], {}, None, None
    for aid, a in ATLASES.items():
        print("图谱", aid)
        vol, aff, parcels = read_parcels(aid)
        if shape is None:
            shape, affine = vol.shape, aff
        assert vol.shape == shape and np.allclose(aff, affine), f"{aid} 网格与其他图谱不一致"
        parcels_by_atlas[aid] = parcels
        # 网页不打包图谱：只记下官方下载地址，浏览器打开时在线读取
        entry = dict(id=aid, name=a["name"], kind=a["kind"], citation=a["citation"], license=a["license"],
                     vol_url=FILES[a["dseg"]], surf_method=a["surf"],
                     surf_url=FILES["Schaefer2018_400Parcels_7Networks_order.dlabel.nii"] if a["surf"] == "native" else None)
        if a["surf"]:
            lab = (surface_labels_schaefer(parcels) if a["surf"] == "native"
                   else surface_labels_projected(vol, aff, pts))
            n = {p["id"]: int((lab == p["id"]).sum()) for p in parcels}
            for p in parcels:
                p["nvert"] = n[p["id"]]
            print(f"  表面：{(lab > 0).mean():.1%} 顶点有标签；无顶点的分区 {sum(v == 0 for v in n.values())} 个")
        entry["parcels"] = [{k: v for k, v in p.items() if k != "base"} for p in parcels]
        atlases.append(entry)

    # 空白 mask 体积和全零顶点层：查看器把选中的区域画在上面（自己生成的，不含第三方数据）
    nib.save(nib.Nifti1Image(np.zeros(shape, np.uint8), affine), OUT / "blank.nii.gz")
    for h in "LR":
        g = nib.GiftiImage(darrays=[nib.gifti.GiftiDataArray(
            np.zeros(32492, np.float32), intent="NIFTI_INTENT_SHAPE", datatype="NIFTI_TYPE_FLOAT32")])
        nib.save(g, OUT / f"zeros_{h}.shape.gii")

    terms = build_terms(parcels_by_atlas)
    dic = dict(
        space=dict(volume="MNI152NLin6Asym", res_mm=1, shape=list(shape),
                   affine=np.asarray(affine).tolist(), surface="fsLR 32k (midthickness)", nvert_hemi=32492),
        sources=dict(t1=FILES[f"{MNI}_res-01_T1w.nii.gz"],
                     surf={h: FILES[f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii"] for h in "LR"}),
        atlases=atlases, terms=terms)
    (OUT / "dictionary.json").write_text(json.dumps(dic, ensure_ascii=False, separators=(",", ":")))
    print(f"词典：{len(terms)} 个术语（人工 {sum(not t.get('auto') for t in terms)}），"
          f"{sum(len(a['parcels']) for a in atlases)} 个图谱分区 → {OUT}")


# ───────────────────────── export ─────────────────────────
def find_term(dic, q):
    q = q.strip().lower()
    for t in dic["terms"]:
        if q in {t["name"].lower(), *(a.lower() for a in t["aliases"])}:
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
            ijk = np.indices(shape).reshape(3, -1).T
            xyz = nib.affines.apply_affine(affine, ijk)
            mask = (((xyz - np.array(d["center"])) ** 2).sum(1) <= d["radius"] ** 2).reshape(shape)
            tag = "sphere_" + "_".join(str(v) for v in d["center"])
        else:
            a = next(a for a in dic["atlases"] if a["id"] == d["atlas"])
            ids = [p["id"] for p in a["parcels"]
                   if p["id"] in d["ids"] and (not args.hemi or p["hemi"] in (args.hemi, None))]
            vol = np.asanyarray(nib.load(RAW / ATLASES[d["atlas"]]["dseg"]).dataobj)
            mask = np.isin(vol, ids)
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
