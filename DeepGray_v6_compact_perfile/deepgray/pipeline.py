"""Runs all 9 steps with one command (no notebook needed): figures are saved as PNGs in <results_dir>/figures/.
run(cfg): ① → ⑨.  run_cnn(cfg): only ⑦ → ⑨ from the PNGs already in <results_dir>/images/ (e.g. built on another machine, trained on Colab).
The CNN of ⑦ comes from the `effv2b0/` package next to `deepgray/`."""
import pathlib

import pandas as pd

from . import grayscale, balance, split, data, plots, save_results, pca, augment, image_cache
from . import dedup as dd


def _show(table):
    print(table.to_string() if hasattr(table, "to_string") else table, flush=True)


def run_dedup(cfg, table=None):
    """Steps ① + ②. Returns (data table, result of deduplicate)."""
    if table is None:
        table = data.list_files(cfg.sources(), cfg.max_per_class, cfg.seed)
        if table.empty:
            raise SystemExit(f"No files in {cfg.data_dir}")
        table = data.sort_by_time(table, data.read_timestamps(cfg.timestamp_file))
        table, _ = data.drop_files_by_list(table, cfg.drop_list)
        table, non_pe = data.keep_pe_files(table)        # ① input filter (2026-12-02): only files with an MZ header and a PE signature go on
        if cfg.results_dir and len(non_pe):
            pathlib.Path(cfg.results_dir).mkdir(parents=True, exist_ok=True)
            save_results._csv(non_pe, pathlib.Path(cfg.results_dir) / "non_pe_files.csv", index=False)
        if cfg.keep_list:                                 # keep exactly the files that passed ② in another run (② will not de-duplicate again)
            table, _ = data.keep_files_by_list(table, cfg.keep_list)
    print(f"① {len(table):,} files · {table.label.nunique()} classes · {table.file_size.sum() / 2**30:.1f} GB", flush=True)
    _show(data.summary(table))
    if cfg.keep_list:                                     # ② NOT repeated: copy the ② results of that run for exactly these files
        result = dd.result_from_list(table, cfg.keep_list, cfg.reference_edges, cfg.threshold)
    else:
        result = dd.deduplicate(table, cfg.threshold, cfg.sensitivity_thresholds, cfg.n_gram, cfg.k_minhash, cfg.minhash, cfg.keep_rule,
                                cfg.mixed_label, cfg.large_group, cfg.drop_large_groups, cfg.cache_dir, cfg.n_threads, cfg.memory_mb,
                                method=cfg.dedup_method)
    sensitivity = dd.sensitivity_table(table, result["results"], cfg.threshold)
    _show(sensitivity)
    for line in dd.warnings(result["results"][cfg.threshold]):
        print("⚠", line)
    if cfg.results_dir:
        print("Saved step ②:", save_results.save_dedup(cfg.results_dir, table, result), flush=True)
    return table, result


