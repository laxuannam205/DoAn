"""deepgray: the 9-step DeepGray pipeline, from raw PE files to grayscale images for a CNN and the evaluation metrics.

Importing the package loads nothing heavy (a module is loaded only when first used: dg.dedup.deduplicate(...)), so a machine without
TensorFlow can still run ① → ⑥ (build the grayscale images); ⑦ → ⑨ need TensorFlow (Colab GPU).

    ① data           file list, labels (folder names), first-seen timestamps, dropping files listed in a CSV
    ② dedup          de-duplication on the raw binaries: SHA-256 → MinHash + LSH → Jaccard on byte 16-grams ≥ τ → filtering (union-find)
    ③ grayscale      1 byte = 1 pixel, width W from the Nataraj (2011) table
    ④ pca            PCA keeping 95 % of the variance, then resize to 512 × 512 (ImageStore: an image is built only when needed)
    ③ ④ image_cache  image memory table: the 512 × 512 image of a file is saved the first time it is built and reused by later runs (key: SHA-256 of the content)
    ⑤ split          60 / 20 / 20 inside each family by time (families without timestamps: seeded random)
    ⑥ balance        balancing BY AUGMENTATION, train split only — the rule: no undersampling, the families with < 1,000 files (after ②) are flagged …
    ⑥ augment        … and each of their train images yields the 7 remaining symmetries of the square (group D4); the PNGs are then saved (end of stage 1)
    save_results     evidence of step ②; grayscale PNGs + image_list.csv (output of ① → ⑥); model, results.json, DONE.json (after ⑨)

    Shared by every CNN in ⑦ → ⑨ (the CNN itself lives in its own package next to deepgray/, here effv2b0/):
    image_loader     reads the images/<split>/<family>/*.png tree into an image table and a tf.data.Dataset; copies images to the Colab disk
    evaluate         ⑧ ⑨: predictions from an image table; accuracy, per-family and macro precision / recall / F1, confusion matrix; model reload
    compat           Keras 2 / Keras 3, seed, mixed precision, GPU and environment description

    config           every parameter of the 9 steps in one dataclass (shared by the notebook and run_pipeline.py)
    pipeline         runs all 9 steps with one command (no notebook needed)
    plots            figures   ·   record: the notebook records / replays the outputs of the ① → ⑥ cells
"""
import importlib

__version__ = "6.0"     # algorithm = version 6: ② τ = 0.7 · ⑥ no undersampling, D4 (7 images per original, no T3) · ⑦ effv2b0 two-phase training
__variant__ = "6 compact perfile"       # code layout (rebuilt 2026-11-12), cross-checked function by function against version 6 in CROSSCHECK_V6.md
#   2026-11-22 "6 compact random": BODMAS-5 with a seeded random split (seed 42) — the ⚙️ cell sets timestamp_file = None; algorithm and deepgray/ code unchanged from v6 compact
#   2026-11-23: code, notebook and documents translated to English (identifiers, file and column names included); logic unchanged, checked token by token
#   2026-12-05: image memory table of ③ ④ (image_cache.py, Config.image_cache_dir): a file whose image was built by an earlier run skips ③ ④ and reuses it; pixels unchanged
__all__ = ["data", "dedup", "grayscale", "pca", "image_cache", "balance", "split", "augment", "save_results",
           "image_loader", "evaluate", "compat", "config", "pipeline", "plots", "record", "Config"]


def __getattr__(name):
    if name == "Config":
        return importlib.import_module(".config", __name__).Config
    if name in __all__:
        return importlib.import_module(f".{name}", __name__)
    raise AttributeError(f"module 'deepgray' has no attribute '{name}'")
__steps__ = "2026-11-24"  # step numbering: ⑤ split · ⑥ balancing by augmentation (rule + 7 symmetries + PNGs, train only) · ⑦ train the CNN (README section 0.6)
