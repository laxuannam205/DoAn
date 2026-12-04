# Handover: v6 compact cross-checked against version 6

The purpose of this build is to **rearrange the code compactly without changing the algorithm**. This document records (a) which file went where, (b) how every function
compares with version 6 (syntax-tree comparison, produced by `doi_chieu_ast.py`), (c) the equivalence checks that were run and their measured results, (d) what changed in behaviour,
(e) how to re-run the checks. Reference: `F:\DeepGray_Colab_v6` (BODMAS) and `F:\DeepGray_Colab_v6_rawmal` (RawMal-TF; the `deepgray/du_lieu.py` of that folder has the NaT fix
compared with the v6 BODMAS folder, the compact build follows it). Layout learnt from the `CollabZenodo_CNN_BiLSTM_AndDeepGrayPaper` project (one role per package, numbered notebook
sections, README with a fixed frame, a handover file, results separated from the code, `DONE.json`).

The names below are those of the Vietnamese compact build (2026-11-12 → 22); section (f) gives the English names of 2026-11-23.

## (a) Which file went where

| Version 6 (`DeepGray_Colab_v6`, `_v6_rawmal`) | V6 compact (`DeepGray_Colab_v6_gon`) | Note |
|---|---|---|
| `deepgray/{anh_xam, chia_tap, ghi_lai, trung_lap}.py` | kept **byte for byte** | |
| `deepgray/{pca, can_bang, hien_thi, tang_cuong}.py` | code kept, **comments only edited** (the "version 1 / 5 / 6" narrative removed); `tang_cuong` drops 3 old config constants `MAC_DINH_BAN_5`, `MAC_DINH_BAN_1`, `MAC_DINH_CU` (used by no function) | AST of every function identical |
| `deepgray/du_lieu.py` (RawMal version, with the NaT fix) | keeps the ① functions; **adds** `bo_tep_theo_danh_sach` (drop files by CSV, formerly loose code in cell ① of the BODMAS notebook); **drops** `chep_ve_may` (copying the raw malware to the Colab machine, unused); `chep_ket_qua_ve_may` moved to `doc_anh.py` | |
| `deepgray/cau_hinh.py` | same fields, same defaults; **adds** the field `tep_bo` (None = drop nothing); comments rewritten | the `ket_qua.json` of version 6 still rebuilds a `CauHinh` |
| `deepgray/cnn.py` | split in three: the EfficientNetV2-B0 training part → **`effv2b0/huan_luyen.py`** (`tao_mo_hinh`, `tom_tat`, `tinh_class_weight`, `TheoDoiMacroF1`, `_chay_pha`, `_gom_lich_su`, `huan_luyen`); the image reading part → **`deepgray/doc_anh.py`** (`thu_muc_anh`, `bang_tu_thu_muc`, `so_anh_moi_lop`, `tao_dataset`); the ⑧ ⑨ part → **`deepgray/danh_gia.py`** (`du_doan`, `danh_gia`, `nap_mo_hinh`); `mo_ta_thiet_bi`, `mo_ta_moi_truong` → `deepgray/tuong_thich.py` | so that the v7 / v8 compact builds only add a new CNN package |
| `deepgray/cnn_timm.py` | **dropped** (the PyTorch trainer of the first builds; no notebook cell and no module calls it) | |
| `deepgray/luu_ket_qua.py` | kept; `luu_mo_hinh` drops the PyTorch branch; `luu_mo_hinh_va_so_lieu` writes 2 more keys `deepgray`, `ban` into `ket_qua.json`; **adds** `luu_hoan_tat` (HOAN_TAT.json) | |
| `deepgray/quy_trinh.py` | same sequence; ① calls `bo_tep_theo_danh_sach`; 7.2 → ⑨ call `effv2b0.huan_luyen`, `doc_anh`, `danh_gia`; writes HOAN_TAT.json at the end | |
| `effv2b0/config.py` | kept byte for byte | |
| `effv2b0/{blocks, backbone, checks}.py` | code kept, **only the import line changed** `from .compat import …` → `from deepgray.tuong_thich import …` | AST of every function identical |
| `effv2b0/compat.py` | → **`deepgray/tuong_thich.py`** (shared by every CNN), plus `mo_ta_thiet_bi`, `mo_ta_moi_truong` | |
| `effv2b0/data.py` | → **`deepgray/doc_anh.py`**: keeps `liet_ke_du_lieu` (only the `anh_xam/<split>/<family>/` layout, the flat-layout + label-CSV branch dropped), `liet_ke_anh` (the unused `gioi_han_moi_lop` parameter dropped), `_giai_ma` → `giai_ma` (fixed [0, 1] scale, no resize; `kenh` added for later single-channel CNNs), `tao_dataset` merged with the wrapper of `cnn.py` (one-hot labels fixed); drops `in_thong_ke`, `kiem_tra_du_lieu`, `kiem_tra_trung_lap`, `_doc_nhan_csv`, `_goc` (called by no cell) | |
| `effv2b0/{report, thamso, training}.py` | **dropped**: from the original effv2b0 project, importing `deepgray.ngonngu / tienich / bieudo / tienganh` which do not exist here, so they never worked; the two-phase recipe already lives in `cnn.py` (now `huan_luyen.py`) | |
| `effv2b0/__init__.py` | exports only the functions used + the `huan_luyen` module | |
| `bo_tep_trojan.csv`, `family_chung.csv` (project root) | → `bodmas/`; plus `bodmas/bodmas_metadata.csv` (copied from `F:\BODMAS_GW-…`, 12.1 MB) and `du_lieu/danh_sach_tep_<dataset>.csv` (built from the data folders on F: with the listing function of ①: 25,676 / 20,163 files) | step ① configuration data of BODMAS; the timestamp table and the file lists let Colab run ① itself from the zip on Drive |
| `chay_trung_lap.py` | **dropped** (duplicate of `chay_quy_trinh.py --chi-trung-lap`) | |
| `DeepGray_Colab_v6.ipynb` + `DeepGray_Colab_v6_rawmal.ipynb` (2 notebooks, 11 cells apart) | **1 notebook** `DeepGray_v6_gon.ipynb`, 44 cells, same cell ids as version 6; the dataset is written in cell 0.2; sections 0 → 3. The Drive package copies it twice (one per `DoAn_v6_gon_<dataset>/`) differing only in the `BO_DU_LIEU` line, without output (`dong_goi_v6_gon.py` builds it, `kiem_tra_goi_v6_gon.py` checks it) | |
| `ket_qua_v5/`, `ket_qua_v5_xoa_family/` (JSON copied for the 📊 cell) | **dropped**; the 📊 cell only reads `ket_qua_*/` in the `DoAn_v6_gon_*/` folders | the comparison with other builds lives in the Word report |
| `DoAn_v6/`, `DoAn_v6_rawmal/` (one Drive folder per build; grayscale zips computed locally, Colab only 7.2 → ⑨) | `DoAn_v6_gon_<dataset>/{DeepGray_v6_gon/, <raw-data zip>, ket_qua_<dataset>/}` (one folder per dataset, 2026-11-12): cell 0.2 reads the index of the PE zip on Drive, extracts to `/content` exactly the files of `du_lieu/danh_sach_tep_<dataset>.csv`, then Colab runs all of ① → ⑨; no grayscale zip any more; the raw-data zip is not deleted | user request and the data input of the reference project `CollabV2B0andDeepGrayPaper` (`nguon.quet_zip`, `anh.TrichXuat`) |