def run(cfg, dedup_only=False):
    """All 9 steps in the order of the diagram; returns a dict of tables and results."""
    if cfg.results_dir:
        plots.FIGURE_DIR = f"{cfg.results_dir}/figures"
    table, result = run_dedup(cfg)
    main = result["results"][cfg.threshold]
    before = table.label.value_counts()
    sensitivity = dd.sensitivity_table(table, result["results"], cfg.threshold)
    removed = sensitivity.drop(index="Total")[[c for c in sensitivity.columns if c.startswith("Removed")]]
    plots.plot_removed(removed, before, "Files removed: SHA-256 and Jaccard at 3 thresholds")
    clean = table[main.kept.to_numpy()].copy()
    plots.plot_before_after(before, clean.label.value_counts(), f"Before and after de-duplication (J ≥ {cfg.threshold:g})")
    if dedup_only:
        return {"data": table, "dedup": result, "data_clean": clean}

    # ③ ④ (images built on demand: during augmentation in the same step or when saving the PNGs; only the augmented originals stay in RAM)
    clean["W"] = clean.file_size.map(grayscale.choose_width)
    IMAGES = pca.ImageStore(clean, cfg.variance, cfg.image_size, keep=None if cfg.undersample else set(),
                            cache=image_cache.open_cache(cfg))   # image memory table: an image built by an earlier run is reused (None = off)
    if cfg.build_all_images:
        print(f"③ ④ grayscale → PCA {cfg.variance:.0%} → {cfg.image_size}×{cfg.image_size} for {len(clean):,} files", flush=True)
        IMAGES.build(clean.index)
    # ⑤ split 60 / 20 / 20 (Config.undersample = True, the version-1 balancing that reduces every family to the smallest one, is applied BEFORE the split; off by default)
    if cfg.undersample:
        bal, n_min = balance.undersample_balance(clean, cfg.seed)
        print(f"⑤ version-1 undersampling: every family reduced to {n_min} images · {len(clean):,} → {len(bal):,}", flush=True)
    else:
        bal = clean.copy()
    split_table = split.split_dataset(bal, cfg.split_ratio, cfg.seed)
    _show(split.image_counts(split_table))
    print("⑤ train older than val, val older than test:", split.check_split_order(split_table), flush=True)
    plots.plot_temporal_split(split_table, "Temporal split")
    # ⑥ balancing by augmentation, train split only: the rule flags the families with < augment_threshold files (after ②), each of their train images yields
    #    the 7 symmetries of the square, then the grayscale PNGs are SAVED (end of stage 1): step ⑦ reads the images from disk
    aug_classes = balance.families_to_augment(bal, cfg.augment_threshold)
    print(f"⑥ {len(bal):,} images · families augmented (< {cfg.augment_threshold} files): {aug_classes}", flush=True)
    if not cfg.results_dir:
        raise SystemExit("Step ⑦ reads the PNGs from <results_dir>/images/: results_dir must be set")
    if IMAGES.keep is not None:
        IMAGES.keep = set(split_table.index[(split_table.split == "train") & split_table.label.isin(aug_classes)])
    aug_table = augment.augment_train(split_table, IMAGES, cfg.seed, cfg.augmentation, aug_classes)
    train = aug_table[aug_table.split == "train"]
    print(f"⑥ {len(aug_table.attrs['augmentation']['cases'])} cases per original image of {aug_classes} · train {int((train.augmentation == '').sum())} "
          f"originals → {len(train)} images · dropped as duplicates: {len(aug_table.attrs['augmentation']['skipped'])}", flush=True)
    aug_table["image_path"] = save_results.save_images(cfg.results_dir, aug_table, IMAGES)
    save_results.save_image_list(cfg.results_dir, aug_table)
    print(f"Saved {len(aug_table):,} grayscale PNGs to {cfg.results_dir}/images/<split>/<label>/ "
          f"(augmented images named by the SHA-256 of their content) + image_list.csv", flush=True)
    if IMAGES.cache is not None:                              # how many images came from the image memory table, how many were built; written to image_cache.json
        print(IMAGES.cache.report(), flush=True)
        IMAGES.cache.save_report(cfg.results_dir)
        IMAGES.cache.close()
    del IMAGES                                                # the images are on disk: give the RAM back to the CNN
    funnel = pd.Series({"① Input files": len(table), ("② From the kept list of another run (no re-deduplication)" if cfg.keep_list else "② After de-duplication"): len(clean),
                        **({"⑤ Undersampled before the split": len(bal)} if cfg.undersample else {}),
                        "⑤ ↳ train": int((split_table.split == "train").sum()), "⑤ ↳ val": int((split_table.split == "val").sum()),
                        "⑤ ↳ test": int((split_table.split == "test").sum()),
                        f"⑥ Train after augmentation ({', '.join(aug_classes) or 'no family'} augmented)": len(train)})
    cnn_result = run_cnn(cfg, aug_table, funnel, sensitivity)
    return {"data": table, "dedup": result, "data_clean": clean, **cnn_result}


def run_cnn(cfg, aug_table=None, funnel=None, sensitivity=None):
    """⑦ → ⑨ with the EfficientNetV2-B0 of effv2b0 on the PNGs in <results_dir>/images/. Can be called alone (aug_table=None):
    the image table is read from the folder, so it runs on Colab with images built on another machine."""
    from effv2b0 import train as tr                           # the CNN package next to deepgray/
    from . import evaluate, image_loader
    if aug_table is None:
        aug_table = image_loader.table_from_dir(cfg.results_dir)
    train = aug_table[aug_table.split == "train"]
    classes = sorted(aug_table.label.unique())
    if funnel is None:
        funnel = pd.Series({"⑤ ↳ train": int((train.get("augmentation", pd.Series("", index=train.index)) == "").sum()),
                            "⑤ ↳ val": int((aug_table.split == "val").sum()), "⑤ ↳ test": int((aug_table.split == "test").sum()),
                            "⑥ Train after augmentation": len(train)})
    model, backbone = tr.build_model(len(classes), cfg.weights, cfg.image_size, cfg.dropout)
    print(f"⑦ EfficientNetV2-B0 (effv2b0, weights {cfg.weights}) · {len(train)} train images · batch {cfg.batch}", flush=True)
    tr.summary(backbone)
    train_result = tr.train(model, backbone, cfg.results_dir, classes, cfg)
    print(f"Training finished in {train_result['seconds']:.0f} s", flush=True)
    plots.plot_history(train_result)
    # ⑧ ⑨
    split_results = {}
    for name in ("val", "test"):
        subset = aug_table[aug_table.split == name]
        r = evaluate.evaluate(subset, evaluate.predict(model, subset, cfg.results_dir, cfg.batch, cfg.image_size), classes, name)
        _show(r["per_class"])
        plots.plot_confusion_matrix(r["cm"], classes, f"Confusion matrix on the {name} split ({len(subset)} images)")
        split_results[name] = {**r, "index": subset.index}
    _show(funnel)
    print("Saved:", save_results.save_model_and_metrics(cfg.results_dir, cfg, model, aug_table, classes, split_results, train_result, funnel, sensitivity))
    save_results.save_done(cfg.results_dir, "run_pipeline.py")
    return {"data_aug": aug_table, "model": model, "results": {t: r["metrics"] for t, r in split_results.items()}, "history": train_result}
