"""Records and replays the output of one notebook cell (printed text, tables, figures, grayscale images) — for the ① → ⑥ cells.

In the notebook:  dg.record.register()  then every cell starts with  %%step <name>
  • RUN_STAGE_1 = True : the cell runs normally (its output still appears immediately) and every output is copied to
    <results_dir>/notebook_outputs/<name>.json.
  • RUN_STAGE_1 = False: the cell is NOT run again (the grayscale images already exist); the saved output of that cell is replayed. So a Colab
    run that starts at ⑦ still shows every figure, table and grayscale image of ① → ⑥.
"""
import base64
import datetime
import json
import os
import pathlib
import platform
import sys

FOLDER = "notebook_outputs"
LEGACY_STEP_NAMES = {"s5_split": "s6_split", "s6_balance": "s5_balance", "s6_augment": "s7_1_augment", "s6_save_images": "s7_1_save_images"}   # %%step names before 2026-11-24 (old numbering ⑤ balance / ⑥ split / 7.1 augment)


class _Tee:
    """Replaces sys.stdout / sys.stderr while the cell runs: text is still printed as usual and copied at the same time."""

    def __init__(self, stream, name, copy):
        self._stream, self._name, self._copy = stream, name, copy

    def write(self, s):
        if s:
            self._copy(self._name, s)
        return self._stream.write(s)

    def flush(self):
        return self._stream.flush()

    def __getattr__(self, k):
        return getattr(self._stream, k)


def _json_data(data):
    """Images (bytes) -> base64 strings, the way nbformat stores image/png."""
    return {k: base64.b64encode(v).decode("ascii") if isinstance(v, (bytes, bytearray)) else v for k, v in (data or {}).items()}


def environment():
    return "Google Colab" if "google.colab" in sys.modules else f"local machine ({platform.system()})"


def run_and_record(ip, cell, path):
    """Runs the code of `cell` in the shell `ip`; the output appears normally and is written to the JSON file `path` (only when the cell succeeds)."""
    outputs = []

    def copy_text(name, s):
        if outputs and outputs[-1]["output_type"] == "stream" and outputs[-1]["name"] == name:
            outputs[-1]["text"] += s
        else:
            outputs.append({"output_type": "stream", "name": name, "text": s})

    def copy_display(data, metadata):
        outputs.append({"output_type": "display_data", "data": _json_data(data), "metadata": metadata or {}})

    pub, dh = ip.display_pub, ip.displayhook
    orig_pub, orig_dh = pub.publish, getattr(dh, "write_format_data", None)

    def publish(data=None, metadata=None, *a, **kw):           # display(...), plt.show(): tables, figures, images
        if not kw.get("update"):
            copy_display(data, metadata)
        return orig_pub(data, metadata, *a, **kw)

    def write_format_data(format_dict, md_dict=None):          # value of the last expression of the cell
        copy_display(format_dict, md_dict)
        return orig_dh(format_dict, md_dict)

    out, err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = _Tee(out, "stdout", copy_text), _Tee(err, "stderr", copy_text)
    pub.publish = publish
    if orig_dh is not None:
        dh.write_format_data = write_format_data
    try:
        result = ip.run_cell(cell)
    finally:
        sys.stdout, sys.stderr = out, err
        pub.publish = orig_pub
        if orig_dh is not None:
            dh.write_format_data = orig_dh
    if result.success:
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"time": datetime.datetime.now().isoformat(timespec="seconds"), "environment": environment(),
                                   "outputs": outputs}, ensure_ascii=False, default=str), encoding="utf-8")
        os.replace(tmp, path)
    result.raise_error()


def replay(ip, path):
    """Replays, in order, every output recorded in the JSON file `path`."""
    path = pathlib.Path(path)
    if not path.exists():
        print(f"⏭ This cell is not re-run (RUN_STAGE_1 = False) and there is no saved output ({path}) to replay.")
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    print(f"↻ This cell is not re-run (RUN_STAGE_1 = False: the existing grayscale images are used). Below is the output saved when it ran at "
          f"{d['time']} on {d['environment']}:")
    for r in d["outputs"]:
        if r["output_type"] == "stream":
            stream = sys.stderr if r["name"] == "stderr" else sys.stdout
            stream.write(r["text"])
            stream.flush()
        else:
            sys.stdout.flush()
            sys.stderr.flush()
            ip.display_pub.publish(data=r["data"], metadata=r.get("metadata") or {})


def register(ip=None, run_flag="RUN_STAGE_1", config_var="CFG"):
    """Registers the cell magic %%step <name>: run + record when the variable `run_flag` is true, replay the saved output when it is false.
    File: <CFG.results_dir>/notebook_outputs/<name>.json (CFG is read when the cell runs)."""
    if ip is None:
        from IPython import get_ipython
        ip = get_ipython()

    def step(line, cell):
        name = line.strip()
        if not name:
            raise ValueError("Usage: %%step <step name>, e.g. %%step s2_dedup")
        ns = ip.user_ns
        path = pathlib.Path(ns[config_var].results_dir) / FOLDER / f"{name}.json"
        if ns.get(run_flag):
            run_and_record(ip, cell, path)
        else:
            if not path.exists() and name in LEGACY_STEP_NAMES:    # output recorded by a run before the step renumbering of 2026-11-24
                path = path.with_name(f"{LEGACY_STEP_NAMES[name]}.json")
            replay(ip, path)

    ip.register_magic_function(step, magic_kind="cell", magic_name="step")