## (b) Function-by-function comparison by syntax tree (docstrings and comments removed)

`doi_chieu_ast.py` takes every function / class / method of the compact build (205 definitions in `deepgray/*.py` + `effv2b0/*.py`), finds the definition of the same name in
version 6 and compares `ast.dump`: **189 identical, 13 different, 3 new**. All of ① → 7.1 (du_lieu, trung_lap, anh_xam, pca, can_bang, chia_tap, tang_cuong,
luu_anh_xam, luu_danh_sach_anh), the whole CNN architecture (blocks, backbone, checks) and the whole two-phase training loop (`huan_luyen`, `TheoDoiMacroF1`, `_chay_pha`,
`tao_mo_hinh`, `tinh_class_weight`) are in the identical group.

| Compact file | Function | Taken from version 6 | Difference |
|---|---|---|---|
| `deepgray/cau_hinh.py` | `CauHinh` | `cau_hinh.py` | adds the field `tep_bo: Optional[str] = None`; the other fields and defaults unchanged |
| `deepgray/danh_gia.py` | `du_doan` | `cnn.py` | adds the parameter `kenh=3` (default = old behaviour), calls `giai_ma` instead of `_giai_ma(p, kt, "0_1", False)` |
| `deepgray/danh_gia.py` | `nap_mo_hinh` | `cnn.py` | adds the parameter `custom_objects=None` (for later CNNs with custom layers) |
| `deepgray/doc_anh.py` | `liet_ke_du_lieu` | `effv2b0/data.py` | drops the flat-layout + `<split>_labels.csv` branch; takes the `anh_xam/` path instead of `data_dir` |
| `deepgray/doc_anh.py` | `liet_ke_anh` | `effv2b0/data.py` | drops the `gioi_han_moi_lop` parameter; parameter order changed (`goc_anh, tap`) |
| `deepgray/doc_anh.py` | `giai_ma` | `effv2b0/data.py: _giai_ma` | fixes `input_range="0_1"`, `resize=False` (the values version 6 always used); adds `kenh` |
| `deepgray/doc_anh.py` | `tao_dataset` | `effv2b0/data.py` + the wrapper of `cnn.py` | merges the two functions: fixes `label_mode="onehot"`, `input_range="0_1"`, no `resize`, no `gioi_han_moi_lop`; same shuffle / seed / map / batch / prefetch |
| `deepgray/doc_anh.py` | `chep_ket_qua_ve_may` | `du_lieu.py` | only `import shutil, time` moved to the top of the file |
| `deepgray/du_lieu.py` | `bo_tep_theo_danh_sach` | — (new) | the code of cell ① of the BODMAS notebook turned into a function; row index kept as before |
| `deepgray/luu_ket_qua.py` | `luu_mo_hinh` | `luu_ket_qua.py` | drops the PyTorch branch (`mo_hinh.pt`) |
| `deepgray/luu_ket_qua.py` | `luu_mo_hinh_va_so_lieu` | `luu_ket_qua.py` | `ket_qua.json` gains `"deepgray": "6.0", "ban": "6 gọn"` at the top; the rest unchanged |
| `deepgray/luu_ket_qua.py` | `_sha256_tep`, `luu_hoan_tat` | — (new) | writes `HOAN_TAT.json` last |
| `deepgray/quy_trinh.py` | `chay_trung_lap`, `chay`, `chay_cnn` | `quy_trinh.py` | ① calls `bo_tep_theo_danh_sach(bang, ch.tep_bo)`; 7.2 → ⑨ call `effv2b0.huan_luyen` / `doc_anh` / `danh_gia`; writes HOAN_TAT.json |

