# BrainDictionary

[中文](README.md) | English

**See where a brain region is while you read.**

Reading a paper and not sure where "left DLPFC", "area 8Av" or (−38, 44, 26) actually is? Paste the sentence, a region name or a coordinate into BrainDictionary and it shows the location on a 3D brain and on MNI slices.

👉 Use it online: <https://yhjiao96.github.io/BrainDictionary/?lang=en> (add `&q=left%20DLPFC` to open it with text already filled in)

If the main site or the atlas data sources are unreachable from your network, try the mirror: <https://braindictionary-mirror.netlify.app/?lang=en> (same content, with atlas data relayed through that site; it may lag slightly behind the main site).

- **Recognises names, abbreviations and coordinates in pasted text**: DLPFC, sgACC, BA46, HCP-MMP areas such as 8Av, MNI or Talairach coordinates.
- **Shows every definition side by side**: 10 atlases (Harvard-Oxford, Schaefer, HCP-MMP, Brainnetome, Brodmann, Julich-Brain, Melbourne subcortex, cerebellum, thalamic nuclei) plus published target coordinates — about 1,700 parcels and 680 terms; every definition can be exported as a mask.
- **Tells you what a location is**: its parcel in each atlas, its network (Yeo 7, Cole-Anticevic), and BrainMap behavioral domains and paradigm classes.
- **Tract tracing**: draws the white-matter bundles connected to a region (HCP-1065 atlas) and lists where they go.
- **Scalp view**: projects a target onto the scalp, handy for TMS.
- **Nothing to install, nothing uploaded**: it runs in the browser; there is also a Chrome extension (select text → right-click → view in a side panel).

It is a reading aid, not an analysis tool: extents are approximate and tract end points are a rough indication (see "Known issues" below). Below the query box there is a "Missed a region? Send feedback" button: enter the word or sentence that should be recognised and press "Send"; it goes to the developer and no account is needed. Feedback and missing regions are also welcome directly in the Issues.

At its core is a **dictionary of terms**: anatomical names and abbreviations → sets of atlas parcels or coordinate spheres.

The interface is available in Chinese and English. Use the 中文 / EN switch in the left panel; by default it follows the browser language, and `?lang=en` forces English.

## Chrome extension

Select text on any web page → right-click "View in BrainDictionary" (or press Alt+B) → the viewer opens in the side panel.

Installation (not on the Chrome Web Store yet, so it has to be loaded by hand):

