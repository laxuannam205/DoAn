"""Step ⑥ · Image augmentation, train split ONLY: Nisa et al., Applied Sciences 2020, 10, 4966, section 3.3
(Eq. 2–5, Table 2, Algorithm 1).

Every original train image of the families flagged by the balancing rule of ⑥ yields ALL the cases of the `augmentation` config (Config.augmentation), by default DEFAULT:
    T1 flip: horizontal flip
    T2 rotation: β = 90°, 180°, 270° (multiples of 90° only: an oblique angle such as 45° pushes the 4 corners out of the frame)
    T1+T2: horizontal flip THEN rotation β = 90°, 180°, 270° (p = p_flip · p_rotate; 180° is exactly the vertical flip of Algorithm 1)
→ every original yields 7 images = the 7 remaining symmetries of the square (group D4), all PERMUTATIONS of the pixels: no pixel lost, none added.
  T3 (flip then shift) is not used: the part shifted out of the frame is filled with 0, i.e. a fake band of 0x00 bytes at the border, present only in the
  train images of the augmented families (measured on 515 T3 images of an earlier run: 9.80 % of the image lost on average, 0.59 – 18.93 %). The code
  of T3 and of the vertical flip is kept so that other configurations can use it (cases).
"""
import hashlib

import numpy as np
import pandas as pd

ROTATION_RANGE = (0, 180)   # section 3.3: rotation by a random angle from 0° to 180° (when T2 is a number of random cases)
SHIFT_RATIO = 0.10          # T3: Tx, Ty random within ±10% of the image side (the paper gives no range)
TRANSFORMS = ("T1 horizontal flip", "T1 vertical flip", "T2 rotation", "T1+T2 rotation", "T3")
DEFAULT = {"T1": ["horizontal"], "T2": [90, 180, 270], "T1T2": [90, 180, 270], "T3": 0}            # 7 images per original (D4), no T3


# ---- Table 2: affine matrices p (row-vector form: [x' y' 1] = [x y 1] · p) ----
def p_flip():                 # T1 Flipping
    return np.array([[-1, 0, 0], [0, 1, 0], [0, 0, 0]], dtype=float)


def p_rotate(beta_deg):       # T2 Rotation, β = rotation angle (degrees)
    b = np.deg2rad(beta_deg)
    return np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])


def p_t3(Tx, Ty):             # T3 (called "Scaling" in Table 2): the last row holds Tx, Ty
    return np.array([[-1, 0, 0], [0, 1, 0], [Tx, Ty, 1]], dtype=float)


def p_flip_v():               # vertical flip: Algorithm 1 ("image flipping (Vertical and Horizontal)")
    return np.array([[1, 0, 0], [0, -1, 0], [0, 0, 0]], dtype=float)


def p_flip_rotate(beta_deg):  # T1+T2: horizontal flip THEN rotation β. Row-vector form, so [x y 1] · p_flip · p_rotate = product of the two Table 2 matrices
    return p_flip() @ p_rotate(beta_deg)    # (entry [2, 2] = 0 like the paper's p_flip; affine_transform only uses the 2×2 block and the shift row)


def coordinate_matrix(H, W):
    """Eq. (2): A_k, each row [x y 1] is the coordinate of one pixel (origin at the image centre)."""
    rows, cols = np.mgrid[0:H, 0:W]
    x, y = cols.ravel() - (W - 1) / 2, rows.ravel() - (H - 1) / 2
    return np.column_stack([x, y, np.ones_like(x)])


def forward_transform(image, p):
    """Literal Eq. (3): M_t = A_k · p, then every pixel is placed at its new coordinate (rotations leave holes: for comparison only)."""
    H, W = image.shape
    Mt = coordinate_matrix(H, W) @ p
    cols, rows = np.rint(Mt[:, 0] + (W - 1) / 2).astype(int), np.rint(Mt[:, 1] + (H - 1) / 2).astype(int)
    inside = (cols >= 0) & (cols < W) & (rows >= 0) & (rows < H)
    new = np.zeros(H * W, image.dtype)
    new[rows[inside] * W + cols[inside]] = image.ravel()[inside]
    return new.reshape(H, W)


def affine_transform(image, p):
    """The same Eq. (3) transform, applied BACKWARDS so the new image has no holes: every point (x', y') of the new image takes the value
    of the source point (x, y) = ((x', y') − t) · L⁻¹ (L = top-left 2×2 block of p, t = [Tx Ty]); outside the source image = 0 (black).
    Nearest point, no interpolation, so no new byte values are created."""
    H, W = image.shape
    A = coordinate_matrix(H, W)
    L, t = p[:2, :2], p[2, :2]
    src = (A[:, :2] - t) @ np.linalg.inv(L)
    cols, rows = np.rint(src[:, 0] + (W - 1) / 2).astype(int), np.rint(src[:, 1] + (H - 1) / 2).astype(int)
    inside = (cols >= 0) & (cols < W) & (rows >= 0) & (rows < H)
    new = np.zeros(H * W, image.dtype)
    new[inside] = image[rows[inside], cols[inside]]
    return new.reshape(H, W)


