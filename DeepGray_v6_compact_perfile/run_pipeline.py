"""Runs the 9-step DeepGray pipeline with one command (no notebook needed).

    python run_pipeline.py config.json                  # ① → ⑨ (parameters in the JSON file, keys as in deepgray/config.py)
    python run_pipeline.py config.json --dedup-only     # only ① ② (de-duplication)
    python run_pipeline.py config.json --cnn-only       # only ⑦ → ⑨ (effv2b0) on the PNGs already in <results_dir>/images/

Write a sample configuration file:  python run_pipeline.py --sample config.json
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from deepgray import pipeline  # noqa: E402
from deepgray.config import Config  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="DeepGray: the 9-step pipeline")
    ap.add_argument("config", help="JSON parameter file")
    ap.add_argument("--dedup-only", action="store_true", help="run only steps ① ② (de-duplication)")
    ap.add_argument("--cnn-only", action="store_true", help="run only ⑦ → ⑨ on the PNGs already in <results_dir>/images/")
    ap.add_argument("--sample", action="store_true", help="write a sample configuration file and exit")
    a = ap.parse_args()
    if a.sample:
        root = pathlib.Path(__file__).resolve().parent
        Config(data_dir=r"F:\BODMAS_8_category_57207_file",
               classes=["backdoor", "downloader", "dropper", "ransomware", "trojan", "virus", "worm", "benign"],
               timestamp_file=r"F:\BODMAS_GW-20261002T152540Z-1-002.1\BODMAS_GW\bodmas_metadata.csv",
               drop_list=str(root / "bodmas" / "dropped_trojan_files.csv"), cache_dir=str(root / "cache"),
               image_cache_dir=str(root / "cache_images"),      # image memory table of ③ ④ (None = off)
               results_dir=str(root / "results_bodmas")).save(a.config)
        print("Written", a.config)
    elif a.cnn_only:
        pipeline.run_cnn(Config.load(a.config))
    else:
        pipeline.run(Config.load(a.config), dedup_only=a.dedup_only)