Version 6 has 40 functions no longer in the compact build: 6 of `cnn_timm.py`, 1 `du_lieu.chep_ve_may`, 7 of `effv2b0/data.py` (the dropped functions listed in (a) and the two
merged ones), 26 of `effv2b0/{report, thamso, training}.py`. None of them was called by the version 6 notebook or by `quy_trinh.py`.

## (c) Equivalence checks that were run

| # | Check | Result |
|---|---|---|
| 1 | Import every `deepgray/` module without TensorFlow (kernel ① → 7.1, Python 3.11.9) | passed; `CauHinh` saved / reloaded equal; `CauHinh(**tham_so)` rebuilds from the version 6 `ket_qua.json` |
| 2 | Import `effv2b0`, `doc_anh`, `danh_gia`, `tuong_thich` with TensorFlow 2.21.0 / Keras 3.15.1 (CPU); `effv2b0.run_all_checks(only=[1, 2, 3])` | 3/3 PASS (5,919,312 parameters = keras.applications; 21 blocks; right shapes) |
| 3 | Build the 7.2 model (8 classes, 512 × 512, no ImageNet, seed 42) with the version 6 code and the compact code in two separate processes (`so_sanh_mo_hinh.py`) | identical `get_config()`; 5,929,560 parameters; **361/361 initial weight tensors identical number for number**; output on the same random batch: max\|Δ\| = 0.0; identical class weights |
| 4 | Trial ① → 7.1 of the new notebook, 60 files per class, kernel without TensorFlow | BODMAS: 130 s, 0 failed cells, 447 files → ② 338 → 1,752 PNGs, 12 outputs recorded · RawMal-TF: 383 s, 0 failed cells, 300 files (no timestamp table: ② smallest SHA-256, ⑥ random) → ② 248 → 1,298 PNGs |
| 5 | 7.2 → ⑨ and section 3 of the new notebook on the BODMAS trial images (1,616 train images, TensorFlow-CPU 2.21.0, 1 + 1 epochs, batch 4, ImageNet) | 312 s, 0 failed cells: 7.2a checks 3/3 PASS; 7.2c phase 1 → phase 2 run through; ⑧ ⑨ give figures; ✅ writes `mo_hinh.keras` 58 MB, `ket_qua.json`, `HOAN_TAT.json`; 3.1 reloads the model with identical predictions on **68/68** test images; 3.2 recomputes from `danh_sach_anh.csv` and matches the saved figures (test, val); 3.3 predicts 8 images; 3.4 inventory ✔ COMPLETE, SHA-256 match |
| 6 | 7.2 → ⑨ with the version 6 code and the compact code on the same 140 small images (48 train / 46 test / 46 val, 8 classes), same CauHinh (ImageNet, 1 + 1 epochs, batch 4, seed 42), CPU 1 thread, `TF_DETERMINISTIC_OPS=1`, two separate processes (`so_sanh_7_2.py`) | **identical number for number**: per-epoch loss / accuracy / macro-F1 equal (phase 1 loss 2.144769, phase 2 1.972096), test predictions 46/46 and val 46/46 identical, max\|Δ probability\| = 0, head weights after training max\|Δ\| = 0, test accuracy 30.43 % / val 26.09 % in both (the image set is far too small for meaningful figures, only to compare the two code bases) |
| 7 | Real run ① → 7.1 BODMAS (17,890 files, empty ② cache) then `kiem_tra_v6_gon.py bodmas` | 8,201 s = 2 h 17 min (② file reading 1,589 s, J_sample 322 s, exact J 810 s · 7.1 165 s · writing 13,717 PNGs 5,219 s, USB disk), 0 failed cells, 12 outputs recorded. Against `F:\DeepGray_Colab_v6\ket_qua_v6`: ② kept 10,112 / 17,890, 7,404 groups, removed 7,778 (identical); `ket_qua_loc.csv` identical cell by cell in 12 / 13 columns (file, sha256, nhan, group_id, giu_lai, ly_do, dai_dien, so_file_nhom, lan_nhan, nhom_lon, thoi_gian, duong_dan); `bang_do_nhay.csv`, `nhom_lan_nhan.csv`, `nhom_lon.csv` identical; `danh_sach_anh.csv` identical cell by cell in all 11 columns (`id`, `anh_xam` included); **13,717 / 13,717 PNGs identical pixel for pixel** (train 9,673 / test 2,022 / val 2,022, 3,605 augmented images; 2 groups of pixel-identical images in train/worm as in the old build), 2.41 GB. The only differences: the report column `J_max` differs in 4 / 17,890 cells (max \|Δ\| = 0.0048) and the edge table `canh_jaccard.csv` (500,942 edges vs 500,953) — caused by the exact-J cache of the old run, not by the code; measured in detail in (d). |
| 8 | Real run ① → 7.1 RawMal-TF (20,163 PE files, 28.6 GB, empty ② cache) then `kiem_tra_v6_gon.py rawmal` | 7,812 s = 2 h 10 min (② file reading 1,603 s, J_sample 460 s, exact J 15,861 pairs 1,639 s · 7.1 66 s · writing 14,512 PNGs 3,971 s), 0 failed cells, 12 outputs recorded. Against `F:\DeepGray_Colab_v6_rawmal\ket_qua_v6_rawmal`: ② kept 13,434 / 20,163, 10,030 groups, removed 6,729 (identical); `ket_qua_loc.csv` identical cell by cell in **all 13 columns** (`J_max` included); `canh_jaccard.csv` (634,055 edges) identical row by row; `bang_do_nhay.csv`, `nhom_lan_nhan.csv`, `nhom_lon.csv` identical; `danh_sach_anh.csv` identical cell by cell in all 11 columns; **14,512 / 14,512 PNGs identical pixel for pixel** (train 9,140 / test 2,686 / val 2,686; 1,078 augmented images, all dropper), 2.75 GB; 1,639 groups of pixel-identical images = 1,639 SHA-256 present in 2 classes of the dataset, as in the old build. Unlike BODMAS, the edge table matches too: the recorded ② output of the old RawMal run (`ket_qua_v6_rawmal/dau_ra_notebook/b2_khu_trung_lap.json`) shows it also computed exactly 15,861 exact J pairs itself (2,460 s; 14,443 files newly read, 5,720 from the file-reading cache), taking no exact J from the pooled cache. |
| 9 | Colab 7.2 → ⑨ (run by the user on 2026-11-12, A100) against the original version 6 on the same test / val images | BODMAS: test 84.22 % / 81.45 (old 84.22 / 81.45), val 82.54 % / 69.34 (82.59 / 69.49; 1 image / 2,022 apart); phase 1 9 epochs, best 6 (test macro-F1 0.6753 vs 0.6750), phase 2 27 epochs, best 20 (0.8145 = old). RawMal-TF: test 78.78 % / 72.65 (78.78 / 72.65), val 78.18 % / 72.61 (78.18 / 72.67); phase 1 6 epochs, best 3, phase 2 17, best 10 (0.7265 = old). Training time 1,326 s / 866 s (old 623 / 422 s on an RTX PRO 6000). Source: `ket_qua.json`, `HOAN_TAT.json` on Drive (04:26 and 04:56 UTC); diagram and per-family F1: https://claude.ai/artifact/2um5sodR5HrNyHA4WH2mdK |
| 10 | The new cell 0.2 (raw data on Drive) on a fake Drive tree + fake Colab disk, fake `google.colab` (`thu_o_0_2_du_lieu.py`); the notebook headless after editing section 0 (`chay_notebook_v6_gon.py thu bodmas` then `thu72 bodmas`) | 17 / 17 checks passed (wrapping folder / extra files / several sources / missing file / other size / no source / zip in `DoAn/` / `dung_lai_mo_hinh` / nested level / `CHI_LAY_THEO_DANH_SACH = False` / wrong dataset / other folder name; extracted files identical byte for byte, zip intact). `thu bodmas`: 14 cells, 0 errors, 153 s, 447 files → 1,752 PNGs; `thu72 bodmas`: 13 cells, 0 errors, 212 s. Not run on a real Colab with the raw data on Drive. |
| 11 | The `bodmas5` dataset (2026-11-16, README section 8): `thu_o_0_1_zip.py 6` scenario 14; `bodmas5/test_theo_danh_sach.py`; headless notebook `thu` / `thu72 bodmas5`; real run | ① 8,499 → 5,645 files, ② 0 removed, ⑥ == the 8-class Colab run (0 differences); `thu bodmas5` 80 → 430 PNGs (64 s); `thu72 bodmas5` 2 + 2 epochs TF-CPU 194 s, ✅ 3.1 0/15 differ, 3.4 ✔; real run ① → 7.1 + `kiem_tra_bodmas5.py`: finished 2026-11-16 13:36 after 2,130 s (35.5 min, local machine): ① 8,499 → 5,645, ② 0 removed (170,956 pairs saved, 13,762 pairs with J ≥ 0.7), ⑥ 3,387 / 1,129 / 1,129, 7.1 3,017 extra images → 8,662 PNGs (train 6,404); `kiem_tra_bodmas5.py` 10/10 passed: 5,645 originals (class, name, split) == the 8-class Colab run, 3,017 augmented images (class, split, transform, source, name = pixel SHA-256) == the 8-class Colab run, 5,645 original PNGs **identical pixel for pixel** to `ket_qua_bodmas/` (the local 8-class run, 0 differences), the 3,017 augmented PNGs with the same names all exist in the 8-class run, `ket_qua_loc.csv` = `tep_giu_bodmas5.csv`, `dau_ra_notebook/` complete for ① → 7.1 |

