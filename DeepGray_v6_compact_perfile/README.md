<!-- assembled by assemble_compact.py (English compact build, 2026-11-23) -->
# DeepGray · the 9-step pipeline (Google Colab) — v6 compact (English build 2026-11-23): EfficientNetV2-B0 on BODMAS, BODMAS-5 and RawMal-TF

## 2026-12-05 · Image memory table for ③ ④ (`deepgray/image_cache.py`)

**Why.** Until now every run converted every file kept by ② from its bytes (③ bytes → grayscale, ④ PCA 95 % → 512 × 512), even when exactly the same file had already been
converted by an earlier run: the same dataset run again, a session cut midway and started again, BODMAS-5 (its 4,061 files all passed ② in the BODMAS 8-class run). The conversion
stays in the pipeline; one check is added in front of it (user request of 2026-12-05): **was the grayscale image of this file already built by an earlier conversion? Yes → that image
is used. No → the file is converted from its bytes as before and the image is recorded in the table for the later runs.**

**How it works.**
- **Key = SHA-256 of the file content**, computed from the bytes read at lookup time (never the file name, never a hash copied from another table), together with the conversion
  signature `pca<variance>_<size>px_<fingerprint>`. The fingerprint (12 hex digits) is the SHA-256 of the source of the code that decides the pixels: `grayscale.py`,
  `pca_keep_variance`, `resize_square`, `image_from_bytes` (`pca.py`) and `read_bytes` (`data.py`). Another variance, another image size or an edit of that code gives
  another signature, hence a new, empty table: an image built another way is never reused.
- **Table** = the folder `Config.image_cache_dir` (notebook: `IMAGE_CACHE` in cell 0.1, default `MyDrive/DeepGray_image_cache`; `None` = off, the behaviour before):
  `<signature>/index.csv` (sha256, k, file_size, width, height, created) · `<signature>/<first 2 hex digits>/<sha256>.png` (the 512 × 512 image, 8-bit, 1 channel) ·
  `<signature>/info.json` (parameters, fingerprint, library versions of the run that created the table). Only the **original** image of a file is stored, once per file content,
  whatever its class, split or dataset; the augmented images of ⑥ are never stored there.
- **Lookup** (`ImageCache.get`, called by `ImageStore` whenever the image of a file is needed): read the bytes → SHA-256 → is there a row in `index.csv` and a readable
  512 × 512 single-channel PNG? → the saved image and its k are used, ③ ④ are skipped. Otherwise ③ ④ run as before (`pca.image_from_bytes`), the PNG is written (temporary name,
  then renamed) and a row is appended (written to disk every 50 rows and at the end of ⑥). A missing, truncated or wrong-size PNG and a damaged row count as "not there": the file is
  converted again.
- **Verification in every run:** the first `Config.image_cache_verify` (10) reused images are also rebuilt from the bytes and compared with the saved ones. Identical, or
  different by at most 1 grey level, is accepted; a larger difference or another k sets the table aside for the rest of the run (every image is rebuilt from the bytes and the
  table is rewritten).
- The 💾 cell of ⑥ (and `pipeline.run`) prints how many files had their image reused / built and added / built again and the result of the verification, and writes
  `results_<dataset>/image_cache.json`.

**What changed (code).** New `deepgray/image_cache.py` (`ImageCache`, `open_cache`, `conversion_fingerprint`). `deepgray/pca.py`: `image_of_file(path)` is now
`image_from_bytes(read_bytes(path))` (the same three calls, the same pixels) and `ImageStore` takes `cache=None`. `deepgray/config.py`: `image_cache_dir = None`,
`image_cache_verify = 10`. `deepgray/pipeline.py` and `run_pipeline.py --sample`: the table is opened at ③ ④ and reported after the PNGs are saved. Notebook: cell 0.1
(`IMAGE_CACHE` in the PATHS block, `IMAGE_CACHE_DIR`, one line in the path summary), ⚙️ (the two `Config` parameters), ④ (`cache=dg.image_cache.open_cache(CFG)`), 💾 6c
(the report) and the markdown of the title, section 0, ⚙️ and ④. Steps ① ② ⑤ ⑥ ⑦ ⑧ ⑨ are untouched; with `image_cache_dir = None` every image is built from its bytes as before.

**Drive space.** ≈ 173 KB per image (mean of the 4,044 original val + test PNGs of the BODMAS run of 2026-11-12: 682.3 MB) → ≈ 1.7 GB per 10,000 files; the 7,421 files kept by the
per-file rule in the local BODMAS run of 2026-12-02 would take ≈ 1.3 GB. The folder can be deleted at any time: the next run converts every file again. Use the table from **one
Colab session at a time** (`index.csv` is one file; two sessions adding rows to it at the same time is not supported).

**Tests (2026-12-05, local machine).**
- `test_image_cache.py`, 33 checks on 8 synthetic files (one per width of the ③ table, 32 … 1024): table off = empty table = full table, pixel for pixel and k for k; same bytes
  under another file name and class → reused; missing / truncated / wrong-size / RGB PNG → converted again; a saved image altered by hand → caught by the verification, table set
  aside, every image rebuilt, table rewritten; one pixel off by 1 → accepted as rounding; variance 0.90 or size 256 → their own empty tables; half a row at the end of
  `index.csv` → skipped; a file asked several times in one run counts once.
- `it_pipeline.py`, 14 checks: `pipeline.run` (① → ⑥, ⑦ → ⑨ stubbed) on 58 synthetic PE-shaped files (54 kept by ②, 110 PNGs), five runs — table off, empty, full, damaged
  as by a cut session (5 rows lost, 7 PNGs missing), full again: `images/` identical file by file and `image_list.csv` identical in all five; reused / built / built again
  = 0/54/0, 54/0/0, 42/5/7, 54/0/0.
- Notebook, headless (nbclient): cells 0.1, 0.4, ⚙️ and ① → ⑥ (rawmal configuration, 52 synthetic files, 50 kept) run three times — table off, empty, full: 0 failed cells,
  260 PNGs identical in the three runs, `image_list.csv` identical; 50 built then 50 reused, 10 verified identical.
- 75 real BODMAS PE files (15 per class of backdoor, downloader, dropper, virus, worm; read as bytes only): reused images identical to a fresh conversion 75/75. Time per file on
  this machine (files already in the Windows file cache, table on the local SSD): ③ ④ conversion 126 ms with the table off, 140 ms with an empty table (conversion + PNG + row),
  5 ms with a full table (read the bytes + SHA-256 + read the PNG). The conversion time grows with the grayscale width: 3 ms at W = 32 … 403 ms at W = 1024.

**Not tested:** a real Colab run with the table on Drive (reading and writing the PNGs and `index.csv` through the Drive mount; the time saved on Colab is not measured); a table
filled on one machine and read on another CPU / numpy build (the per-run verification exists for this case). The other builds (`v6_random8_perfile`, `v6/7/8_random_perfile`,
the compact builds) do not have the table.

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

## 0. This build: English translation (2026-11-23) of the Vietnamese v6 compact build (2026-11-12 → 16)

### 0.1 English build — what changed on 2026-11-23

Everything a reader sees is now English: the code (module, function, variable and parameter names), the notebook (markdown, comments, printed messages, chart labels),
the names of the result files and of the CSV columns, this README and the handover document. **The logic did not change.** The translation was checked token by token:
the Python token streams of every module and of every notebook code cell were compared with the Vietnamese build (`check_equiv.py`), allowing only a consistent renaming of
identifiers and different string contents; 21 of the 23 modules and 28 of the 29 code cells are equivalent: `config.py` and `pipeline.py` differ only because the Vietnamese `cau_hinh.py` / `quy_trinh.py`
of this build declare the `tep_giu` / `tep_canh_tham_chieu` fields and the `if ch.tep_giu` block three times (patched repeatedly; a dataclass keeps the last declaration and the repeated block calls the same
function on an already reduced table, so the behaviour is the same — the English modules declare them once, like the random-split build), and the 29th code cell (the 📊 cell) deliberately gained a few lines so that it can also read
the results of the earlier Vietnamese builds. The data rows of every CSV in `bodmas/` and `data/` are byte-identical to the Vietnamese files; only the header line (and the
`reason` text of `dropped_trojan_files.csv`) was translated. Source of this build: `F:\DeepGray_Colab_v6_gon` (the Vietnamese v6 compact build, 2026-11-12 → 16: one notebook, the dataset `bodmas` / `rawmal` / `bodmas5` chosen in cell 0.1); the translated
modules are those of the English random-split build `F:\DeepGray_Colab_v6_random` (2026-11-23), token-identical except `__variant__`.

