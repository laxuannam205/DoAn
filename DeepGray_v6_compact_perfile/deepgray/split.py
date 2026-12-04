"""Step ⑤ · Temporal split: oldest 60% -> train, next 20% -> val (⑧, epoch selection), newest 20% -> test (⑨, held out)."""
import numpy as np
import pandas as pd

SPLIT_ORDER = ["train", "val", "test"]    # from oldest to newest


def split_dataset(table, ratio=(0.6, 0.2, 0.2), seed=42):
    """Adds the columns 'split' and 'split_method', splitting inside each class. ratio = (train, val, test).
    A class whose files all have timestamps: sorted old -> new, the oldest part -> train, the next -> val, the newest -> test.
    A class missing timestamps (e.g. benign): shuffled inside the class (seeded) and cut the same way."""
    if abs(sum(ratio) - 1) > 1e-9:
        raise ValueError(f"The split ratios must sum to 1 (currently {sum(ratio):g})")
    rng = np.random.default_rng(seed)
    table = table.assign(split="", split_method="")
    for label, group in table.groupby("label"):
        n = len(group)
        n_val, n_test = round(n * ratio[1]), round(n * ratio[2])
        n_train = n - n_val - n_test
        if group.timestamp.notna().all():
            idx, method = group.sort_values("timestamp", kind="stable").index.to_numpy(), "temporal"
        else:
            idx, method = rng.permutation(group.index.to_numpy()), "random (no timestamps)"
        table.loc[idx[:n_train], "split"] = "train"
        table.loc[idx[n_train:n_train + n_val], "split"] = "val"
        table.loc[idx[n_train + n_val:], "split"] = "test"
        table.loc[idx, "split_method"] = method
    return table


def check_split_order(table):
    """Temporally split classes: True if no train image is newer than a val image and no val image is newer than a test image."""
    result = {}
    for label, group in table[table.split_method == "temporal"].groupby("label"):
        t = {split: group.timestamp[group.split == split] for split in SPLIT_ORDER}
        result[label] = bool(t["train"].max() <= t["val"].min() and t["val"].max() <= t["test"].min())
    return result


def time_ranges(table):
    """Each temporally split class: the time range (earliest → latest, UTC) of every split."""
    ranges = {label: {split: f"{g.min():%Y-%m-%d} → {g.max():%Y-%m-%d}" if len(g) else "—"
                      for split in SPLIT_ORDER for g in [group.timestamp[group.split == split]]}
              for label, group in table[table.split_method == "temporal"].groupby("label")}
    return pd.DataFrame(ranges).T


def image_counts(table):
    """Number of images of each class in every split (rows = classes, columns = train / val / test)."""
    return pd.crosstab(table.label, table.split).reindex(columns=SPLIT_ORDER, fill_value=0)