## (d) Changes in behaviour (beyond the code layout)

- Unchanged: every parameter, the order of the steps, the split method, the augmentation, the layout and names of the result files (`anh_xam/<split>/<family>/*.png`, `danh_sach_anh.csv`
  with its columns, `ket_qua_loc.csv` …), the training and evaluation functions.
- `ket_qua.json` gains 2 keys `deepgray`, `ban`; the results folder gains `HOAN_TAT.json` (written last).
- ① of BODMAS: the trojan files are dropped by the function `du_lieu.bo_tep_theo_danh_sach` and the parameter `CauHinh.tep_bo` (recorded in `ket_qua.json`), instead of loose code in a notebook cell.
- Cell 0.2 on Drive (afternoon build of 2026-11-12): `BO_DU_LIEU` names the dataset of the open `DoAn_v6_gon_<dataset>/` folder (recognised by its name, by `ket_qua_<dataset>/` or by the `BO_DU_LIEU` line in the notebook); `CHE_DO = "chay_du"` looks for the **raw data** zip / folder (in `DoAn_v6_gon_<dataset>/`, `du_lieu*/` inside it, or `MyDrive/DoAn/`), reads the index, compares with `du_lieu/danh_sach_tep_<dataset>.csv` (class + name + size), extracts exactly those files to `/content/du_lieu_<dataset>/`, deletes extra files on the machine, writes `ket_qua_<dataset>/nguon_du_lieu.json`; a missing file or no source stops the run; the zip on Drive is not deleted. `CHE_DO = "dung_lai_mo_hinh"`: no raw data needed, section 3 only (① and 7.2a refuse to run). Cell 0.4 on Colab without 0.2 raises an error. The morning build (extracting `ket_qua_<dataset>.zip` of grayscale images then deleting the zip) is gone.
- The 📊 cell only reads `ket_qua_*/ket_qua.json` in the `DoAn_v6_gon_*/` folders on Drive (bodmas, rawmal; locally: the project folder) and also prints the per-class F1 table; the `ket_qua.json` of versions 5 / 5 xóa family are no longer copied.
- Explicit input (noon 2026-11-13, user request): cell 0.1 takes ONE raw-data source written in `ZIP_DU_LIEU` (one line per notebook for its dataset: bodmas
  `MyDrive/Dataset_Bodmas_8/BODMAS_8_category_57207_file.zip`, rawmal `MyDrive/Dataset_Rawmal/RawMal_TF_type_5lop.zip`; `dong_goi_v6_gon.py` changes this line together with `BO_DU_LIEU`) (a zip file, a folder holding exactly one zip,
  or an extracted folder); `tim_nguon_du_lieu`, `_duyet`, `la_zip_du_lieu` (the My Drive scan) are gone. 0.1 reads the index (`quet_zip` / `quet_thu_muc`, `gom_muc`, `doi_chieu`
  moved verbatim from 0.2) and prints the per-class input control table; a missing file → stop in 0.1 (writes `tep_thieu_<dataset>.csv`). 0.2 keeps only `trich_ve_may` + `nguon_du_lieu.json`.
  The extracted files are identical to the old method (same `doi_chieu`, same `trich_ve_may`); tried on the fake Drive with `thu_o_0_1_zip.py`.