| Vietnamese build | English build |
|---|---|
| working folder `F:\DeepGray_Colab_v6_gon` · Drive `DoAn_v6_gon_<dataset>/` · code folder `DeepGray_v6_gon/` · notebook `DeepGray_v6_gon.ipynb` | `F:\DeepGray_Colab_v6_compact_perfile` · Drive `DeepGray_v6_compact_perfile_<dataset>/` (`bodmas`, `rawmal`, `bodmas5`) · code folder `DeepGray_v6_compact_perfile/` · notebook `DeepGray_v6_compact_perfile.ipynb` |
| `__ban__ = "6 gọn"` | `__variant__ = "6 compact perfile"` (`__version__` stays `"6.0"`) |
| `deepgray/{du_lieu, trung_lap, anh_xam, can_bang, chia_tap, tang_cuong, luu_ket_qua, doc_anh, danh_gia, tuong_thich, cau_hinh, quy_trinh, hien_thi, ghi_lai}.py` | `deepgray/{data, dedup, grayscale, balance, split, augment, save_results, image_loader, evaluate, compat, config, pipeline, plots, record}.py` (`pca.py` unchanged) |
| `CauHinh` with fields `thu_muc_du_lieu, lop, tep_thoi_gian, tep_bo, tep_giu, tep_canh_tham_chieu, nguong, giu_file, lan_nhan, kich_thuoc, tang_cuong, thu_muc_ket_qua, …` | `Config` with fields `data_dir, classes, timestamp_file, drop_list, keep_list, reference_edges, threshold, keep_rule, mixed_label, image_size, augmentation, results_dir, …` (every field renamed, same order, same defaults; the full list is in `deepgray/config.py`) |
| `effv2b0/huan_luyen.py` | `effv2b0/train.py` (the other effv2b0 modules keep their names) |
| `chay_quy_trinh.py` (`--chi-trung-lap`, `--chi-cnn`, `--tao-mau`) · `DOI_CHIEU_BAN_6.md` · `quy_trinh_deepgray.png` | `run_pipeline.py` (`--dedup-only`, `--cnn-only`, `--sample`) · `CROSSCHECK_V6.md` · `deepgray_pipeline.png` |
| `bodmas/tep_giu_bodmas5.csv` (`lop,ten,sha256,group_id,so_file_nhom,lan_nhan,nhom_lon,J_max,dai_dien,thoi_gian`) | `bodmas/kept_files_bodmas5.csv` (`label,filename,sha256,group_id,group_size,mixed_label,large_group,J_max,representative,timestamp`) |
| `bodmas/canh_jaccard_bodmas5.csv` (`file_i,nhan_i,file_j,nhan_j,J,chinh_xac,J_mau,J_minhash`) | `bodmas/jaccard_edges_bodmas5.csv` (`file_i,label_i,file_j,label_j,J,exact,J_sample,J_minhash`) |
| `bodmas/bo_tep_trojan.csv`, `bodmas/family_chung.csv`, `bodmas/NGUON_bodmas5.json` | `bodmas/dropped_trojan_files.csv`, `bodmas/shared_families.csv`, `bodmas/SOURCE_bodmas5.json` |
| `du_lieu/danh_sach_tep_<dataset>.csv` (`lop,ten,byte`) | `data/file_list_<dataset>.csv` (`label,filename,file_size`) |
| results folder `ket_qua_<dataset>/`: `anh_xam/`, `danh_sach_anh.csv`, `ket_qua.json`, `mo_hinh.keras`, `HOAN_TAT.json`, `dau_ra_notebook/`, `nguon_du_lieu.json`, `ket_qua_loc.csv`, `bang_do_nhay.csv`, `canh_jaccard.csv`, `nhom_lan_nhan.csv`, `nhom_lon.csv`, `hinh/`, `tep_thieu_<dataset>.csv` | `results_<dataset>/`: `images/`, `image_list.csv`, `results.json`, `model.keras`, `DONE.json`, `notebook_outputs/`, `data_source.json`, `dedup_results.csv`, `sensitivity_table.csv`, `jaccard_edges.csv`, `mixed_label_groups.csv`, `large_groups.csv`, `figures/`, `missing_files_<dataset>.csv` |
| `image_list.csv` columns `ten, lop, tap, tang_cuong, tham_so, tu_anh, thoi_gian, kich_thuoc, du_doan, duong_dan, anh_xam` | `filename, label, split, augmentation, aug_params, source_image, timestamp, file_size, prediction, path, image_path` |
| `results.json` keys `ban, tham_so, so_anh, lop, bang_do_nhay, lich_su_train` (history: `lich_su, tap_chon, pha_1/pha_2 {epoch_da_chay, epoch_tot_nhat, f1_chon_tot_nhat, giay}, giay, moi_truong`; per epoch `pha, loss, acc, loss_chon, acc_chon, f1_chon, giay`) · metrics `tap, so_anh` | `variant, params, image_counts, classes, sensitivity_table, train_history` (`history, select_split, phase_1/phase_2 {epochs_run, best_epoch, best_select_f1, seconds}, seconds, environment`; per epoch `phase, loss, acc, select_loss, select_acc, select_f1, seconds`) · metrics `split, n_images` |
| notebook variables `BO_DU_LIEU, CHE_DO ("chay_du" / "dung_lai_mo_hinh"), DRIVE_GOC, ZIP_DU_LIEU, TEN_DU_AN, TEN_MA, TEN_KET_QUA, SO_LUONG_CHEP, CHI_LAY_THEO_DANH_SACH, GAN_LAI_DRIVE, CH, CHAY_GIAI_DOAN_1, %%buoc` | `DATASET, MODE ("full_run" / "reuse_model"), DRIVE_ROOT, DATA_ZIP, PROJECT_NAME, CODE_NAME, RESULTS_NAME, COPY_THREADS, LIST_ONLY, REMOUNT_DRIVE, CFG, RUN_STAGE_1, %%step` |
| environment variables `DEEPGRAY_GHI_DE, DEEPGRAY_GIAI_DOAN_1, DEEPGRAY_BO_DU_LIEU` | `DEEPGRAY_OVERRIDE, DEEPGRAY_STAGE_1, DEEPGRAY_DATASET` |
| step ② values: `giu_lai = có/không`, `ly_do = giu / jaccard / sha256 / giu_theo_danh_sach`, `minhash = mot_hoan_vi / k_ham_bam`, `giu_file = som_nhat / moi_nhat`, `lan_nhan = giu / trong_lop` | `kept = yes/no`, `reason = kept / jaccard / sha256 / kept_by_list`, `minhash = one_permutation / k_hashes`, `keep_rule = earliest / latest`, `mixed_label = keep / within_class` |
| augmentation case names `T1 lật ngang, T1 lật dọc, T2 xoay, T1+T2 xoay, T3`; config `"T1": ["ngang"]`; split method `theo thời gian / ngẫu nhiên (không có thời gian)` | `T1 horizontal flip, T1 vertical flip, T2 rotation, T1+T2 rotation, T3`; `"T1": ["horizontal"]`; `temporal / random (no timestamps)` |

Two deliberate differences beyond naming: the thousands separator in chart labels is now the comma (`1,592`, was `1.592`), and the 📊 cell reads both the `results_*/results.json`
of English builds (`DeepGray_v6_*/` on Drive) and the `ket_qua_*/ket_qua.json` of the earlier Vietnamese builds (`DoAn_v6_gon_*/`), mapping the old keys, so the earlier Vietnamese runs (BODMAS, RawMal-TF, BODMAS-5)
can still be compared with this one. The `results.json` written by this build therefore has English keys: a tool that reads the Vietnamese `ket_qua.json` must apply the same key table
(`LEGACY_KEYS` in the 📊 cell). The Vietnamese v6 compact project `F:\DeepGray_Colab_v6_gon` and its Drive packages (`DoAn_v6_gon_*`) are untouched; the English random-split build of BODMAS-5 (`F:\DeepGray_Colab_v6_random`)
is a separate folder with the same translated code. Sections 1 → 8 below are the documentation of the Vietnamese compact build, translated: the Vietnamese names in them (`DoAn_v6_gon_<dataset>/`,
`ket_qua_<dataset>/`, `BO_DU_LIEU`, …) refer to that build (English equivalents in the table above) and the historical figures keep the split names of that time (section 0.5).

**Checked on the local machine (2026-11-23):** token-by-token equivalence as described above; the runtime checks (the Vietnamese and the English compact notebooks run headless on the same local
trial files of the 8-class BODMAS and of RawMal-TF, outputs compared; ⑦ → ⑨ smoke runs) are listed in section 0.3.

### 0.2 Datasets and Drive folders of this build

One notebook, three datasets chosen by `DATASET` in cell 0.1 (as in the Vietnamese compact build). The upload packages built for the user's request of 2026-11-23 are **bodmas, rawmal**;
the other datasets stay selectable (their data files are in the folder). The packages differ only in the two lines `DATASET` and `DATA_ZIP` of cell 0.1 (`assemble_compact.py` checks it).
The BODMAS-5 dataset **split at random** is a separate English build (`F:\DeepGray_Colab_v6_random`, Drive `DeepGray_v6_random_bodmas5/`).