def make_transform(name, rng, H, W, param=None):
    """(matrix p, parameter description) for one transform. param = fixed parameter (angle β of T2; (Tx, Ty) of T3);
    None = random from rng (seeded)."""
    if name in ("T1 horizontal flip", "T1"):
        return p_flip(), ""
    if name in ("T1 vertical flip", "vertical flip"):
        return p_flip_v(), ""
    if name == "T2 rotation":
        if param is not None:
            beta = float(param)
            return p_rotate(beta), f"β = {beta:g}°"
        beta = rng.uniform(*ROTATION_RANGE)
        return p_rotate(beta), f"β = {beta:.0f}°"
    if name == "T1+T2 rotation":
        if param is not None:
            beta = float(param)
            return p_flip_rotate(beta), f"β = {beta:g}°"
        beta = rng.uniform(*ROTATION_RANGE)
        return p_flip_rotate(beta), f"β = {beta:.0f}°"
    if name == "T3":
        if param is not None:
            Tx, Ty = int(param[0]), int(param[1])
        else:
            dx, dy = round(SHIFT_RATIO * W), round(SHIFT_RATIO * H)
            Tx, Ty = int(rng.integers(-dx, dx + 1)), int(rng.integers(-dy, dy + 1))
        return p_t3(Tx, Ty), f"Tx = {Tx}, Ty = {Ty}"
    raise ValueError(f"No transform {name!r}; the transforms are: {TRANSFORMS}")


def cases(config=None):
    """Expands the augmentation config into a list [(transform name, fixed parameter or None = random), ...].
    config = {"T1": ["horizontal", "vertical"] (flip kinds),
              "T2": [45, 90, ...] (fixed angles) or k (k random angles in ROTATION_RANGE),
              "T1T2": [90, 180, 270] (horizontal flip then rotation by fixed angles) or k (k random angles),
              "T3": [[Tx, Ty], ...] (fixed shifts) or k (k random shifts)}; None = DEFAULT."""
    cfg = DEFAULT if config is None else config
    lst = []
    for kind in cfg.get("T1", []):
        if kind not in ("horizontal", "vertical"):
            raise ValueError(f"T1 only accepts 'horizontal' or 'vertical', got {kind!r}")
        lst.append(("T1 horizontal flip" if kind == "horizontal" else "T1 vertical flip", None))
    t2 = cfg.get("T2", 0)
    lst += [("T2 rotation", None)] * int(t2) if isinstance(t2, int) else [("T2 rotation", float(b)) for b in t2]
    t12 = cfg.get("T1T2", 0)
    lst += [("T1+T2 rotation", None)] * int(t12) if isinstance(t12, int) else [("T1+T2 rotation", float(b)) for b in t12]
    t3 = cfg.get("T3", 0)
    lst += [("T3", None)] * int(t3) if isinstance(t3, int) else [("T3", (int(v[0]), int(v[1]))) for v in t3]
    fixed = [(t, pr) for t, pr in lst if pr is not None or t in ("T1 horizontal flip", "T1 vertical flip")]
    if len(set(fixed)) != len(fixed):
        raise ValueError("The augmentation config repeats a fixed case")
    return lst


def describe_case(name, param):
    if param is None:
        return name if name in ("T1 horizontal flip", "T1 vertical flip") else f"{name} (random)"
    return f"{name} {param:g}°" if name in ("T2 rotation", "T1+T2 rotation") else f"{name} ({param[0]}, {param[1]})"


def image_hash(image):
    return hashlib.sha256(np.ascontiguousarray(image).tobytes()).hexdigest()


def augment_train(table, images, seed=42, config=None, classes=None):
    """Eq. (4)-(5) for the TRAIN SPLIT: every original image a_k yields all the cases of cases(config) (in that order),
    appended as rows to the table (indices from 1,000,000, columns augmentation / aug_params / source_image). New images go into `images`: if `images`
    is a pca.ImageStore (has rebuild) only (source image, p) is recorded and the image is rebuilt when needed (saves RAM); a plain dict keeps the image.
    A generated image identical (SHA-256) to an existing one: a random case draws other parameters (at most 20 tries), a fixed case
    (flip, fixed angle) is dropped and recorded in table.attrs["augmentation"]["skipped"].
    classes: augment only the train images of these families (flagged by the balancing rule of ⑥); None = every family."""
    rng = np.random.default_rng(seed)
    case_list = cases(config)
    table = table.assign(augmentation="", aug_params="", source_image=table.index)
    train = table[table.split == "train"]
    if classes is not None:
        train = train[train.label.isin(classes)]
    existing = {image_hash(images[i]) for i in train.index}
    new_rows, new_id, skipped = [], 1_000_000, []
    for i in train.index:
        a_src = images[i]
        for name, param in case_list:
            random = param is None and name not in ("T1 horizontal flip", "T1 vertical flip")
            for _ in range(20 if random else 1):
                p, aug_params = make_transform(name, rng, *a_src.shape, param)
                new = affine_transform(a_src, p)
                if (h := image_hash(new)) not in existing:
                    break
            else:
                skipped.append({"source_image": i, "augmentation": name, "aug_params": aug_params})
                continue                                 # no new distinct image: drop this case
            existing.add(h)
            if hasattr(images, "rebuild"):
                images.rebuild[new_id] = (lambda src=i, p=p: affine_transform(images[src], p))
            else:
                images[new_id] = new
            new_rows.append({**table.loc[i].to_dict(), "augmentation": name, "aug_params": aug_params, "source_image": i, "id": new_id})
            new_id += 1
    result = pd.concat([table, pd.DataFrame(new_rows).set_index("id").rename_axis(None)]) if new_rows else table
    result.attrs["augmentation"] = {"cases": [describe_case(t, pr) for t, pr in case_list], "skipped": skipped,
                                    "classes": sorted(train.label.unique())}
    return result