- Section 0 (2026-11-13, after cell 0.1 of the reference notebook `DeepGray_EffNetV2B0_Colab.ipynb`): every path constant (`BO_DU_LIEU`, `CHE_DO`, `DRIVE_GOC`, `TEN_DU_AN`, `TEN_MA`,
  `TEN_KET_QUA`, `DU_LIEU_GOC`, `WORK_DIR`, `SO_LUONG_CHEP`, `CHI_LAY_THEO_DANH_SACH`, `GAN_LAI_DRIVE`) gathered in the "PATHS (edit only here)" block at the top of 0.1; 0.1 mounts Drive, finds the project
  folder and the raw data (`la_thu_muc_goc`, `tim_thu_muc_goc`, `tim_nguon_du_lieu`, … moved verbatim from 0.2), prints the code / results / data trees; 0.2 only reads the index, compares and extracts
  (`quet_zip`, `gom_muc`, `doi_chieu`, `trich_ve_may` verbatim). The extraction result is unchanged; fake Drive 24/24.
- Cell 0.2 (2026-11-13): `trich_ve_may` copies LOOSE files with `SO_LUONG_CHEP` = 8 threads (`_chep_tep_roi`, 3 attempts on an I/O error); zip entries are still read sequentially by offset.
  Reason measured on Colab on 2026-11-12: 20,913 loose BODMAS files copied sequentially at 0.74 s per file whatever the size (4 batches of 2,000 files each ≈ 1,500 s although the volume went 1.3 → 0.5 GiB), 4 h 24 min in total.
  The extraction result is unchanged (same files, same sizes, checked after copying); fake Drive 24/24.