1. Download `BrainDictionary-extension-x.y.z.zip` from [Releases](https://github.com/YhJiao96/BrainDictionary/releases/latest) and unzip it; you get a `BrainDictionary-extension` folder.
2. Open `chrome://extensions` in Chrome and turn on "Developer mode" in the top-right corner.
3. Click "Load unpacked" and choose that folder.

To update the extension: download the new zip, unzip it over the old folder, then click "Reload" for the extension in `chrome://extensions`. (You can also use the [extension](extension) folder of the repository directly.)

Notes:

- The extension only adds a context-menu entry and a side panel; it injects nothing into web pages. The side panel embeds the online viewer (compact layout), so the extension follows the website's updates automatically.
- The selected text is passed to the side panel locally in the browser. It is not put into a URL and is not uploaded.
- The first time it opens, about 11 MB of templates are downloaded; selecting new text afterwards does not reload the 3D view.
- For local PDFs (`file://`), turn on "Allow access to file URLs" in the extension's details. The keyboard shortcut cannot read the selection in Chrome's built-in PDF viewer; use the context menu there.
- The website uses the same compact layout in narrow windows (width < 760 px) or with `?compact=1`.
- Current extension version: 0.3.1 (0.3.0 and earlier were called BrainDict and keep working). New features of the website need no reinstall; only when the extension's own files change (the version number changes) do you need to update it as described above.

## Running locally

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs   # then open http://localhost:8765
```

Python (numpy, nibabel, scipy) is only needed to change the dictionary or export masks:

```bash
python3 scripts/braindict.py fetch     # download templates and atlases to data/raw/ (about 13 MB, not committed)
python3 scripts/braindict.py build     # regenerate docs/data/dictionary.json
python3 scripts/braindict.py tracts    # build the decimated docs/data/tracts.bin from the HCP-1065 tract atlas
python3 scripts/braindict.py export "DLPFC" --hemi L   # export one NIfTI mask per definition to masks/
```

## Data and licences

The repository contains only two pieces of third-party data: the HCP-MMP surface label file (redistributed under the HCP Open Access terms, see [docs/data/atlas/README.md](docs/data/atlas/README.md)) and the decimated tracts described below. No other atlas or template is committed. When the page opens, the browser reads them directly from their official sources: the templates, Harvard-Oxford and the thalamic nuclei come from TemplateFlow, the other atlases from their own public repositories (see the table below). Projecting labels onto the surface and building 3D meshes of subcortical structures are done in the browser.
Text parsing also happens locally; pasted text is not uploaded (the exception: when you press "Send" in the feedback box, its two fields are e-mailed to the developer via [Web3Forms](https://web3forms.com)). `docs/vendor/niivue.js` is NiiVue 0.69.0 (BSD-2-Clause).
The page cannot load if these sources are unavailable.

`docs/data/tracts.bin` is a decimated version of the [HCP-1065 population-averaged tract atlas](https://brain.labsolver.org/hcp_trk_atlas.html)
(Yeh 2022, Nat Commun): at most 300 streamlines per bundle (900 for the corpus callosum), resampled to 24 points, for illustration only.
The original atlas is released under CC BY-SA 4.0 and this derived file keeps the same licence. The original data come from the Human Connectome Project
(WU-Minn Consortium, PIs: David Van Essen and Kamil Ugurbil; 1U54MH091657).

## What you can look up

- **Coordinates**: which parcel the point belongs to in each atlas, and which network that parcel belongs to.
- **Tract names**: type the name of a white-matter tract (e.g. fornix, arcuate fasciculus, corpus callosum, CST, IFOF, SLF II) to draw the sample streamlines of the whole tract (the 77 bundles of the HCP-1065 atlas; "left" / "right" is understood) and list the regions at its two ends, each of which you can open. Names such as cingulum or thalamic radiation show all their segments together, and you can click one segment to see it alone. There is no mask export for tracts.
- **White-matter structures and pathways**: anterior limb / genu / posterior limb of the internal capsule (ALIC, PLIC), corona radiata, cerebral peduncle, cerebellar peduncles, and association / projection / commissural fibres, limbic tracts, the Papez circuit, dorsal / ventral language pathways, the CSTC loop, cortico-ponto-cerebellar and cerebello-thalamo-cortical pathways. The atlas has no bundles with these names, so the viewer shows the bundles that pass through the structure (or make up the pathway) and says which are included and which are missing; whole bundles are drawn, not only the segment inside the structure.
- **Lobes and large regions**: frontal lobe, prefrontal cortex, lateral prefrontal cortex, parietal lobe, posterior parietal cortex, temporal lobe, medial temporal lobe, occipital lobe, visual cortex, sensorimotor cortex and cingulate cortex, combined from Harvard-Oxford gyri (some also with Brodmann / HCP-MMP definitions); all approximate.
- **Pick on brain (reverse lookup)**: turn on “Pick on brain” in the 3D toolbar and click any point on the brain surface (dragging still rotates). A box at the top right gives the MNI coordinate of that point, the parcel it belongs to in each atlas and its network; click a parcel name to open that parcel (double-clicking the brain opens the Harvard-Oxford anatomical parcel there directly), or open the full entry for the coordinate. The slice crosshair moves to the same point. The point is a surface vertex; on the non-cortical part of the medial surface it maps to the subcortical structure underneath.
- **Network share**: while tract tracing is off, a box at the top right of the 3D view shows a bar split by Yeo 7 network, with the percentage of each network listed below (click a network name to see the whole network), followed by the same kind of bar for the Yeo 17 networks, whose names also open the whole network (with buttons to switch among the 17). Below the bars are two sections that open on click: a bar for the Cole-Anticevic 12 networks (from the HCP-MMP areas covered; names are clickable) and BrainMap behavioral domains (the share of the region lying in Brainnetome regions significantly associated with each domain; for a single coordinate, the association strength of the region it falls in). Network labels come from the Schaefer 2018 400-parcel atlases (7-network and 17-network versions), counted per vertex on the fs_LR 32k surface. Regions are weighted by the surface vertices of their parcels; a coordinate takes the Schaefer 400 parcel at that point; subcortical structures have no cortical network assignment.
- **Parcels**: networks (Yeo 7 networks as the percentage of overlapping surface vertices; Cole-Anticevic 12 networks as well for HCP-MMP),
  the terms and atlases that contain the parcel (parent sets), and the parcels at the same location in other atlases. These are all links, and you can step back level by level after following one.
- **Behavioral domains / paradigm classes**: the two ways the BrainMap database classifies experiments — the mental function studied (e.g. Cognition › Memory › Working)
  and the type of task used (e.g. n-back). The data are the significant results the Brainnetome atlas reports for each of its parcels; parcels of other atlases and coordinates
  are mapped to Brainnetome parcels by location.
- **Tract panel** (can be switched on and off): draws the streamlines connected to the current region and lists the bundles they belong to and the main connected regions.
  The relation between cortical parcels and bundles is checked against the tract-to-region probability table of Yeh 2022 (`docs/data/tract_regions.json`, CC BY-SA 4.0):
  the percentages are population probabilities, i.e. the share of the 1065 HCP subjects in whom the bundle reaches that HCP-MMP parcel; values below 10% are not shown.
  For a connected region, the percentage is the smaller of the probabilities at the two ends. Bundles missing from the table (corpus callosum, corticopontine tracts, cerebellar tracts and others) and subcortical connected regions are still inferred from where the streamlines end.
  Connected regions are named by HCP-MMP parcel, with the Brodmann area, the anatomical name and the common term (abbreviation) added.
  Clicking a connected region shows only the streamlines between it and the current selection, with the two regions filled in blue and red; double-clicking jumps to it. The streamlines are a decimated illustration, and the percentages do not measure connection strength.
- **3D toolbar**: the "Tract tracing" switch comes first, then the views and "Both sides"; the other display settings are in the "Display options" menu.
- **Export image**: the "Export image" menu on the 3D toolbar (also opened by right-clicking the 3D view) saves the current view as a PNG or copies it to the clipboard: the 3D view alone (no text), or the full figure: 3D view + the legend / network panels on its right + slices + a one-line caption, optionally with a details column on the left (which region is drawn, which definition / atlas, network composition, i.e. what the left panel currently shows, without the pasted text). Tick "High resolution" to re-render at about 4× the pixels before exporting. Images are generated in the browser.
- **Right-click menu**: right-click the 3D view (dragging does not open it) to get the MNI coordinate and parcels of the point under the cursor, copy the coordinate, step back, reset the view or all display settings, toggle tract tracing / both sides / glass cortex / scalp / slices, export an image, or reload the page (keeping your text).
- **3D display** ("Display options" menu): "Surface: standard / Smooth" switches between the midthickness surface and a smoothed one with the sulci filled in (computed in the browser from the midthickness surface; still in MNI space, but only approximately); "Scalp" adds a translucent head outline (computed from the MNI template that includes the head; it is cut flat where the template's field of view ends, at the sides and below); "Slices" hides the three slice views below to give the 3D view all the room.
  Bundles are sorted by the number of sample streamlines drawn; the green percentage after the count is the population probability (these differ: a bundle with a high probability may have only one or two sampled streamlines). Bundles missing from the probability table (e.g. Cingulum (Parolfactory), corpus callosum) are marked "no probability data". With tracts on, the automatic view keeps both hemispheres.
  Clicking a bundle shows only its streamlines, replaces the lists below with the regions that bundle reaches (where the far ends of the streamlines fall, sorted by count) and paints them blue; click again to undo.
  While a bundle or a connected region is selected, a legend at the top right of the 3D view shows red = start (the current selection), blue = end points (with counts) and the bundle; click an end-point name to mark just that region in opaque yellow, in 3D and on the slices, with the slice crosshair moved there (click again to undo; “⌖ Back to target” at the top right of the slices moves the crosshair back), double-click to open that parcel, and use “← Back” at the top left of the page (or press Esc) to return.
  “← Back” at the top right of the 3D view (or Esc) steps back one view at a time: yellow end point → all end points of the bundle → all tracts → the previous region.
- **Both sides / scalp projection**: "Both sides" above the 3D view shows a region written as left or right on both hemispheres (the same as "Hemisphere: Both" in the left panel; click again to undo; the automatic view switches to the top view). With the scalp on, a "Scalp projection" switch appears: a line and a marker are drawn from the target (a coordinate, the centre of a sphere, or the centroid of the selection in each hemisphere) to the **nearest point** of the scalp, and its MNI coordinate and distance are shown at the bottom right. The scalp is the template head, not an individual's, so this is a rough guide only; tracts are not projected.
- In the left panel, most sections start collapsed with a one-line summary; click a heading to expand it (the page remembers what you opened). The "Show" checkboxes decide which kinds of information are listed.
- When a term has several definitions, atlas-parcel definitions are listed first and published coordinates after them; only the selected definition shows its notes and parcel list.

## Common space

| Used for | Standard |
|---|---|
| Volumes, coordinates, subcortex | MNI152NLin6Asym, 1 mm |
| Cortical surface | fs_LR 32k midthickness |

## Structure of the dictionary

- **Atlas-parcel layer** (generated automatically): every parcel of every atlas, with hemisphere, centroid, volume and number of surface vertices.
- **Term layer** ([terms.toml](terms.toml), maintained by hand): a term can have several parallel definitions, each marked with a type:
  - `exact` — the atlas parcel is the term itself
  - `approx` — an approximate extent, with a note
  - `sphere` — a sphere around a published coordinate, with its source

**Triage of feedback**: "missed region" reports sent from the web page arrive by e-mail via Web3Forms, with subjects starting `[BrainDictionary missing]`; if sending fails, readers can open an issue labelled `missing-term` instead (template: [.github/ISSUE_TEMPLATE/missing-term.yml](.github/ISSUE_TEMPLATE/missing-term.yml)).
Filter the e-mails by subject and list the issues with `gh issue list --label missing-term`, add what is needed to `terms.toml`, run `build` again and close the issues.

Names that come with an atlas become terms automatically. To add a term, add an entry to `terms.toml` and run `build` again;
the build fails if a regular expression matches no parcel.

## Atlases included

| Atlas | Content | Volume | Surface | Source |
|---|---|---|---|---|
| Harvard-Oxford cortical | 48 gyri × left/right | native | projected from the volume | TemplateFlow |
| Harvard-Oxford subcortical | thalamus, basal ganglia, hippocampus, etc. | native | 3D mesh | TemplateFlow |
| Schaefer 2018 | 400 parcels, 7 networks | MNI version | native fs_LR | TemplateFlow / CBIG |
| HCP-MMP 1.0 (Glasser) | 180 areas × left/right, e.g. 8Av, 9-46d, p32 | approximate version (DSI Studio atlas library) | native fs_LR | public mirror (official source: BALSA); network assignment from ColeAnticevicNetPartition |
| Brainnetome (Fan 2016) | 210 cortical + 36 subcortical parcels, e.g. A9/46d, rHipp; with behavioral domains / paradigm classes | DSI Studio atlas library | native fs_LR (CHCP repository) | atlas.brainnetome.org |
| Brodmann | BA1–48 (12–16, 31 and 33 are missing; 13, 31 and 33 are approximated with HCP-MMP / Julich-Brain / the insula) | MRIcron template | projected from the volume | MRIcron repository |
| Julich-Brain 3.1 | cytoarchitectonic atlas, 200 areas × left/right: hippocampal subfields (CA1–3, DG, subiculum), amygdala and thalamic nuclei, substantia nigra, red nucleus, STN, basal forebrain, etc. | MNI2009c | cortical areas projected from the volume, the rest as 3D meshes | EBRAINS public storage (CC BY-NC-SA) |
| Cerebellum (Diedrichsen 2009, SUIT) | 28 lobules + 6 deep nuclei | native | 3D mesh | TemplateFlow (CC BY) |
| Melbourne subcortex (Tian 2020, S4) | 54 subregions: hippocampal head / body / tail, thalamus, striatum, amygdala, pallidum, nucleus accumbens shell / core | native | 3D mesh | authors' repository |
| Thalamic nuclei (Najdenovska 2018) | 7 nuclear groups × left/right | MNI2009c | 3D mesh | TemplateFlow |

Forms recognised directly in text: anatomical names and abbreviations (mPFC, sgACC), Brodmann areas (BA46, Brodmann area 46, area 46),
HCP-MMP area names (8Av, area 46, 8A = 8Av + 8Ad), subcortical subregions (NAc shell, pulvinar, THA-VPm).
Very short parcel names (e.g. PF, H, A46) are also listed when they appear on their own, but with a "?" and a hint that they may not be the parcel you mean;
bare numbers (e.g. 46) are matched this way only when the input is very short, so numbers inside a passage are not taken as parcels.
Common spelling variants are recognised: dorsolateral / dorso-lateral / dorsal lateral, pre-frontal, orbito-frontal, and plurals such as cortices, gyri and nuclei.

## Known issues

- The coordinates from Fox et al. 2012 were checked against Table 1 of the paper (PMC4120275); the 10 mm radius of the DLPFC spheres was chosen by this project for display and is not the ROI size of the paper.
- Talairach → MNI uses the inverse of the icbm_other2tal matrix of Lancaster 2007; the matrix was checked against the script on brainmap.org. The conversion itself has an error of a few millimetres.
- The Harvard-Oxford name table in TemplateFlow lacks the 44 names that contain commas or parentheses. The script fills them in following the FSL order,
  and the order was checked one by one against the 52 names the table does have.
- The volume and surface versions of Schaefer come from different sources with different naming versions (same numbering); the current CBIG names are used throughout.
  Sampling the surface vertices directly into the volume version gives about 81% label agreement.
- The volume version of HCP-MMP is an approximation projected onto the ICBM152 template and does not correspond exactly to the surface version.
- Subcortical end points are assigned to the nearest structure within 4 mm of the streamline end, and the subcortical atlas has no hypothalamus, mammillary bodies or septal region, so the anterior ends of the fornix are assigned to the nearest pallidum or thalamus; this does not mean the fornix connects there. When an end lies on the midline (|x| < 4 mm), a lateralised bundle is counted on its own side.
- The tract atlas contains only the major deep bundles (a few sampled streamlines each); short cortico-cortical association fibres are not included. Subcortical connected regions, and bundles missing from the probability table, are counted by the nearest parcel within 4 mm of the far end of each streamline, which is only a rough indication.
- The Cole-Anticevic network partition and the Brainnetome atlas have non-commercial licences; the page only reads them online when they are used.
- The Brodmann atlas is an approximate parcellation on a single template brain; the thalamic nuclei atlas was originally in MNI152NLin2009cAsym space, with an offset of about 1–2 mm.
- The 22 sections of HCP-MMP are taken from a public table (HCP-MMP1_UniqueRegionList.csv); the assignment of a few areas may differ slightly from the supplementary material of Glasser 2016. The 13 areas of the DLPFC section were checked.
- Coordinate detection mistakes numbers such as `n = 24, 12, 3` for a coordinate; abbreviations (e.g. SN) can also be ambiguous.
- The English interface text and this README were translated from Chinese and have not been proofread by a native speaker.
