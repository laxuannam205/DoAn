"""Every parameter of the 9-step DeepGray pipeline in one place (shared by the notebook and the run_pipeline.py command).
The defaults below are the version 6 configuration on BODMAS; the notebook only fills in the paths and the class list."""
import dataclasses
import json
import pathlib
from typing import Optional


@dataclasses.dataclass
class Config:
    # ① Input data
    data_dir: str = ""                        # root folder: each sub-folder = 1 class (malware family, benign)
    classes: Optional[list] = None            # names of the sub-folders to take; None = all
    timestamp_file: Optional[str] = None      # bodmas_metadata.csv (first seen); None = no timestamps (② keeps the smallest SHA-256, ⑤ splits at random)
    drop_list: Optional[str] = None           # CSV (columns filename, family) of files dropped from the trojan class right at ①; None = drop nothing
    keep_list: Optional[str] = None           # CSV (label, filename, + the ② results) = files that ALREADY PASSED ② in another run (e.g. BODMAS 8 classes): ① keeps exactly these files,
                                              #   ② does NOT de-duplicate again (keeps all, copies the ② results of that run). Used when dropping classes while keeping the files / images / split of the other classes
    reference_edges: Optional[str] = None     # jaccard_edges.csv of that run, reduced to the pairs inside keep_list (② report and visual check); None = none
    max_per_class: Optional[int] = None       # trial run: take at most this many random files per class; None = take all
    # ② De-duplication (SHA-256 → Jaccard on byte n-grams → filtering)
    n_gram: int = 16                          # n = 16 bytes, after BitShred
    threshold: float = 0.7                    # τ: J ≥ τ is a near-duplicate
    sensitivity_thresholds: tuple = (0.5, 0.6)   # extra runs for the sensitivity check (the table always has 0.5 / 0.6 / 0.7)
    k_minhash: int = 128                      # number of values in the MinHash signature
    minhash: str = "one_permutation"          # "one_permutation" (fast) or "k_hashes" (literal k hash functions, slow)
    keep_rule: str = "earliest"               # group representative: "earliest" (per the guideline) or "latest"
    mixed_label: str = "keep"                 # mixed-label groups: "keep" (keep the whole group, flag it), "within_class", or "drop" (remove the whole group; RawMal-TF)
    dedup_method: str = "union_find"          # "union_find" (the guideline: connected components, one representative per group, mixed_label decides the mixed groups)
                                              #   | "per_file" (2026-12-02, policy C′, BODMAS): J computed for EVERY candidate pair; a file is removed when it is a
                                              #   near-duplicate (J ≥ τ) of an already kept file of its class (earliest first), then every kept file that is a
                                              #   near-duplicate of a file of ANOTHER class is removed too; mixed_label is ignored. Slower step ② (nothing skipped)
    large_group: int = 50                     # groups with > 50 files: flagged for manual review
    drop_large_groups: bool = True            # False: large groups are kept whole until reviewed
    n_threads: int = 4                        # file-reading threads
    memory_mb: int = 2048                     # RAM budget for the n-gram sets when computing exact J
    n_pairs_to_view: int = 30                 # number of removed pairs shown for the visual check
    # ③ ④ Grayscale image, PCA
    variance: float = 0.95                    # PCA keeps 95 % of the variance
    image_size: int = 512                     # CNN input 512 × 512
    build_all_images: bool = False            # True: build the image of EVERY kept file right at step ④ (slow); False: build on demand (identical result)
    image_cache_dir: Optional[str] = None     # image memory table of ③ ④ (deepgray/image_cache.py, 2026-12-05): the 512 × 512 image of a file is saved there the first time it is
                                              #   built and reused by later runs (key = SHA-256 of the file content + PCA variance + image size + conversion code); None = off:
                                              #   every image is built from the bytes
    image_cache_verify: int = 10              # every run also rebuilds the first this many reused images from the bytes and compares them with the saved ones (0 = no check)
    # ⑥ Balancing
    undersample: bool = False                 # False: keep every file after ②; True: reduce every family to the smallest one
    augment_threshold: Optional[int] = 1000   # families with FEWER than this many files (after ②) get their train images augmented (same step); None = every family
    # ⑤ Split
    split_ratio: tuple = (0.6, 0.2, 0.2)      # train / val / test, by time inside each class (val = ⑧ epoch selection, test = ⑨ held out)
    # ⑥ Augmentation (train only, Nisa et al. 2020): every original image yields all the cases below (see deepgray/augment.py)
    augmentation: dict = dataclasses.field(default_factory=lambda: {   # the 7 remaining symmetries of the square (D4)
        "T1": ["horizontal"],                          # horizontal flip
        "T2": [90, 180, 270],                          # rotations by fixed angles (degrees); or an int k = k random angles in 0°–180°
        "T1T2": [90, 180, 270],                        # horizontal flip THEN rotation by these angles (180° = vertical flip)
        "T3": 0})                                      # flip then shift: unused (fake 0x00 band at the border); an int k or [[Tx, Ty], ...] to enable
    # ⑦ CNN: EfficientNetV2-B0 from the effv2b0 package (TensorFlow / Keras), two-phase training
    model: str = "effv2b0"                    # name written to the results (architecture fixed in effv2b0/backbone.py)
    weights: str = "imagenet"                 # "imagenet" (transfer learning) or "none" (from scratch)
    batch: int = 16                           # reduce when the GPU runs out of memory (16 -> 8)
    dropout: float = 0.3                      # Dropout of the classification head
    label_smoothing: float = 0.1              # softens the one-hot labels (true label 0.9)
    class_weight: str = "balanced"            # "balanced" (w = N / (K·n): families with few train images get a large weight) or "none"
    epochs_phase_1: int = 10                  # phase 1: backbone frozen, head only (Adam)
    lr_phase_1: float = 1e-3
    patience_phase_1: int = 3                 # early stopping when the macro-F1 on the selection split has not improved for this many epochs
    unfreeze_from: str = "block6a"            # phase 2: unfreeze the backbone from this block ("block6a" light, "block5a" more, "top_conv" least)
    epochs_phase_2: int = 30                  # 0 = skip phase 2
    lr_phase_2: float = 1e-4                  # MUST be small: lr 1e-3 destroys the features once the backbone is unfrozen
    weight_decay: float = 0.01                # AdamW
    lr_final_ratio: float = 0.01              # cosine decay brings lr down to lr × this ratio at the end of phase 2
    patience_phase_2: int = 7
    mixed_precision: bool = False             # True: float16 compute on the GPU (faster, less memory); turn off if the loss becomes NaN
    select_split: Optional[str] = "val"       # split used for early stopping / epoch selection: "val" (⑧; test ⑨ stays the newest unseen samples),
                                              # "test" or None (no early stopping, run every epoch)
    seed: int = 42                            # fixes every random component
    # Output
    cache_dir: Optional[str] = None           # cache of step ② (SHA-256, MinHash, J): a re-run does not read the files again
    results_dir: Optional[str] = None         # where results are written; REQUIRED from ⑥ on (PNGs go to <here>/images/, ⑦ reads them from there)

    def sources(self):
        from .data import sources_from_dir
        return sources_from_dir(self.data_dir, self.classes)

    def to_dict(self):
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in dataclasses.asdict(self).items()}

    def save(self, path):
        pathlib.Path(path).write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")

    @classmethod
    def load(cls, path):
        d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        names = {f.name for f in dataclasses.fields(cls)}
        unknown = sorted(set(d) - names)
        if unknown:
            raise ValueError(f"Parameters not in Config: {unknown}")
        for k in ("sensitivity_thresholds", "split_ratio"):
            if k in d:
                d[k] = tuple(d[k])
        return cls(**d)