- The ⚙️ cell: `CHAY_GIAI_DOAN_1` defaults to `True` (mandatory on Colab; locally the environment variable `DEEPGRAY_GIAI_DOAN_1=0` lets ① → 7.1 replay their recorded output when only
  7.2 → ⑨ are tried); `thu_muc_du_lieu` on Colab = the folder 0.2 just extracted; `tep_thoi_gian` = `bodmas/bodmas_metadata.csv` in the code folder; the ② cache on Colab in `/content/cache_<dataset>/`
  (recomputed every session, no longer dependent on the cache history described below). Cell ① removes the old `HOAN_TAT.json` when it starts; 7.1 deletes the old `anh_xam/` before writing (the function `luu_anh_xam`
  always did). Version 6 had `du_lieu.chep_ve_may` copying the raw data from Drive to the Colab machine by a fixed path; cell 0.2 by file list replaces it.

- **Step ② recomputed from an empty cache gives the same filtering result, but the edge table and the `J_max` column differ from the old build in the report part.** The recorded ② output of the original version 6 (`ket_qua_v6/dau_ra_notebook/b2_khu_trung_lap.json`) shows that run took J_sample from the cache `j_mau_213fa781eb581525.npz` and *computed 0 exact J pairs*: all its exact J values came from `cache/jaccard_chinh_xac_n16.pkl`, a pooled file of 156,924 pairs from earlier runs (2026-11-02). The function `tinh_J_gan_nguong` flags every pair found in the cache as *exact*, so the old build has 159,496 exact edges while the compact build (empty cache, 45,599 newly computed) has 50,457. Measured on BODMAS: the 500,942 shared edges have 100 % identical `J_mau` and `J_minhash`; the 109,035 edges exact in the old build / sampled in the compact one **all** sit in the old cache and not in the new one; the 7 opposite edges **all** sit in the new cache; the 50,450 edges exact in both have equal J; the 11 edges only in the old build are tier-1 skipped pairs (J_sample NaN) whose exact J ≥ 0.4 was in the old cache, so they were still written to the report table. Because near-threshold pairs always get an exact J before the decision (the version 6 code is unchanged), the groups / kept / representatives match file by file; only `J_max` (max J of the edges touching a file) differs in 4 / 17,890 cells. Consequence: `canh_jaccard.csv` and `J_max` depend on the ② cache history of the machine; to compare two runs, compare `ket_qua_loc.csv` without the `J_max` column (`kiem_tra_v6_gon.py` does exactly that).

- **2026-11-16, third dataset `bodmas5` (BODMAS-5; README section 8).** `CauHinh` gains `tep_giu`, `tep_canh_tham_chieu`; new functions `du_lieu.giu_tep_theo_danh_sach`, `trung_lap.ket_qua_theo_danh_sach`, `bang_canh_giu_lai`, `mau_cap_giu_lai`; `quy_trinh.chay_trung_lap` / `chay` branch on `tep_giu` (② funnel label); notebook: cell 0.1 accepts three datasets (`BO_KHAC` instead of `BO_KIA`, `LOP_BO` with three keys), 0.3 checks `tep_giu` / `canh`, the ⚙️ `BO` block for three datasets, ① keeps by list, ② does not de-duplicate again, the ② report and visual check have their own branch, ✅ funnel label. **The bodmas / rawmal datasets behave as before** (`tep_giu = None` → every function runs as before; file set, images, split unchanged). The third Drive package `DoAn_v6_gon_bodmas5/` is produced by `chuyen_bo_v6_gon.py` (the bodmas5 dataset is not told about RawMal-TF in the text).

## (e) Re-running the checks

