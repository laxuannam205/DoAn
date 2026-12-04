"""Step ④ · PCA keeping 95% of the variance (each image row = 1 sample), then resize to 512 × 512."""
import time

import numpy as np
from PIL import Image

from .grayscale import bytes_to_grayscale
from .data import read_bytes


def pca_keep_variance(image, threshold=0.95):
    """PCA on one image (each row = 1 sample with W dimensions). Returns (reconstructed image H × W, k, cumulative variance ratio)."""
    Xc = image.astype(np.float64)
    mean = Xc.mean(axis=0)
    Xc -= mean                                             # 1) subtract the column means
    C = Xc.T @ Xc / max(len(Xc) - 1, 1)                    # 2) covariance matrix W × W
    eigval, eigvec = np.linalg.eigh(C)                     # 3) eigenvalues & eigenvectors
    order = np.argsort(eigval)[::-1]
    eigval, eigvec = np.clip(eigval[order], 0, None), eigvec[:, order]
    if eigval.sum() == 0:                                  # "flat" image: every row identical
        return image.copy(), 0, np.ones(1)
    ratio = np.cumsum(eigval) / eigval.sum()
    k = min(int(np.searchsorted(ratio, threshold)) + 1, len(ratio))   # 4) number of directions to keep
    V = eigvec[:, :k]
    Z = Xc @ V                                             # 5) compress:    H × W -> H × k
    del Xc                                                 #    (an 80 MB file = a 650 MB matrix: never hold two copies)
    X_new = Z @ V.T                                        #    reconstruct: H × k -> H × W
    X_new += mean
    np.clip(X_new, 0, 255, out=X_new)
    return np.rint(X_new, out=X_new).astype(np.uint8), k, ratio


def resize_square(image, size=512):
    """Resizes the image to size × size (bilinear interpolation)."""
    return np.asarray(Image.fromarray(image).resize((size, size), Image.Resampling.BILINEAR))


def image_from_bytes(b, variance=0.95, size=512):
    """Steps ③ + ④ for the bytes of one file (uint8 array): grayscale -> PCA -> size × size. Returns (uint8 image, k)."""
    a_pca, k, _ = pca_keep_variance(bytes_to_grayscale(b)[0], variance)
    return resize_square(a_pca, size), k


def image_of_file(path, variance=0.95, size=512):
    """Steps ③ + ④ for one file: bytes -> grayscale -> PCA -> size × size. Returns (uint8 image, k)."""
    return image_from_bytes(read_bytes(path), variance, size)


class ImageStore(dict):
    """Store of 512 × 512 images: ImageStore[row index] = image. The image of a file is built (steps ③ + ④) the first time it is needed, then kept.
    The balancing rule of step ⑥ reads only the per-class counts, so the files dropped by the version-1 undersampling (off) never go through PCA: identical result, much faster.
    Augmented images (step ⑥): rebuild[index] = function recreating the image from its original; built every time it is needed, not kept
    (6,720 images of 512 × 512 are 1.8 GB of RAM); assigning images[index] = image directly keeps it like a plain dict.
    keep: None = keep every original image built; a set of indices = keep only the images of these rows, the others are built, returned and dropped
    (every 10,000 images of 512 × 512 are 2.6 GB of RAM; only the original train images of the families augmented in the same step need to be kept).
    cache: an image_cache.ImageCache = the image memory table (2026-12-05). The image of a file is first looked up there by the SHA-256 of the file content;
    it is built (③ + ④) only when it is not there, then saved for the later runs. None = every image is built from the bytes (the behaviour before)."""

    def __init__(self, table, variance=0.95, size=512, keep=None, cache=None):
        super().__init__()
        self.path, self.variance, self.size = table.path.to_dict(), variance, size
        self.k = {}
        self.rebuild = {}
        self.keep = keep
        if cache is not None and (cache.variance, cache.size) != (variance, size):
            raise ValueError(f"The image memory table was opened for PCA {cache.variance:g} / {cache.size} px, not for {variance:g} / {size} px")
        self.cache = cache

    def __missing__(self, i):
        if i in self.rebuild:
            return self.rebuild[i]()
        a, self.k[i] = (self.cache.get(self.path[i]) if self.cache is not None      # image memory table: reused when already built, else built and added
                        else image_of_file(self.path[i], self.variance, self.size))
        if self.keep is None or i in self.keep:
            self[i] = a
        return a

    def build(self, indices, report_every=500):
        """Builds the images of the rows `indices` in advance (prints progress)."""
        todo = [i for i in indices if i not in self]
        t0 = time.time()
        for n, i in enumerate(todo, 1):
            self[i]
            if n % report_every == 0 or n == len(todo):
                print(f"  built the images of {n:,}/{len(todo):,} files · {time.time() - t0:.0f} s", flush=True)


def images_for_table(table, variance=0.95, size=512, report_every=500):
    """Every file of table -> dict IMAGES[row index] = size × size image, and a Series k (number of PCA directions kept)."""
    IMAGES, k_col, t0 = {}, {}, time.time()
    for n, (i, p) in enumerate(table.path.items(), 1):
        IMAGES[i], k_col[i] = image_of_file(p, variance, size)
        if n % report_every == 0 or n == len(table):
            print(f"  processed {n:,}/{len(table):,} files · {time.time() - t0:.0f} s", flush=True)
    return IMAGES, k_col
