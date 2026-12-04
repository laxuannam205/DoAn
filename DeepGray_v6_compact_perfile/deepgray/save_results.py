"""Saving results: the evidence of step ② (so the committee can re-check it), grayscale PNGs + image_list.csv (output of ① → ⑥),
the CNN model + results.json (after ⑨) and DONE.json (written last, for the inventory)."""
import datetime
import hashlib
import json
import pathlib

import numpy as np
import pandas as pd

from . import __variant__, __version__
from . import dedup as dd


def _csv(table, path, **kw):
    table.to_csv(path, encoding="utf-8-sig", **kw)      # utf-8-sig: Excel opens the file with the right encoding


def save_dedup(folder, table, result):
    """Step ②: dedup_results.csv (one row per original file, the columns of the guideline + extra columns), sensitivity_table.csv,
    jaccard_edges.csv (every pair with an exactly computed J), mixed_label_groups.csv and large_groups.csv (for manual review)."""
    out = pathlib.Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    main = result["results"][result["threshold"]]
    _csv(dd.dedup_table(main), out / "dedup_results.csv", index=False)
    _csv(dd.sensitivity_table(table, result["results"], result["threshold"]), out / "sensitivity_table.csv")
    edges = result["edges"]
    _csv(pd.DataFrame({"file_i": table.filename.loc[edges.i].to_numpy(), "label_i": table.label.loc[edges.i].to_numpy(),
                       "file_j": table.filename.loc[edges.j].to_numpy(), "label_j": table.label.loc[edges.j].to_numpy(),
                       "J": edges.J.round(5).to_numpy(), "exact": edges.exact.to_numpy(),
                       "J_sample": edges.J_sample.round(5).to_numpy(), "J_minhash": edges.J_minhash.round(4).to_numpy()}),
         out / "jaccard_edges.csv", index=False)
    cols = ["group_id", "filename", "label", "group_size", "kept", "reason", "J_max", "representative", "timestamp"]
    _csv(main[main.mixed_label][cols].sort_values(["group_id", "label"]), out / "mixed_label_groups.csv", index=False)
    _csv(main[main.large_group][cols].sort_values(["group_id", "label"]), out / "large_groups.csv", index=False)
    return sorted(p.name for p in out.glob("*.csv"))


def image_name(r, a):
    """PNG file name of one image. An ORIGINAL image keeps its file name without extension (BODMAS file names are already the SHA-256 of the sample).
    An AUGMENTED image is named by the SHA-256 of its own content (the pixel bytes): the name looks random, reveals neither the transform nor the
    source image, and the same image always gets the same name (unchanged on a re-run). Provenance is in image_list.csv (columns source_image, augmentation, aug_params)."""
    from .augment import image_hash
    return image_hash(a) if r.get("augmentation") else pathlib.Path(r.filename).stem


def save_images(folder, aug_table, images, report_every=1000):
    """GRAYSCALE IMAGE OUTPUT: every image fed to the CNN (train including the augmented images, val, test) is saved as an 8-bit single-channel PNG
    in the tree <folder>/images/<split>/<label>/<name>.png (name from image_name). The old images folder is deleted first (so images of a previous
    run never mix in). Returns a Series: row index -> image path RELATIVE to folder (e.g. images/train/worm/ab12….png),
    so the whole results folder still works after being copied to another machine / to Drive. Images not built yet are built (③ ④) while saving;
    report_every = print progress every this many images (0 = never)."""
    import shutil
    import time
    from PIL import Image
    folder = pathlib.Path(folder)
    root = folder / "images"
    if root.exists():
        shutil.rmtree(root)
    paths, t0 = {}, time.time()
    for n, (i, r) in enumerate(aug_table.iterrows(), 1):
        a = np.asarray(images[i], np.uint8)
        if a.ndim != 2:
            raise ValueError(f"Image {i} is not a single-channel grayscale image: {a.shape}")
        p = root / r.split / r.label / f"{image_name(r, a)}.png"
        if p.exists():
            raise ValueError(f"Two images with the same name {p}: image {i} has the same content as an image already saved")
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(a).save(p)                   # 2-D uint8 array -> PNG mode "L" (8-bit grayscale)
        paths[i] = p.relative_to(folder).as_posix()
        if report_every and (n % report_every == 0 or n == len(aug_table)):
            print(f"  saved {n:,}/{len(aug_table):,} images · {time.time() - t0:.0f} s", flush=True)
    return pd.Series(paths, name="image_path")


