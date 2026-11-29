"""Download the five raw datasets into data/raw/ (git-ignored). Python only: no bash, git or curl needed.

    python -I scripts/pipeline/fetch_all.py            # then: python -I scripts/pipeline/build_data.py data/raw public/data

Same sources as fetch_all.sh (kept for macOS/Linux users):
  1. carbonfact/  Carbonfact open LCA database, GitHub archive of the main branch
  2. norway/      Norway post-consumer garments, the 5 MB data table only (not the 80 GB of images)
  3. sweden/      Swedish second-hand sorting labels, read out of the 27 GB zip by range requests (fetch_sweden_labels.py)
  4. eurostat/    env_wasgen, textile wastes (W076), SDMX-CSV
  5. kaggle/      The Fast Fashion Industry Dataset 2000-2023 (public download endpoint)
Each download is skipped when its file is already there; pass --force to fetch everything again.
"""
import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

try:  # use the OS certificate store (Windows Python often can't verify GitHub/Zenodo otherwise): pip install truststore
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw")
FORCE = "--force" in sys.argv
UA = {"User-Agent": "csc316-pipeline"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        return r.read()


def save(path, url):
    if os.path.exists(path) and not FORCE:
        print("  have", os.path.relpath(path, ROOT))
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    with open(path, "wb") as f:
        f.write(data)
    print(f"  got  {os.path.relpath(path, ROOT)} ({len(data) / 1e6:.1f} MB)")


print("1. Carbonfact (pinned to release v.1.1.0)")
# Pinned: after v1.1.0, Carbonfact took the spinning, knitting and textile-assembly impact scores offline for correction
# (CHANGELOG "Unreleased"). The site uses the v1.1.0 values and says so; re-check when the corrected release is out.
CF_TAG = "v.1.1.0"
cf = os.path.join(RAW, "carbonfact")
if not os.path.exists(os.path.join(cf, "datasets", "spinning", "impact-scores.csv")) or FORCE:
    shutil.rmtree(cf, ignore_errors=True)
    z = zipfile.ZipFile(io.BytesIO(get(f"https://github.com/carbonfact/lca-database-footwear-apparel/archive/refs/tags/{CF_TAG}.zip")))
    top = z.namelist()[0].split("/")[0]
    for name in z.namelist():
        if name.endswith("/"):
            continue
        dest = os.path.join(cf, os.path.relpath(name, top))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(z.read(name))
    print(f"  got  data/raw/carbonfact/ ({CF_TAG})")
else:
    print("  have data/raw/carbonfact/")

print("2. Norway")
save(os.path.join(RAW, "norway", "NPCGA_datatable_1.1.csv"), "https://zenodo.org/api/records/20440761/files/NPCGA_datatable_1.1.csv/content")
save(os.path.join(RAW, "norway", "README_for_datatable.pdf"), "https://zenodo.org/api/records/20440761/files/README_for_datatable.pdf/content")

print("3. Sweden (range requests, a few minutes)")
if not os.path.exists(os.path.join(RAW, "sweden", "zenodo_labels.csv")) or FORCE:
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(__file__), "fetch_sweden_labels.py"), os.path.join(RAW, "sweden")], check=True)
else:
    print("  have data/raw/sweden/zenodo_labels.csv")

print("4. Eurostat")
save(os.path.join(RAW, "eurostat", "env_wasgen_textiles.csv"),
     "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/env_wasgen/A.T+KG_HAB.HAZ_NHAZ..W076./?format=SDMX-CSV&compressed=false")

print("5. Kaggle")
kz = os.path.join(RAW, "kaggle", "ff.zip")
save(kz, "https://www.kaggle.com/api/v1/datasets/download/harshinigande/the-fast-fashion-industry-dataset-2000-2023")
zipfile.ZipFile(kz).extractall(os.path.join(RAW, "kaggle"))
print("raw data ready in data/raw/")