| `DATASET` | Classes | ① ② | ⑤ | Drive folder · raw-data zip (`DATA_ZIP`) | Upload package |
|---|---|---|---|---|---|
| `bodmas` | 8: backdoor, downloader, dropper, ransomware, trojan, virus, worm, benign | first seen from `bodmas/bodmas_metadata.csv`; ① drops 7,786 trojan files (`dropped_trojan_files.csv`); ② keeps the earliest file of a group | temporal (benign at random) | `DeepGray_v6_compact_perfile_bodmas/` · `MyDrive/Dataset_Bodmas_8/BODMAS_8_category_57207_file.zip` | `F:\DeepGray_Colab_TaiLenDrive\v6_compact_perfile\DeepGray_v6_compact_perfile_bodmas\` |
| `rawmal` | 5: backdoor, downloader, dropper, virus, worm | no timestamps; ② keeps the smallest SHA-256; nothing dropped | random, seed 42 | `DeepGray_v6_compact_perfile_rawmal/` · `MyDrive/Dataset_Rawmal/RawMal_TF_type_5lop.zip` | `F:\DeepGray_Colab_TaiLenDrive\v6_compact_perfile\DeepGray_v6_compact_perfile_rawmal\` |
| `bodmas5` | 5 (the RawMal-TF labels) | exactly the 5,645 files that passed ② in the 8-class run (`kept_files_bodmas5.csv`), ② not repeated | temporal | `DeepGray_v6_compact_perfile_bodmas5/` · `MyDrive/Dataset_Bodmas_5/Bodmas_5malware.zip` | not built (copy a package, set the two lines of cell 0.1) |

### 0.3 Runtime checks of the English compact build (2026-11-23)

Every check below was run on the local machine (Windows 11, Python 3.11.9, TensorFlow 2.21.0 / Keras 3.15.1, CPU only) on 2026-11-23 (UTC+7). The two-sided checks run the
**Vietnamese** compact notebook (`F:\DeepGray_Colab_v6_gon`, unchanged) and the **English** notebook headless on the **same local trial files** (copies of real PE files, read as bytes only, never executed):
`trial_data/bodmas8/` = the 8 BODMAS classes × 16 files (128 files, 39 MB; chosen by `make_trial_data.py`: de-duplication groups of the real Vietnamese 8-class run with timestamps, 3 mixed-label dropper / trojan groups,
6 trojan files of the drop list, benign without timestamps) and `trial_data/rawmal/` = the 5 RawMal-TF classes × 16 files (80 files, 43 MB; 3 identical-content pairs present in two classes, same-class groups).
Colab has **not** been run with this build yet.

| Check | Command (session scratchpad `en/compact/`) | Result |
|---|---|---|
| Logic equivalence with the Vietnamese compact build `F:\DeepGray_Colab_v6_gon`: token stream of every module and of every notebook code cell, only identifier renames (consistent per scope) and string contents may differ | `run_equiv_compact.py` (= `check_equiv.py` on every file) | 21/23 modules identical (differences: deepgray/config.py, deepgray/pipeline.py); notebook: 28/29 code cells identical (mismatch: o33); cell 📊 (o33) differs on purpose: it also reads the old `DoAn_v6_gon_*/ket_qua_*/ket_qua.json` and swaps their test / val names (section 0.5); `config.py` / `pipeline.py`: the Vietnamese files declare the `tep_giu` fields and the `if ch.tep_giu` block three times, the English ones once (same behaviour, see CROSSCHECK (f)) |
| No Vietnamese left: diacritics in any text file, old identifiers in `.py` / notebook code | `check_leftover.py F:\DeepGray_Colab_v6_compact_perfile` | 6 lines with Vietnamese diacritics, 6 leftover identifier hits (739 renamed names checked); the identifier hits (dt, td1, td2) are the pandas `.dt` accessor (`dedup.py`, `plots.py`) and the loop variables `td1`, `td2` of `plots.py`, not Vietnamese (the diacritics are the old Vietnamese names quoted in the rename tables of `README.md` / `CROSSCHECK`) |
| ① → 7.1 of the **Vietnamese** compact notebook and of **this** notebook, both headless (kernel `deepgray-train`) on the same `trial_data/bodmas8/` (8 classes × 16 files); then every PNG, `image_list.csv`, `dedup_results.csv`, `sensitivity_table.csv`, `jaccard_edges.csv`, `mixed_label_groups.csv`, `large_groups.csv` compared after renaming (columns, augmentation names, test ↔ val folders) | `run_trial_pair.py vi 6 bodmas trial …` · `run_trial_pair.py en 6 bodmas trial …` · `compare_trial.py … bodmas` | Vietnamese: 14 cells, 0 errors, 80 s; English: 14 cells, 0 errors, 67 s; comparison: 11/11 checks, ALL PASSED (512 PNG byte-identical under the renamed split folders) |
| The same on `trial_data/rawmal/` (5 classes × 16 files, 3 identical-content pairs in two classes) | `run_trial_pair.py vi/en 6 rawmal trial …` · `compare_trial.py … rawmal` | Vietnamese: 14 cells, 0 errors, 52 s; English: 14 cells, 0 errors, 52 s; comparison: 10/10 checks, ALL PASSED (350 PNG byte-identical under the renamed split folders) |
| 7.2 → ⑨ + section 3 on TensorFlow-CPU (EfficientNetV2-B0, 1 epoch per phase, batch 4; kernel `deepgray-tf`) on the bodmas8 trial images | `run_trial_pair.py en 6 bodmas trial72 …` | 13 cells, 0 errors, 148 s; reloaded model: 0/20 test images predicted differently; DONE.json ✔ COMPLETE |
| The same on the rawmal trial images | `run_trial_pair.py en 6 rawmal trial72 …` | 13 cells, 0 errors, 159 s; reloaded model: 0/15 test images predicted differently; DONE.json ✔ COMPLETE |

The trial figures (accuracy after one epoch on a few hundred training images) are smoke-test values only and are not reported.

### 0.4 Pipeline overview (inherited from the v6 compact README)

**The algorithm is version 6** (`F:\DeepGray_Colab_v6`, `F:\DeepGray_Colab_v6_rawmal`): ② de-duplication at τ = 0.7 · ⑥ no undersampling, the seven symmetries of the square
(no T3) · ⑦ EfficientNetV2-B0 trained in two phases, early stopping on the macro-F1 of the epoch-selection split (⑧: named val since 2026-11-23, test before; section 0.5). **Only the code layout was rebuilt** (2026-11-12) after the layout of the
`CollabZenodo_CNN_BiLSTM_AndDeepGrayPaper` project: one role per package, one notebook with numbered sections for both datasets, results separated from the code,
no code / results copied from another build. Every function was cross-checked against version 6 in `CROSSCHECK_V6.md`. The two original version 6 folders were not modified.

```
MyDrive/Dataset_Bodmas_8/<BODMAS zip: 8 class folders, PE files>    ─┐  Cell 0.2 (Colab): reads the zip index, extracts exactly the 25,676 / 20,163 files of data/file_list_<dataset>.csv
MyDrive/Dataset_Rawmal/<RawMal-TF zip: 5 class folders>                   ─┘  to /content/data_<dataset>/<class>/   (the zip on Drive is untouched; a missing file stops the run)
        │
        ▼  ① → ⑥ on Colab (CPU): PE files → de-duplication → grayscale → PCA → split → augmentation   ──►  results_<dataset>/images/, step ② CSVs, notebook_outputs/
        ▼  ⑦ → ⑨ on Colab (GPU)                                                                        ──►  model.keras, results.json, image_list.csv (predicted family), DONE.json
        code: F:\DeepGray_Colab_v6_compact_perfile\{deepgray, effv2b0, bodmas, data, DeepGray_v6_compact_perfile.ipynb}  ──copy──►  MyDrive/DeepGray_v6_compact_perfile_<dataset>/DeepGray_v6_compact_perfile/