LIST_COLUMNS = ["filename", "label", "split", "augmentation", "aug_params", "source_image", "timestamp", "file_size", "prediction", "path", "image_path"]


def save_image_list(folder, aug_table):
    """image_list.csv: one row per grayscale image (index id, original file, family, split, augmentation, parameters, source image, PNG path;
    plus the prediction column when available). Written right after the images are saved (⑥) so the images on disk and the table always match; rewritten after ⑨ with the predicted family."""
    out = pathlib.Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    _csv(aug_table[[c for c in LIST_COLUMNS if c in aug_table]], out / "image_list.csv", index_label="id")
    return "image_list.csv"


def save_model(folder, model):
    """Saves the Keras CNN -> model.keras (architecture and weights)."""
    out = pathlib.Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    model.save(str(out / "model.keras"))
    return "model.keras"


def save_model_and_metrics(folder, config, model, aug_table, cnn_classes, split_results, history, funnel, sensitivity=None):
    """model.keras (CNN), image_list.csv (per image: original file, family, split, augmentation, predicted family, PNG path),
    results.json (code version + parameters + image counts after each step + val / test results + training history)."""
    out = pathlib.Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    save_model(out, model)
    pred = pd.concat([pd.Series([cnn_classes[d] for d in r["prediction"]], index=r["index"]) for r in split_results.values()])
    save_image_list(out, aug_table.assign(prediction=pred))
    content = {"deepgray": __version__, "variant": __variant__, "params": config.to_dict(),
               "image_counts": {k: int(v) for k, v in funnel.items()}, "classes": list(cnn_classes)}
    if sensitivity is not None:
        content["sensitivity_table"] = {str(k): {c: int(x) for c, x in v.items()} for k, v in sensitivity.T.to_dict().items()}
    content.update({t: r["metrics"] for t, r in split_results.items()})
    content["train_history"] = history
    with open(out / "results.json", "w", encoding="utf-8") as f:
        json.dump(content, f, ensure_ascii=False, indent=1, default=str)
    return sorted(p.name for p in out.iterdir())


def _sha256_file(p, block=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(block):
            h.update(chunk)
    return h.hexdigest()


def save_done(folder, note=""):
    """DONE.json: written LAST, once every result file is on disk — time, size + SHA-256 of results.json, model.keras, image_list.csv,
    dedup_results.csv and the number of PNGs in images/. The inventory cell reads this file to know that the run completed."""
    out = pathlib.Path(folder)
    files = {}
    for name in ("results.json", "model.keras", "image_list.csv", "dedup_results.csv"):
        p = out / name
        if p.is_file():
            files[name] = {"bytes": p.stat().st_size, "sha256": _sha256_file(p)}
    content = {"time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "deepgray": __version__, "variant": __variant__,
               "n_png": sum(1 for _ in (out / "images").rglob("*.png")) if (out / "images").is_dir() else 0,
               "files": files, "note": note}
    (out / "DONE.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    return content


OLD_STEP_KEYS = (("⑦ Train after augmentation", "⑥ Train after augmentation"), ("⑥ ↳ ", "⑤ ↳ "),
                 ("⑤ No undersampling (7.1 augments: ", "⑥ No undersampling (augmented: "), ("⑤ After balancing", "⑤ Undersampled before the split"))


def current_step_names(counts):
    """image_counts of a results.json written before the step renumbering of 2026-11-24 (old ⑤ balance / ⑥ split / 7.1 augment / 7.2 train) with the keys
    renamed to today's step numbers (⑤ split / ⑥ balancing by augmentation / ⑦ train); the values are untouched. Today's keys pass through unchanged."""
    if not any(k.startswith("⑦") for k in counts):
        return dict(counts)
    out = {}
    for k, v in counts.items():
        for old, new in OLD_STEP_KEYS:
            if k.startswith(old):
                k = new + k[len(old):]
                break
        out[k] = v
    return out