The scripts live in the scratchpad of the working session (see the memory note `deepgray-v6-gon`): `doi_chieu_ast.py` (table (b)), `so_sanh_mo_hinh.py` ((c) #3),
`chay_notebook_v6_gon.py` (headless notebook: `thu` / `that` / `thu72` × `bodmas` / `rawmal`), `kiem_tra_v6_gon.py <dataset>` (compares every PNG with the original version 6; `ket_qua_loc.csv` compared on every column except `J_max`, see (d)),
`so_sanh_7_2.py` ((c) #6), `tach_thu_muc_v6_gon.py` (2026-11-12: notebook / README / handover edited for the one-folder-per-dataset layout), `thu_o_0_2_colab.py` (tries the Colab branch of cell 0.2 on a fake Drive tree), `sua_du_lieu_goc_v6_gon.py` (afternoon 2026-11-12: notebook edited for the raw data on Drive, built `du_lieu/danh_sach_tep_<dataset>.csv`, copied `bodmas_metadata.csv`), `thu_o_0_2_du_lieu.py` (tries the new cell 0.2 on a fake Drive), `sua_tai_lieu_du_lieu_goc.py` (README / handover), `dong_goi_v6_gon.py` (Drive package: `v6_gon/DoAn_v6_gon_<dataset>/DeepGray_v6_gon/`, notebook without output; `zip_du_lieu <dataset>` zips the raw data per class when needed), `kiem_tra_goi_v6_gon.py` (checks the package).

## (f) English compact build (2026-11-23) — `F:\DeepGray_Colab_v6_compact_perfile`

- The Vietnamese compact build (one notebook; datasets `bodmas` / `rawmal` / `bodmas5` chosen in cell 0.1) translated to English in full: identifiers (modules, functions, variables, `Config` fields, notebook variables, environment variables), the names of the result files
  and folders, the CSV column names and categorical values, the notebook text, this document and the README. The table of README section 0.1 lists the old and new names side by side.
- Logic unchanged, verified by `check_equiv.py`: the Python token stream of every module of `deepgray/`, `effv2b0/`, `run_pipeline.py` and of every notebook code cell equals the Vietnamese one up to a
  consistent renaming of identifiers (per scope and per attribute receiver) and the contents of string literals; 21 of 23 modules and 28 of 29 code cells are equivalent
  (`config.py`, `pipeline.py`: the Vietnamese `cau_hinh.py` / `quy_trinh.py` of this build declare `tep_giu` / `tep_canh_tham_chieu` and the `if ch.tep_giu` block three times after repeated patching;
  a dataclass keeps the last declaration and the repeated block calls `giu_tep_theo_danh_sach` on an already reduced table, so the behaviour is the same; the English modules, like the random-split build, declare them once). Deliberate differences: the 📊 cell
  also reads the `ket_qua_*/ket_qua.json` of the earlier Vietnamese builds (`DoAn_v6_gon_*/`) through a key table; `plots._fmt` uses the comma as thousands separator.
- Data files: every row of the `bodmas/` and `data/` CSVs is byte-identical to the Vietnamese files; only the header line was translated (and the `reason` text of `dropped_trojan_files.csv`);
  `SOURCE_bodmas5.json` records both the new and the old SHA-256 of the three bodmas5 CSVs; `bodmas/bodmas_metadata.csv` (12.1 MB, header already English) is copied unchanged from the Vietnamese build.
- Step ⑧ evaluates the **val** split and step ⑨ the **test** split (README section 0.5; the Vietnamese compact build names them the other way round, its figures are quoted with the old names).
- Runtime checks of this build and how to re-run them: README section 0.3 (`make_trial_data.py`, `run_trial_pair.py`, `compare_trial.py`, `same_outputs.py`, `run_equiv_compact.py` in the scratchpad `en/compact/`);
  the English notebook and the Vietnamese compact notebook were run on the same local trial files and their ① → 7.1 outputs compared (v6: see the table).

- **Step numbering of 2026-11-24** (README section 0.6): ⑤ split · ⑥ balancing by augmentation · ⑦ train the CNN. Cells ⑤ and ⑥ swapped places, the `%%step` names, the funnel keys of `results.json` were renamed, `pipeline.run()` calls the split before the balancing rule. The comparison against the Vietnamese build in (b) and (c) therefore no longer holds token for token for `deepgray/{pipeline, record, save_results, config}.py` and the moved cells; the outputs on the trial files of 2026-11-23 are unchanged (README 0.6, checks of 2026-11-24).

## 2026-12-02 · PE filter at ① and per-file de-duplication (policy C′) at ②

**Why.** The report (§3.3.1, Table 3.4) says that step ① keeps only files with an MZ header and a PE signature, but the code never applied that filter: on BODMAS
120 benign files of DikeDataset that are Office documents (60 ZIP/OOXML, 40 OLE2), 12 other non-MZ files and 8 MZ files without a PE signature went through
the whole pipeline (11.3 % of the 1,062 benign files kept after ②; 22 of the 212 benign test images of the temporal run). And §3.6.1 (1) of the report lists as a
limitation that BODMAS still contained near-duplicates inside mixed-label groups (`mixed_label = "keep"`: 30,104 pairs with J ≥ 0.7 among the 10,112 kept files,
7,031 of them with two labels). Both are fixed in this build.

**What changed (code).**
- `deepgray/data.py`: `pe_check` (reads the header only: `MZ` at 0, `PE\0\0` at `e_lfanew`) and `keep_pe_files`, called at ① after `drop_files_by_list`; the removed
  files are written to `results_<dataset>/non_pe_files.csv` with the reason and the first bytes.
- `deepgray/dedup.py`: `Config.dedup_method = "per_file"` (policy C′, function `per_file_selection`): J is computed for **every** candidate pair
  (`J_sample_pairs` / `exact_J_near_threshold` with `skip_connected = False`; the union-find method skipped the pairs already inside a group); files are visited
  earliest first and a file is removed when it has J ≥ τ with an already kept file of its class (reason `near_duplicate`, the kept file recorded as witness in
  the column `representative`); then every kept file that has J ≥ τ with any file of another class, kept or not, is removed too (reason `label_conflict`).
  `mixed_label` is ignored; `group_id` / `mixed_label` / `large_group` are still reported, for information only. `dedup_method = "union_find"` (default) is the
  unchanged behaviour of every earlier run (RawMal-TF keeps it with `mixed_label = "drop"`). The sensitivity table gets a column *Removed label conflict*;
  `warnings`, `sample_removed_pairs` and the ② report cell know the new reasons.
- `deepgray/pipeline.py`, notebook cells ① and ⚙️: the PE filter and `dedup_method` are wired in (BODMAS 8-class builds: `per_file`; BODMAS-5 builds: the list).

**Result of the local run (2026-12-02, `F:/DeepGray_Colab_v6_gon/ket_qua_bodmas_C_prime/`, same files as version 6 read from their current folders):**
① 17,890 files after the trojan-family drop → PE filter removes 120 (all benign) → 17,770 files into ②;
② `per_file`, τ = 0.7: **7,421 files kept** (backdoor 1,413, benign 942, downloader 312, dropper 48, ransomware 79, trojan 2,339, virus 145, worm 2,143); removed: near_duplicate 10,133, label_conflict 216,
sha256 0. Checks: pairs with J ≥ 0.7 among kept files = 0; kept files with a near-duplicate of another class
anywhere in the input = 0; the union-find/drop result on the same edges (policy A, 7,190 files)
is a subset of the C′ result: True; its 7 malware classes equal the drop result of the 2026-11-12 run file by file: True
(the groups are unchanged, so the extra J values change nothing for union-find). Candidate pairs 1,685,036, J_sample computed for all of them,
exact J near a threshold 243,768.

**BODMAS-5 (list of 2026-12-02)** = the kept files of the 5 shared classes: **4,061 files, 4.0 GiB** (backdoor 1,413, downloader 312, dropper 48, virus 145, worm 2,143); `bodmas/kept_files_bodmas5.csv`,
`bodmas/jaccard_edges_bodmas5.csv` (pairs with a computed J in the 8-class run whose both files are in the list, only J ≥ 0.5 kept (5,448 pairs; J ≥ 0.7: 0)), `data/file_list_bodmas5.csv`, `bodmas/SOURCE_bodmas5.json` replaced. The list is **not**
a subset of the 2026-11-16 list (5,645 files: the per-file rule keeps chained variants that union-find collapsed), so the raw data of the BODMAS-5 builds is now the
**8-class zip** `MyDrive/Dataset_Bodmas_8/BODMAS_8_category_57207_file.zip` (cell 0.1 takes only the files of the list); `Dataset_Bodmas_5/Bodmas_5malware.zip` is no longer used.

**Colab runs to redo:** the 2 eight-class builds (② recomputed on Colab, slower than before because nothing is skipped) and the 3 BODMAS-5 builds (list only).
The figures quoted in the sections below (5,645 / 10,112 / 17,890 files, 1,311 or 30,104 near-duplicate pairs kept, mixed-label groups kept whole) describe the
runs **before** this change and are kept as history. Tests: `test_dedup_v2.py` (21 checks on synthetic files: PE filter, toy graph, end-to-end `deduplicate`).

## 2026-12-05 · Image memory table for ③ ④

Outside the version 6 algorithm: an optional table (`deepgray/image_cache.py`, `Config.image_cache_dir`; `None` = off) that lets a run reuse the 512 × 512 image an earlier run
built for exactly the same file content, instead of converting the file again. Full description and tests: `README.md`, section of 2026-12-05.

- `deepgray/pca.py`: `image_of_file(path, variance, size)` = `image_from_bytes(read_bytes(path), variance, size)`; `image_from_bytes` holds the two lines that
  `image_of_file` held (`pca_keep_variance(bytes_to_grayscale(b)[0], variance)` then `resize_square`). Same calls, same pixels; the function-by-function table of (b) therefore
  shows `image_of_file` as different and `image_from_bytes` as new. `ImageStore.__init__` has one more argument (`cache=None`) and `__missing__` asks the table first when
  one is given.
- New: `deepgray/image_cache.py` (`ImageCache`, `open_cache`, `conversion_fingerprint`, `sha256_bytes`, `libraries`); `Config.image_cache_dir`, `Config.image_cache_verify`.
- Measured on 2026-12-05: with the table off, with an empty table and with a full table, `pipeline.run` and the notebook cells ① → ⑥ write the same `images/` tree file by
  file and the same `image_list.csv` (synthetic files); on 75 real BODMAS files the reused image equals a fresh conversion 75/75. Not run on Colab.