On the local machine: same notebook, same code, raw data in F:\BODMAS_8_category_57207_file and F:\RawMal_TF_type_5lop (the run of section 5).
```

### 0.5 Step ⑧ = val, step ⑨ = test (2026-11-23, user request)

Until this change the two held-out splits were named the other way round: ⑥ cut train → **test** → val, 7.2 looked at **test** after every epoch, ⑧ evaluated test and ⑨ val.
The thesis uses the usual names (step 8 = validation, step 9 = test), so this build now does the same everywhere:

| | before (Vietnamese builds, every earlier Colab run) | **now** |
|---|---|---|
| ⑥ cut inside each class (60 / 20 / 20) | train → test → val (temporal: val = newest) | train → **val** → **test** (temporal: test = newest) |
| split that 7.2 looks at after every epoch (early stopping + best-epoch restore in the two-phase EfficientNetV2-B0 training; learning curves only under the paper protocol) | test (`select_split = "test"`) | **val** (`select_split = "val"`) |
| ⑧ | test | **val** (validation) |
| ⑨ | val | **test** (held out: never used for training or epoch selection) |
| `images/<split>/`, column `split` of `image_list.csv`, keys of `results.json`, `SPLIT_ORDER` | train, test, val | train, val, test |

**The files behind each split did not move**: `deepgray/split.py` cuts the same sorted (or seeded-shuffled) index at the same positions, so the 20 % that used to be called test
is now called val and the 20 % that used to be called val is now called test. The figures of earlier runs quoted in sections 4 – 8 and in the Vietnamese documents therefore keep their
old names: "test" there is the split called **val** (⑧) here, "val" there is **test** (⑨) here. The 📊 cell applies that swap when it reads a `ket_qua.json` of an earlier
Vietnamese build, so one table compares like with like. Files changed: `deepgray/{split, pipeline, image_loader, config, plots, evaluate, save_results}.py`, `effv2b0/train.py`,
the notebook (⚙️, ⑥, 7.2, ⑧, ⑨, ✅, 📊, 3.1 – 3.3) and these documents; nothing else in the algorithm (token-level check against the Vietnamese build re-run afterwards, section 0.3).

Fix of the same evening: the first Colab run of this cell stopped with `KeyError: "['label'] not in index"` while reading a `danh_sach_anh.csv` of an earlier build,
because the key map of `ket_qua.json` (`lop` → `classes`, the class list) had also been applied to the CSV columns, where `lop` is the family label of one image.
The CSV now has its own map (`LEGACY_COLUMNS`: `lop` → `label`, `tap` → `split`, `du_doan` → `prediction`). Checked offline on the real Colab results of the Vietnamese
v6 compact BODMAS run (8 classes, `ket_qua_bodmas/`, 13,717 images with a predicted family) and on a Vietnamese trial run: the accuracy recomputed from the CSV for the
split now called val equals the saved "test" accuracy of that run and the one for test equals the saved "val" accuracy, i.e. the swap of section 0.5 and the column map agree.

### 0.6 Step numbering: ⑤ split · ⑥ balancing by augmentation · ⑦ train the CNN (2026-11-24, user request)

The group's diagram put the boundary between the two stages inside one step: ⑤ balancing (only a flag since version 5: nothing is removed), ⑥ split,
⑦ = 7.1 augmentation (CPU, writes the PNGs) + 7.2 CNN training (GPU). The user asked for a numbering in which no step straddles the two stages and no step is
empty. Since 2026-11-24 this build numbers the **same operations** as follows — nothing else changed: same code paths, same files, same figures, still 9 steps,
⑧ = val and ⑨ = test as in section 0.5:

| | before (notebooks and Colab runs until 2026-11-23, the Vietnamese builds, the thesis chapters of 2026-11-18) | **now** |
|---|---|---|
| ⑤ | balancing rule: no undersampling, families with < 1,000 files flagged (`%%step s5_balance`) | **split 60 / 20 / 20** (`%%step s5_split`; was ⑥) |
| ⑥ | split 60 / 20 / 20 (`%%step s6_split`) | **balancing by augmentation, train split only**: the rule (`s6_balance`, was ⑤) + the 7 symmetries of the square on the train images of the flagged families (`s6_augment`, was 7.1) + the 💾 cell that writes the PNGs and `image_list.csv` (`s6_save_images`, was 7.1) |
| ⑦ | 7.1 augmentation + 7.2 CNN training (cells 7.2a / 7.2b / 7.2c) | **train the CNN** (cells 7a / 7b / 7c; was 7.2) — the only step that differs between the three classifiers |
| stage 1 / stage 2 | ① → 7.1 (CPU) / 7.2 → ⑨ (GPU) | ① → ⑥ / ⑦ → ⑨ |
| notebook `DeepGray_v6_compact_perfile.ipynb` | ⑤ (cells o16, o17) before ⑥ (o18, o19) | ⑤ (o18, o19) before ⑥ (o16, o17, o20, o21, o22); same 44 cells, same cell ids |
| `image_counts` of `results.json` | `⑤ No undersampling (7.1 augments: …)`, `⑥ ↳ train / val / test`, `⑦ Train after augmentation` | `⑤ ↳ train / val / test`, `⑥ Train after augmentation (… augmented)` (and `⑤ Undersampled before the split` when `undersample = True`) |
| `notebook_outputs/` | `s5_balance.json`, `s6_split.json`, `s7_1_augment.json`, `s7_1_save_images.json` | `s5_split.json`, `s6_balance.json`, `s6_augment.json`, `s6_save_images.json` |
| diagram `deepgray_pipeline.png` (cell 0.4) | the group's Vietnamese version-1 diagram (Bước 8 test / Bước 9 val, J ≥ 0,6, undersampling: three statements no longer true of this build) | English diagram of this numbering with the stage brackets (`restep/make_pipeline_png.py`) |

**Algorithm unchanged.** The balancing rule (`balance.families_to_augment`: per-class file counts after ②) does not depend on the split, so computing it
after the split flags the same families; `pipeline.run()` and the notebook now call the split, then the rule, then the augmentation. The version-1 undersampling
(`Config.undersample = True`, off) is still applied before the split when enabled. `deepgray/{split, balance, augment, save_results}.py` compute exactly as before;
the texts, the `%%step` names, the funnel keys changed. Files touched: every module of `deepgray/` and `effv2b0/` whose
docstrings or comments name a step, `run_pipeline.py`, the notebook and these documents.

**Runs made before this change stay readable, nothing has to be recomputed.** `deepgray/record.py` replays an output recorded under an old `%%step` name
(`LEGACY_STEP_NAMES`); `deepgray/save_results.current_step_names()` shows the `image_counts` of an old `results.json` with today's numbers (cell 3.2); the 📊 cell
looks the funnel up by key text, not by step number.
To show an old Drive run with the new labels **without retraining**: replace the code folder `DeepGray_v6_compact_perfile/` on Drive by this build (keep `results_<dataset>/`),
open the notebook, `MODE = "reuse_model"` in 0.1, run 0.1 → 0.4 and ⚙️, then section 3: 3.2 redraws the image counts, the learning curves, the ⑧ ⑨ tables and
confusion matrices from `results.json` + `image_list.csv` (no GPU), 3.1 reloads `model.keras` and predicts the test split again, 📊 compares the runs; **File → Save**.
The outputs already stored inside an old notebook keep the old headings (only a new run or this re-render replaces them).

**What keeps the old numbers in these documents:** sections 0.3 and 0.5 (records of 2026-11-23), sections 4 – 8 (results and checks of the Vietnamese builds and
of the earlier Colab runs), `CROSSCHECK_V6.md` sections (a) – (e), and the Colab notebooks saved on Drive before 2026-11-24. The thesis chapters of 2026-11-18
still say "Steps 1 to 7.1" and "Step 7.2". Sections 0.1, 0.2, 0.4 and 1 – 3 of this README were rewritten in the new numbering. The token-level equivalence
with the Vietnamese build quoted in 0.3 no longer holds for `deepgray/{pipeline, record, save_results, config}.py` and the
moved cells; the outputs on the trial files are unchanged (table below).

| Check (2026-11-24, local machine, renumbered build, same trial files as 2026-11-23) | Result |
|---|---|
| Stage 1 (① → ⑥) of the renumbered notebook headless on `trial_data/bodmas8/` (kernel `deepgray-train`) | v6 bodmas trial: 14 cells, 0 errors, 60 s |
| Same outputs as the 2026-11-23 run of the same files (every PNG byte-identical, `image_list.csv`, `dedup_results.csv`, `sensitivity_table.csv`, `jaccard_edges.csv`, mixed / large groups) | ALL PASSED |
| ⑦ (7a → 7c) → ⑧ ⑨ ✅ 📊 3.1 – 3.3 on those images, TensorFlow-CPU, 1 + 1 epochs, batch 4 (kernel `deepgray-tf`) | v6 bodmas trial72: 13 cells, 0 errors, 140 s |
| Stage 1 (① → ⑥) of the renumbered notebook headless on `trial_data/rawmal/` (kernel `deepgray-train`) | v6 rawmal trial: 14 cells, 0 errors, 48 s |
| Same outputs as the 2026-11-23 run of the same files (every PNG byte-identical, `image_list.csv`, `dedup_results.csv`, `sensitivity_table.csv`, `jaccard_edges.csv`, mixed / large groups) | ALL PASSED |
| ⑦ (7a → 7c) → ⑧ ⑨ ✅ 📊 3.1 – 3.3 on those images, TensorFlow-CPU, 1 + 1 epochs, batch 4 (kernel `deepgray-tf`) | v6 rawmal trial72: 13 cells, 0 errors, 131 s |
| Legacy replay: cells ⑤ ⑥ of the renumbered notebook with `DEEPGRAY_STAGE_1=0` on the 2026-11-23 results folder, whose `notebook_outputs/` carry the old names `s5_balance`, `s6_split`, `s7_1_*` | v6 bodmas replay: 6 cells, 0 errors, 7 s; 4 cells replayed from the old files |
| Readers of results written before the change (`current_step_names` on the real Colab run `DeepGray_v6_random/results_bodmas5` and on the 2026-11-23 trial results, 📊 lookup, `LEGACY_STEP_NAMES`, `clear_checkpoint` on an old `ckpt_7_2/`) | ALL PASSED |
| Every code cell of the six renumbered notebooks compiles; cell order ⑤ (o18, o19) before ⑥ (o16, o17, o20, o21, o22); `%%step` names | `compile_cells.py`: 6 / 6 OK |


## 1. Running on Colab (raw data on Drive)

The data input follows the reference project `CollabV2B0andDeepGrayPaper` (Drive `DoAn/BODMAS_8_category_57207_file.zip`, Colab reads the zip index, extracts the files to the Colab
disk then converts bytes → grayscale images): **no grayscale images computed locally are brought to Colab**; without the raw data on Drive, cell 0.2 stops.

1. On Drive: put **one raw-data zip** per dataset in a fixed place (BODMAS: `MyDrive/Dataset_Bodmas_8/<zip>`, BODMAS-5: `MyDrive/Dataset_Bodmas_5/Bodmas_5malware.zip` (section 8), RawMal-TF: `MyDrive/Dataset_Rawmal/RawMal_TF_type_5lop.zip`; the path is written in
   `DATA_ZIP` of cell 0.1 in the notebook of that dataset — a zip file, or a folder holding exactly one zip, or an extracted folder; since noon 2026-11-13 cell 0.1 **uses only this source**, it does not scan My Drive).
   Create **three** folders in *My Drive*: `DoAn_v6_gon_bodmas/`, `DoAn_v6_gon_bodmas5/` (BODMAS-5, section 8) and `DoAn_v6_gon_rawmal/` (in this English build: `DeepGray_v6_compact_perfile_<dataset>/`). Into each put (a) the code folder **`DeepGray_v6_gon/`** taken from
   `F:\DeepGray_Colab_TaiLenDrive\v6_gon\DoAn_v6_gon_<dataset>\` (33 files, ≈ 22 MB: code, notebook **without output**, `bodmas/bodmas_metadata.csv`, `data/file_list_<dataset>.csv`;
   the code folders are identical except the two lines `DATASET`, `DATA_ZIP` of cell 0.1) and (b) the **raw-data zip** of that dataset: PE files inside the class folders (`backdoor/`, `trojan/`, …), one or several
   zips, any name, with or without a wrapping folder. The data sits in **one fixed place in My Drive shared by every notebook build**: cell 0.2 looks in
   `DoAn_v6_gon_<dataset>/` (3 levels), `MyDrive/DoAn/`, and up to 2 levels across My Drive for folders holding class folders and zips with `bodmas` / `rawmal`
   in the name (e.g. `MyDrive/Bodmas/BODMAS_8_category_57207_file/`, `MyDrive/Bodmas_thieu/bo_sung_bodmas_*.zip`, `MyDrive/Dataset_Rawmal/RawMal_TF_type_5lop.zip`);
   several sources are merged, the files taken still follow `data/file_list_<dataset>.csv`. Without a zip yet, `dong_goi_v6_gon.py zip_du_lieu <dataset>` zips every class folder on F: into `du_lieu_<dataset>/<class>.zip`
   (plain zip, no password, readable by `zipfile` on Colab).
2. Open `DoAn_v6_gon_<dataset>/DeepGray_v6_gon/DeepGray_v6_gon.ipynb` of the dataset to run with Colab, enable the GPU (*Runtime → Change runtime type*).
3. **0.1** = the **PATHS (edit only here)** block in the style of the reference notebook `DeepGray_EffNetV2B0_Colab.ipynb` (2026-11-13): `DATASET` (preset to `"bodmas"` / `"rawmal"`),
   `MODE = "full_run"`, `DRIVE_ROOT`, **`DATA_ZIP`** (the single input: the zip of this dataset), `PROJECT_NAME`, `CODE_NAME`, `RESULTS_NAME`, `WORK_DIR`, `COPY_THREADS`, `LIST_ONLY`,
   `REMOUNT_DRIVE`, `IMAGE_CACHE` (2026-12-05: folder of the image memory table of ③ ④, `None` = off); the cell checks the Colab machine, mounts Drive, finds the project folder, **prints the folder trees** of the code and results (file counts, sizes), the version 6 file list, reads the zip **index** (no full
   extraction), compares it with `data/file_list_<dataset>.csv` (class + name + size of every PE file that ① read locally) and prints the **per-class input control table** (in the zip / in the list /
   to extract / missing / extra / GiB); a missing code folder, no zip or a zip lacking files stops at once (writes `missing_files_<dataset>.csv`) → **0.2** extracts **exactly those files** to `/content/data_<dataset>/<class>/`
   (extra files and extra classes in the zip are ignored), writes `results_<dataset>/data_source.json` (which zip, index fingerprint, files per class) → **0.3** checks (right code build, file count on the Colab machine equal to the list per class, `bodmas_metadata.csv` present,
   old results in `results_<dataset>/` will be overwritten) → **0.4** start-up → **⚙️** parameters (`RUN_STAGE_1` always `True` on Colab).
4. **Runtime → Run all**: section **1** runs ① → ⑥ for real on Colab from the PE files just extracted (② reads 20 – 28 GB, the ② cache sits in `/content/cache_<dataset>/`, recomputed every session;
   ⑥ writes `images/` to Drive, the old `images/` is deleted first; since 2026-12-05 ③ ④ first look every file up in the image memory table and convert only the files
   whose image is not there — section of 2026-12-05 at the top); section **2**: 7a copies the images to the Colab disk + 3 effv2b0 checks → 7b builds the model → **7c trains** →
   ⑧ val → ⑨ test → ✅ saves + `DONE.json` → 📊 compares the runs in every `DoAn_v6_gon_*/`; section **3** then runs 3.1 (reloads the model just saved) … 3.4 (inventory).
   Locally ① → ⑥ take 2 h 17 min (BODMAS) / 2 h 10 min (RawMal-TF) with 16 threads on a USB disk. On Colab (2026-11-12/13, BODMAS): cell 0.2 extracted 25,676 files in
   4 h 24 min because 20,913 files sat LOOSE in the folder `MyDrive/Bodmas/BODMAS_8_category_57207_file/` (0.74 s per file whatever its size, Drive's per-file latency; the 4,764 files
   in the 5 `Bodmas_thieu/` zips were read sequentially much faster) — since 2026-11-13 cell 0.2 copies loose files with 8 parallel threads (`COPY_THREADS`, not re-timed on Colab); ① → ⑨ then
   took 1 h 50 min (② 1,215 s reading + 286 s J, saving 13,717 PNGs 2,005 s, ⑦ 46.1 min on an L4). Data in ONE zip (like RawMal-TF) avoids the per-file cost. Run it in one session.
5. Done: **File → Save** (Ctrl+S); the other dataset: open the notebook in its own folder and repeat from step 2.

A later session that only reuses the trained model (section 3: 3.1 load, 3.2 redraw, 3.3 predict new files, 3.4 inventory): in cell 0.1 set `MODE = "reuse_model"` (no raw data needed,
nothing extracted), run 0.1 → 0.4, ⚙️ then the cells of section 3; in this mode ① and 7a refuse to run. Runtime disconnected between ① and ⑨: run again from 0.1 (`/content` is gone, the zip on
Drive remains). After editing code in `DeepGray_v6_gon/` on Drive, restart the session; anything shared by the two datasets is edited locally and copied again with `dong_goi_v6_gon.py ma`.

## 2. Results on Drive

```
MyDrive/
├── DoAn_v6_gon_bodmas/                 folder of the BODMAS dataset (Vietnamese build)
│   ├── DeepGray_v6_gon/                code + notebook (same as F:\DeepGray_Colab_v6_gon without ket_qua_*/ and cache/; notebook without output, BO_DU_LIEU = "bodmas")
│   ├── <BODMAS raw-data zip>           uploaded by the user (or kept in MyDrive/DoAn/); cell 0.2 only reads it, never deletes or edits it
│   └── ket_qua_bodmas/                 created by Colab: nguon_du_lieu.json (0.2) · ket_qua_loc.csv, bang_do_nhay.csv, canh_jaccard.csv, nhom_lan_nhan.csv, nhom_lon.csv,
│                                       dau_ra_notebook/*.json (① → ⑥) · anh_xam/{train,test,val}/<family>/*.png, danh_sach_anh.csv (⑥)
│                                       · mo_hinh.keras, ket_qua.json, danh_sach_anh.csv (+ du_doan column), HOAN_TAT.json (✅, written last)
├── DoAn_v6_gon_bodmas5/                folder of the BODMAS-5 dataset (section 8): as above with BO_DU_LIEU = "bodmas5", zip MyDrive/Dataset_Bodmas_5/Bodmas_5malware.zip, ket_qua_bodmas5/
├── DoAn_v6_gon_rawmal/                 folder of the RawMal-TF dataset: as above with BO_DU_LIEU = "rawmal", RawMal-TF zip, ket_qua_rawmal/
└── DeepGray_v6_compact_perfile_<dataset>/      THIS BUILD, one folder per dataset (bodmas, rawmal, bodmas5): DeepGray_v6_compact_perfile/ (code) + results_<dataset>/ (data_source.json · dedup_results.csv, sensitivity_table.csv, jaccard_edges.csv,
                                        mixed_label_groups.csv, large_groups.csv, notebook_outputs/*.json · images/{train,val,test}/<family>/*.png, image_list.csv, image_cache.json
                                        · model.keras, results.json, image_list.csv (+ prediction column), DONE.json)
MyDrive/DeepGray_image_cache/<signature>/   image memory table of ③ ④ (2026-12-05), created by Colab, shared by the datasets: index.csv · <2 hex>/<sha256>.png · info.json
Colab machine /content (lost when the session ends): data_<dataset>/<class>/<PE file> (0.2 extracts) · cache_<dataset>/ (②) · cnn_images/ (images copied for ⑦)
```

`data_source.json`: dataset, mode, file list (file count, bytes, SHA-256 of the CSV), every source (zip / folder, size, index fingerprint = SHA-256 of name + size + CRC32 of every entry,
files used), files extracted per class, time — so the handover knows exactly which zip on Drive produced the results.
`results.json`: `deepgray` (6.0), `variant` (6 compact perfile), `params` (the whole `Config`), `image_counts` (the ① → ⑥ funnel), `classes`, `val` (⑧), `test` (⑨), `train_history`.
`DONE.json`: time, SHA-256 + size of `results.json`, `model.keras`, `image_list.csv`, `dedup_results.csv`, PNG count — cell 3.4 checks them again.
`image_cache.json` (2026-12-05, written at the end of ⑥ when the image memory table is on): table folder and signature, images in the table at the start of the run and now,
files whose image was reused / built and added / built again, repeated requests, the verification (identical / rounding / different), library versions.

## 3. Code layout

| Path | Role |
|---|---|
| `DeepGray_v6_compact_perfile.ipynb` | The single notebook (44 cells): **0** setup (0.1 PATHS + Drive + folder trees, 0.2 raw data, 0.3, 0.4, ⚙️) · **1** ① → ⑥ · **2** ⑦ → ⑨, ✅, 📊 · **3** reuse the model (3.1 – 3.5); the Drive package of the Vietnamese build had one copy per `DoAn_v6_gon_<dataset>/` differing only in the two lines `DATASET`, `DATA_ZIP` of cell 0.1, without output |
| `deepgray/` | ① `data` · ② `dedup` · ③ `grayscale` · ④ `pca` · ③ ④ `image_cache` (image memory table, 2026-12-05) · ⑤ `split` · ⑥ `balance` + `augment` · `save_results` (PNG, CSV, results.json, DONE.json) · shared by every CNN: `image_loader` (PNG → tf.data), `evaluate` (⑧ ⑨), `compat` (Keras 2/3, seed, GPU) · `config`, `pipeline`, `plots`, `record` |
| `effv2b0/` | the CNN of ⑦: `config`, `blocks`, `backbone` (hand-built EfficientNetV2-B0, ImageNet weights copied by layer name), `checks` (9 checks), `train` (head + two-phase training) |
| `bodmas/` | `dropped_trojan_files.csv` (7,786 trojan files dropped at ①), `shared_families.csv` (15 families shared by dropper and trojan), `bodmas_metadata.csv` (BODMAS first-seen table, 12.1 MB, copied from `F:\BODMAS_GW-…\BODMAS_GW\`; needed by ② and ⑤ of BODMAS); `kept_files_bodmas5.csv`, `jaccard_edges_bodmas5.csv`, `SOURCE_bodmas5.json` (the BODMAS-5 dataset, section 8) |
| `data/` | `file_list_bodmas.csv` (25,676 files, 27.5 GiB), `file_list_rawmal.csv` (20,163 files, 28.6 GiB), `file_list_bodmas5.csv` (5,645 files, 10.9 GiB; section 8): label, name, size of every PE file that ① read locally (built with the very listing function of ①); cell 0.2 on Colab extracts exactly these files from the zip on Drive |
| `run_pipeline.py` | runs ① → ⑨ with one command from a JSON file (`--sample`, `--dedup-only`, `--cnn-only`) |
| `README.md` · `CROSSCHECK_V6.md` · `requirements.txt` · `deepgray_pipeline.png` | this document · handover cross-check against version 6 · libraries · the group's 9-step diagram |
| `results_bodmas/`, `results_rawmal/`, `cache/`, `cache_images/` (local only) | ① → ⑥ results of each dataset; the step ② cache; the image memory table of ③ ④ when the notebook runs on the local machine |

The later v7 / v8 compact builds (other CNNs) = this folder + a new CNN package next to `effv2b0/` (e.g. `cnn_bilstm/`), sharing `deepgray/image_loader`, `evaluate`, `compat`.

## 4. Key decisions

- **No step and no parameter of version 6 changed** (see `CROSSCHECK_V6.md`: 189/205 functions identical at the syntax-tree level; 13 differ only because of moved files / merged
  functions / dropped unused branches; 3 new). This is **the same experiment as version 6**, not a new build: the figures of the original version 6 remain the official ones
  until the whole 6 / 7 / 8 set is rebuilt in compact form; the Colab result of this build is for now an **equivalence check**.
- **One code base for two datasets.** The only difference is the `DATASET_CFG` block of the ⚙️ cell: raw-file folder, class list, with / without a timestamp table (RawMal-TF has none →
  ② keeps the smallest SHA-256, ⑥ splits at random with seed 42), with / without `drop_list` (BODMAS drops 7,786 trojan files at ①, now the function `data.drop_files_by_list`
  and the parameter `Config.drop_list`, formerly loose code in a notebook cell).
- **Code separated from results, one Drive folder per dataset** (`DoAn_v6_gon_bodmas/`, `DoAn_v6_gon_rawmal/`; each = one copy of the code + the raw-data zip + `ket_qua_<dataset>/`).
  Chosen by the user on 2026-11-12 instead of one shared folder: like the original version 6 with `DoAn_v6/` and `DoAn_v6_rawmal/`, but the code in the two folders is identical
  (only the `DATASET` line of the notebook differs), no file or results JSON copied from another build. The 📊 cell reads the results JSON in every
  `DoAn_v6_gon_*/` and reminds that the two datasets differ in class count and split method, so only the per-class F1 of shared classes is compared. Locally there is still one project folder
  with `results_bodmas/` and `results_rawmal/` inside.
- **Raw data on Drive, Colab runs all of ① → ⑨** (2026-11-12, user request after reviewing the reference project `CollabV2B0andDeepGrayPaper`): the morning build of that day uploaded
  pre-built grayscale zips and Colab only ran 7.2 → ⑨; now cell 0.2 reads the index of the PE zip on Drive (like `nguon.quet_zip` of the reference project), extracts to the Colab disk
  by `data/file_list_<dataset>.csv` (like `anh.TrichXuat`, but once, because ② reads every file several times), then ① → 7.1 run the unchanged version 6 code on Colab. The file list keeps the dataset
  **exactly equal to the one version 6 used** even if the user's zip holds extra files / classes (the 57,207-file zip of the reference project has `informationstealer` and no `benign`; the original
  RawMal-TF zip also holds non-PE files): extra files are ignored, missing ones stop the run. `LIST_ONLY = False` takes every file in the class folders (dataset different from version 6, with a warning).
  The ① → ⑨ algorithm and every `deepgray/*.py`, `effv2b0/*.py` file are unchanged.
- **`DONE.json` written last** (learnt from the reference project): cells 0.3 / 3.4 look at it to know the run completed; cell ① removes the old `DONE.json` when it starts recomputing.
  Cell 0.2 **never deletes or edits** the raw-data zip on Drive; `/content` of Colab (extracted raw data, ② cache) is lost when the session ends.
- Dropped from the package: `cnn_timm.py` (PyTorch, called by no cell), `effv2b0/report.py`, `training.py`, `thamso.py` (from the original effv2b0 project, not callable without its
  companion packages), the flat-layout + label-CSV branch of `effv2b0/data.py` (our images always sit in `images/<split>/<family>/`), `du_lieu.chep_ve_may` (version 6 copied the raw-data
  folder from Drive to the Colab machine by a fixed path; cell 0.2 now does it by file list, straight from the zip).
- **Third dataset `bodmas5` (BODMAS-5, 2026-11-16)**: the 5 classes shared with RawMal-TF, files = exactly the 5,645 files that passed ② in the 8-class run, ② not repeated, temporal split — reasons, method, figures and what must be stated when using the results in section 8. The two older datasets behave as before (`keep_list = None`).

## 5. Figures of the local run (① → 7.1, v6 compact code, 2026-11-12)

Kernel `deepgray-train` (Python 3.11.9, no TensorFlow), raw data and results on the USB drive F:, ② cache built from empty; the notebook cells run headless one by one
(`chay_notebook_v6_gon.py that <dataset>`), the ① → 7.1 outputs of BODMAS were merged into the notebook. Checks against the original version 6: `CROSSCHECK_V6.md` section (c) #7, #8.

| | BODMAS | RawMal-TF |
|---|---|---|
| ① input files | 17,890 files, 8 classes, 23.8 GB (after dropping 7,786 trojan files of 15 families per `bodmas/dropped_trojan_files.csv`); first seen available | 20,163 PE files, 5 classes, 28.6 GB; no timestamp table |
| ② de-duplication τ = 0.7 | kept 10,112 (7,404 groups; removed 7,778 by Jaccard, 0 by SHA-256) · file reading 16 threads 1,589 s · LSH 42 bands × 3 rows: 1,685,039 candidate pairs · J_sample 322 s · exact J 45,599 pairs 810 s | kept 13,434 (10,030 groups; removed 6,729 by Jaccard, 0 by SHA-256) · file reading 1,603 s · LSH: 3,918,774 candidate pairs · J_sample 460 s · exact J 15,861 pairs 1,639 s |
| ⑤ ⑥ | no undersampling · temporal split 60 / 20 / 20 = 6,068 / 2,022 / 2,022 originals; train older than test, test older than val in 7 / 7 families | no undersampling · random split seed 42, 60 / 20 / 20 = 8,062 / 2,686 / 2,686 originals |
| 7.1 | 4 families < 1,000 files (downloader, dropper, ransomware, virus): 515 originals × 7 = 3,605 extra images → train 9,673 · 165 s | 1 family < 1,000 files (dropper): 154 originals × 7 = 1,078 extra images → train 9,140 · 66 s |
| PNG writing (③ ④ computed while saving) | 13,717 images 512 × 512 'L' · 5,219 s · 2.41 GB | 14,512 images · 3,971 s · 2.75 GB |
| total | 8,201 s (2 h 17 min), 0 failed cells | 7,812 s (2 h 10 min), 0 failed cells |
| against the original version 6 | image list identical cell by cell (11 columns) · **13,717 / 13,717 PNGs identical pixel for pixel** · ② filtering identical file by file (only the report column `J_max` differs in 4 cells and the edge table differs because of the old cache, see handover (d)) | image list identical cell by cell · **14,512 / 14,512 PNGs identical pixel for pixel** · ② identical including `J_max` and the edge table |

## 6. Colab results

The user ran both datasets on Colab on 2026-11-12 (GPU NVIDIA A100-SXM4-40GB, TensorFlow 2.21.0, Keras 3.13.2; `HOAN_TAT.json` at 04:26 and 04:56 UTC).
This build is an equivalence check, so **the figures of the original version 6 remain the official ones**. The two builds give the same epoch count per phase, the same best epoch and the same
test result to 4 digits; val differs by 1 image / 2,022 (BODMAS) and by less than 0.1 F1 point (RawMal-TF). The input images are identical pixel for pixel (section 5), so the remaining difference comes from
the different GPUs (the old build ran on an RTX PRO 6000; the project has not measured whether GPU training is bit-reproducible).

| | BODMAS (8 classes) | RawMal-TF (5 classes) |
|---|---|---|
| original version 6 (Colab, RTX PRO 6000, 2026-11-05 / 06) | test 84.22 % / macro-F1 81.45 · val 82.59 % / 69.49 · phase 1 9 epochs (best 6), phase 2 27 (best 20) · training 623 s | test 78.78 % / 72.65 · val 78.18 % / 72.67 · phase 1 6 (3), phase 2 17 (10) · training 422 s |
| **v6 compact** (Colab, A100, 2026-11-12) | **test 84.22 % / 81.45 · val 82.54 % / 69.34** · phase 1 9 epochs (best 6), phase 2 27 (best 20) · training 1,326 s | **test 78.78 % / 72.65 · val 78.18 % / 72.61** · phase 1 6 epochs (best 3), phase 2 17 (best 10) · training 866 s |

Per-family F1, class weights, the macro-F1 per epoch and the 7.2 → ⑨ flow diagram (which cell calls which file, reads / writes what) of these two runs: the page
"Luồng CNN effv2b0 bản 6 gọn" (https://claude.ai/artifact/2um5sodR5HrNyHA4WH2mdK, 2026-11-12).

The two Colab runs above used the morning build of 2026-11-12 (grayscale images computed locally, zipped to Drive, Colab only 7.2 → ⑨).

**Run with the new method — BODMAS from the raw data on Drive, Colab L4, 2026-11-12 → 13 (20:12 → 02:39), `DoAn_v6_gon/ket_qua_bodmas/`, HOAN_TAT.json 19:39 UTC:**
cell 0.2 found 6 sources (5 zips `Bodmas_thieu/bo_sung_bodmas_*.zip` + the folder `Bodmas/BODMAS_8_category_57207_file/`), all 25,676/25,676 files; ① 17,890 files; ② kept 10,112
(the ② results identical to the original version 6 in every column except `J_max` in 4 cells); ⑥ 6,068 / 2,022 / 2,022 identical; 7.1 3,605 augmented images with the same SHA-256 content names as the old build (= identical pixel for pixel),
13,717 PNGs; 7.2 phase 1 9 epochs (best 6, test macro-F1 0.6750), phase 2 27 epochs (best 20), 46.1 min; **⑧ test 84.22 % · P 82.67 · R 81.16 · macro-F1 81.38**
(original version 6 81.45: only backdoor precision 87.7 vs 87.4 and downloader 81.5 vs 82.8 differ); **⑨ val 82.59 % · 77.22 / 68.28 / 69.49**, identical to the original version 6 per class.
Reloading the model and predicting test again: 0/2,022 images differ. So running from the PE files on Drive reproduces the version 6 experiment; the figures of the original version 6 remain the official ones. RawMal-TF with the new method: not run.

## 7. Tested and not tested

**Tested** (figures and how to re-run: `CROSSCHECK_V6.md` sections (c), (e)):

- Importing the `deepgray/` package without TensorFlow (kernel ① → 7.1) and `effv2b0/` + `deepgray.image_loader`, `evaluate`, `compat` with TensorFlow 2.21.0 / Keras 3.15.1 CPU;
  3 effv2b0 checks PASS (5,919,312 parameters).
- The 7.2 model built with the version 6 code and with the compact code is identical (config, 361 weight tensors, output, class weight); 7.2 → ⑨ on the same 140 small images on CPU
  give identical per-epoch losses, predictions and head weights, number for number.
- The notebook ran headless through sections 0 → 1 (① → 7.1) with the real data of both datasets: 13,717 + 14,512 PNGs identical pixel for pixel to the original version 6, the image list
  identical cell by cell (section 5); sections 2 → 3 (7.2a – 7.2c, ⑧, ⑨, ✅ `DONE.json`, 📊, 3.1 – 3.4) ran through on the trial image set with TensorFlow-CPU, 0 failed cells,
  the reloaded model gives identical predictions 68 / 68, 3.4 inventory ✔ COMPLETE; re-run on 2026-11-12 after editing cells 0.4 and 📊 for the two-folder layout (RawMal-TF trial images, 13 cells, 182 s): 0 failed cells.
- (Morning build of 2026-11-12) the two grayscale zips of 13,735 / 14,530 files passed `testzip`; now moved to `F:\DeepGray_Colab_TaiLenDrive\v6_gon\_anh_xam_cu\`, no longer in the package.
- The new cell 0.2 (raw data on Drive, 2026-11-12) was tried with `thu_o_0_2_du_lieu.py` on a fake Drive tree + fake Colab disk with a fake `google.colab`, a fake RawMal-TF dataset of
  5 classes × 3 random-byte files, 17 / 17 checks passed: zip with a wrapping folder, zip with extra files / extra classes / empty files (ignored), a re-run copies only what is missing and
  deletes extra files on the machine, two zips + one extracted folder merged, 1 missing file → stop naming the class and file, a file of another size → stop, no source → stop,
  a zip in `MyDrive/DoAn/` found, `MODE = reuse_model` needs no data, a folder nested 1 level, `LIST_ONLY = False` takes the extra files too (with ⚠),
  only the bodmas folder present while running rawmal → stop, a folder with another name recognised through the `DATASET` line of the notebook; the extracted content is identical byte for byte; the zip on Drive is intact.
- After editing section 0: the notebook ran headless locally, `thu bodmas` (① → 7.1, 60 files per class, `RUN_STAGE_1` default `True`): 14 cells, 0 errors, 153 s, 447 input files →
  1,752 PNGs; then `thu72 bodmas` (7.2a → ⑨, ✅, 📊, 3.1 – 3.3, TensorFlow-CPU, `DEEPGRAY_STAGE_1=0`): 13 cells, 0 errors, 212 s. The upload package
  (`kiem_tra_goi_v6_gon.py`): the two code folders identical byte for byte to the project except the notebook (only the `DATASET` line differs, 0 outputs), the file list matches the data folder on F: name by name and size by size,
  `bodmas_metadata.csv` identical to the original, no grayscale zip, no .exe, no cache.
- Image memory table of ③ ④ (2026-12-05; details in the section of 2026-12-05 at the top): 33 + 14 checks on synthetic files, the notebook cells 0.1, 0.4, ⚙️ and ① → ⑥ run headless
  three times (table off / empty / full: 0 failed cells, 260 PNGs identical), 75 real BODMAS files whose reused images equal a fresh conversion.
- 189 / 205 functions identical to version 6 at the syntax-tree level; the 13 different and 3 new functions are listed one by one in `CROSSCHECK_V6.md` (b).
- Real Colab run (A100) of both datasets on 2026-11-12 with the two-folder package: cell 0.2 extracted then deleted the zip on Drive (RawMal-TF sat in a folder nested one level, 0.2 found it),
  7.2a → ⑨, ✅ wrote `model.keras`, `image_list.csv`, `results.json`, `DONE.json` in full; results in section 6.

**Not tested:**

- The image memory table on a real Colab with the table on Drive (2026-12-05): not run; the time it saves there is not measured.
- **A real Colab run with the new method on RawMal-TF** (zip `MyDrive/Dataset_Rawmal/RawMal_TF_type_5lop.zip`, index checked 20,163/20,163 files): not done; BODMAS was run (section 6).
- Cell 0.2 copying loose files in parallel (`COPY_THREADS = 8`, 2026-11-13): only tried on the fake Drive (24/24), speed not measured on a real Colab.
- The 📊 cell seeing both datasets at once: not yet, because on the user's Drive the RawMal-TF folder is still nested one level (`DoAn_v6_gon_rawmal/DoAn_v6_gon_rawmal/`;
  cell 0.2 still finds it), so 📊 of the other dataset does not see `ket_qua_rawmal/`. 3.3 predicting new files and 3.5 not run on Colab.
- `run_pipeline.py` (① → ⑨ with one command): only `--help` checked, **never run through**; the official path is the notebook.
- Reusing the ② cache across machines / runs: the `J_max` column and `jaccard_edges.csv` depend on the cache history (handover (d)); the filtering result does not.
- The v7 / v8 compact builds on this frame (not done at the time of writing; done since: see their own folders).

## 8. Third dataset: BODMAS-5 (`bodmas5`, built 2026-11-16)

**Why.** The user wanted to compare the BODMAS results with RawMal-TF on **the same 5 labels** (RawMal-TF has only backdoor, downloader, dropper, virus, worm) and wanted a new build
**keeping the 8-class build as is**. Decision (2026-11-16): drop trojan, benign and ransomware altogether; **the remaining five classes keep EXACTLY the files of the 8-class run**, no re-deduplication,
temporal split as before. Reason for not re-deduplicating: in the 8-class run, 187 / 232 dropper files were kept only because they shared a mixed-label group with trojan; dropping trojan and re-deduplicating would leave dropper
with 94 files, worm 2,531, backdoor 1,556 (4,638 in total instead of 5,645) — the new dataset could no longer be compared with the 8-class run on the same images.

**How** (one code base for the three datasets; chosen with `DATASET = "bodmas5"` in cell 0.1, own Drive package `DoAn_v6_gon_bodmas5/`; this build: `DeepGray_v6_compact_perfile_bodmas5/`):
- `data/file_list_bodmas5.csv` (5,645 files, 10.9 GiB): cell 0.1 compares it with the index of the **dataset's own zip** on Drive (`Dataset_Bodmas_5/Bodmas_5malware.zip`, packed by the user on 2026-11-16: 3.74 GiB, 8,499 PE files of the 5 class folders `backdoor 2,274, downloader 529, dropper 367, virus 192, worm 5,137` under the wrapping folder `BODMAS_8_category_57207_file/`; index checked through HTTP Range on 2026-11-16: **all 5,645 / 5,645 files with the right size**, the remaining 2,854 are 5-class files removed by ② in the 8-class run → 0.1 reports them as extra, 0.2 ignores them; the 8-class BODMAS zip `Dataset_Bodmas_8/` works too),
  cell 0.2 extracts exactly these files (the other files of the 5 class folders are ignored, cell 0.1 lists them in the "extra" column).
- `bodmas/kept_files_bodmas5.csv`: the ② results of the 8-class run (`dedup_results.csv`, `kept = yes`) reduced to the 5 classes: label, name, SHA-256, `group_id`, `group_size`, `mixed_label`,
  `large_group`, `J_max`, `representative`, timestamp. Built from the local run of 2026-11-12 (`F:\DeepGray_Colab_v6_gon\ket_qua_bodmas\`); the kept set of these 5 classes was checked **== the original 5-class images** of the
  image list of the Colab run of 2026-11-13 (5,645 / 5,645; `bodmas/SOURCE_bodmas5.json` records the source run and the SHA-256 of these files).
- `bodmas/jaccard_edges_bodmas5.csv`: the pairs with a computed J in the 8-class run whose both files are in the list, J ≥ 0.5 (170,956 pairs; 13,762 pairs with J ≥ 0.7).
- `Config.keep_list`, `reference_edges` (new): ① `data.keep_files_by_list` keeps exactly the files of the list (a missing file stops the run); ② `dedup.result_from_list`
  **does not de-duplicate again**, copies the ② results of the 8-class run (every file `kept = yes`, `reason = kept_by_list`; `group_id`, `mixed_label`, `J_max` as in that run), still writes `dedup_results.csv`,
  `jaccard_edges.csv`, `sensitivity_table.csv` (0 removed), `mixed_label_groups.csv`, `large_groups.csv`; cell ② prints the `kept_edges_table` (near-duplicate pairs kept on both sides per class pair, files with a kept neighbour),
  the visual-check cell draws 30 such pairs (`sample_kept_pairs`). ③ → 7.1 run the unchanged code. With `keep_list = None` (bodmas, rawmal) every function behaves as before.
- 7.2 EfficientNetV2-B0 trained in two phases like the two other datasets (class weight computed on 5 classes; 6,404 train images instead of 9,673, so faster than the 46 min of the 8-class run).

**Figures of the dataset (computed from the list; the 8-class Colab run gives the same sets):** ① 5,645 files = backdoor 1,684, downloader 309, dropper 232, virus 178, worm 3,242 · ② all kept (3,983 groups of the 8-class run,
1,745 files that belonged to a mixed-label group, 83 groups) · ⑤ augments downloader, dropper, virus (< 1,000 files) · ⑥ by time **3,387 / 1,129 / 1,129** = backdoor 1,010 / 337 / 337,
downloader 185 / 62 / 62, dropper 140 / 46 / 46, virus 106 / 36 / 36, worm 1,946 / 648 / 648 — **exactly the 8-class Colab run** for these 5 classes · 7.1 431 originals × 7 = 3,017 extra images →
train **6,404** · **8,662 PNGs** in total (val / test are exactly the images of the 8-class run).

**What must be stated when using the results (measured on the `canh_jaccard.csv` of the 8-class run, `bodmas5/do_canh_5lop.py`, `chuan_bi_danh_sach.py`).** Because ② is not repeated, among the 5,645 files
**1,311 have at least one near-duplicate (J ≥ 0.7) that is also kept** (worm 799, backdoor 302, dropper 175, virus 31, downloader 4; 13,762 pairs: worm – worm 12,439, backdoor – backdoor 641,
dropper – dropper 409 with median J 0.991, dropper – worm 127, virus – virus 120, …). With the temporal split, **122 val images and 229 test images have a near-duplicate train image** (split names of section 0.5)
(worm 77 / 171, dropper 25 / 30, backdoor 8 / 25, virus 11 / 3, downloader 1 / 0) — this **was already present in the 8-class run** (same files, same splits), it is not created by the new dataset; the 8-class dataset
must be reported the same way. (The English random-split build of the same dataset, `F:\DeepGray_Colab_v6_random`, measures 229 / 238 with its random split.)

**Tested (2026-11-16, Vietnamese build):** `sua_bodmas5.py all` (patched the code + notebooks of the three builds, idempotent) · `thu_o_0_1_zip.py 6` scenario 14 (the list is a subset of the zip: 0.1 reports the extras, 0.2 extracts exactly
the list, 0.3 ✅ / missing `keep_list` → stop) · `test_theo_danh_sach.py` (① lists 8,499 files of 5 classes on F: → exactly 5,645 kept; ② 170,956 pairs, 0 removed; ⑥ **(class, name, split) exactly the 8-class Colab run**, 0 differences); headless `thu bodmas5` 16 files per class: 80 → 80 → 430 PNGs, 14 cells, 0 errors, 64 s; `thu72 bodmas5` (TF-CPU, 2 + 2 epochs, batch 4): 7.2a checks 3/3 PASS, ⑧ ⑨ give figures for 5 families, ✅ `HOAN_TAT.json`, 📊, 3.1 reloads with 0/15 images predicted differently, 3.4 ✔ COMPLETE, 194 s; real run ① → 7.1 locally then `kiem_tra_bodmas5.py`: finished 2026-11-16 13:36 after 2,130 s (35.5 min, local machine): ① 8,499 → 5,645, ② 0 removed (170,956 pairs saved, 13,762 pairs with J ≥ 0.7), ⑥ 3,387 / 1,129 / 1,129, 7.1 3,017 extra images → 8,662 PNGs (train 6,404); `kiem_tra_bodmas5.py` 10/10 passed: 5,645 originals (class, name, split) == the 8-class Colab run, 3,017 augmented images (class, split, transform, source, name = pixel SHA-256) == the 8-class Colab run, 5,645 original PNGs **identical pixel for pixel** to `ket_qua_bodmas/` (the local 8-class run, 0 differences), the 3,017 augmented PNGs with the same names all exist in the 8-class run, `ket_qua_loc.csv` = `tep_giu_bodmas5.csv`, `dau_ra_notebook/` complete for ① → 7.1.
**Not run on Colab with this English build** (runs of the Vietnamese compact build on this dataset, if present on Drive in `DoAn_v6_gon_bodmas5/ket_qua_bodmas5/`, are listed by the 📊 cell). How to run: on Drive create `DeepGray_v6_compact_perfile_bodmas5/`, put a copy of a code folder of `F:\DeepGray_Colab_TaiLenDrive\v6_compact_perfile\` in it with the two lines `DATASET = "bodmas5"`, `DATA_ZIP = DRIVE_ROOT + "/Dataset_Bodmas_5/Bodmas_5malware.zip"` set in cell 0.1 (no bodmas5 package is built by default);
the data zip `MyDrive/Dataset_Bodmas_5/Bodmas_5malware.zip` is already uploaded by the user (`DATA_ZIP` of the notebook points to it); open the notebook, 0.1 → 0.4, Run all like the two other datasets. Once measured, write the figures in section 6 and in `results.json` in `results_bodmas5/`.

## 2026-11-25 · `mixed_label = "drop"` for RawMal-TF

`deepgray/dedup.py` gained a third policy for the groups of step ②: `mixed_label = "drop"` removes a group entirely when its members carry more than one
label (reason `mixed_label` in `dedup_results.csv`, own column in `sensitivity_table.csv`). The ⚙️ cell now sets the policy per dataset: BODMAS and
BODMAS-5 keep `"keep"` (unchanged results), RawMal-TF uses `"drop"`. Reason: RawMal-TF stores a multi-label file once in every type folder, so with
`"keep"` identical or near-identical files sat in the training and the test set under two labels (389 of the 2,686 test images of the 2026-11-24 run,
accuracy 34–41 % on them). Measured on that run's `dedup_results.csv`: 189 mixed-label groups, 3,593 files (all 3,278 copies of the 1,639 files that
occur in two folders are among them); after the change ② keeps 9,841 of the 20,163 files: backdoor 1,831, downloader 3,046, dropper 191, virus 3,206,
worm 1,567 (previously 13,434). The RawMal-TF results on Drive dated 2026-11-24/25 were produced with `"keep"` and must be re-run.
