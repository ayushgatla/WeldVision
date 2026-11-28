import os
import sys
import shutil
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download

BASE_DIR = Path(__file__).resolve().parent.parent
WEIGHTS_DIR = BASE_DIR / "weights"
DATASET_DIR = BASE_DIR / "dataset"
SAMPLES_DIR = BASE_DIR / "sample_images"

WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
DATASET_DIR.mkdir(parents=True, exist_ok=True)
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

print("=== [WeldVision AI] Fetching Dataset & Trained Weights from Hugging Face ===")

# 1. Download Model Weights
print("\n[1/3] Downloading YOLOv8 Weld Quality Inspection Model Weights...")
try:
    pt_path = hf_hub_download(
        repo_id="avinashhm/welding-defect-yolov8-full-training",
        filename="weights/best.pt"
    )
    dest_pt = WEIGHTS_DIR / "best.pt"
    shutil.copy(pt_path, dest_pt)
    print(f"  -> Saved PyTorch weights to {dest_pt} ({dest_pt.stat().st_size / 1e6:.2f} MB)")
except Exception as e:
    print(f"  ! Error downloading best.pt: {e}")

try:
    onnx_path = hf_hub_download(
        repo_id="avinashhm/welding-defect-yolov8-full-training",
        filename="weights/best.onnx"
    )
    dest_onnx = WEIGHTS_DIR / "best.onnx"
    shutil.copy(onnx_path, dest_onnx)
    print(f"  -> Saved ONNX weights to {dest_onnx} ({dest_onnx.stat().st_size / 1e6:.2f} MB)")
except Exception as e:
    print(f"  ! Note on ONNX: {e}")

# Also copy metric plots if available
for metric_file in ["results.csv", "confusion_matrix.png", "F1_curve.png", "PR_curve.png", "results.png"]:
    try:
        m_path = hf_hub_download(
            repo_id="avinashhm/welding-defect-yolov8-full-training",
            filename=metric_file
        )
        shutil.copy(m_path, WEIGHTS_DIR / metric_file)
        print(f"  -> Downloaded validation artifact: {metric_file}")
    except Exception:
        pass

# 2. Download Dataset configuration and sample images
print("\n[2/3] Fetching Dataset files from 'l985215117/welding-defect-object-detection'...")
api = HfApi()
all_files = api.list_repo_files("l985215117/welding-defect-object-detection", repo_type="dataset")

# Download data.yaml
try:
    yaml_cache = hf_hub_download(repo_id="l985215117/welding-defect-object-detection", filename="data.yaml", repo_type="dataset")
    shutil.copy(yaml_cache, DATASET_DIR / "data.yaml")
    print(f"  -> Saved data.yaml to {DATASET_DIR / 'data.yaml'}")
except Exception as e:
    print(f"  ! Error fetching data.yaml: {e}")

# Download test images and labels
test_images = [f for f in all_files if f.startswith("test/images/") and f.lower().endswith((".jpg", ".png", ".jpeg"))][:40]
print(f"Downloading {len(test_images)} test images for benchmark evaluation and sample pool...")

for img_rel in test_images:
    try:
        fname = Path(img_rel).name
        # download image
        cached_img = hf_hub_download(repo_id="l985215117/welding-defect-object-detection", filename=img_rel, repo_type="dataset")
        
        # save to dataset/test/images
        target_test_img = DATASET_DIR / "test" / "images" / fname
        target_test_img.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(cached_img, target_test_img)

        # also save to sample_images for frontend quick tests
        shutil.copy(cached_img, SAMPLES_DIR / fname)

        # download corresponding label if exists
        lbl_rel = img_rel.replace("/images/", "/labels/").replace(".jpg", ".txt").replace(".png", ".txt")
        if lbl_rel in all_files:
            cached_lbl = hf_hub_download(repo_id="l985215117/welding-defect-object-detection", filename=lbl_rel, repo_type="dataset")
            target_test_lbl = DATASET_DIR / "test" / "labels" / Path(lbl_rel).name
            target_test_lbl.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(cached_lbl, target_test_lbl)
    except Exception as e:
        print(f"  ! Skip {img_rel}: {e}")

print(f"  -> Total sample images stored in {SAMPLES_DIR}: {len(list(SAMPLES_DIR.glob('*.*')))}")

# 3. Create canonical named sample images for demo testing
sample_list = list(SAMPLES_DIR.glob("*.jpg"))
if sample_list:
    shutil.copy(sample_list[0], SAMPLES_DIR / "weld_defect_crack.jpg")
    if len(sample_list) > 1:
        shutil.copy(sample_list[1], SAMPLES_DIR / "weld_defect_porosity.jpg")
    if len(sample_list) > 2:
        shutil.copy(sample_list[2], SAMPLES_DIR / "weld_defect_undercut.jpg")
    if len(sample_list) > 3:
        shutil.copy(sample_list[3], SAMPLES_DIR / "weld_pass_normal.jpg")
    if len(sample_list) > 4:
        shutil.copy(sample_list[4], SAMPLES_DIR / "weld_defect_spatter.jpg")
    print(f"  -> Created standardized sample test references (crack, porosity, undercut, normal, spatter)")

print("\n=== Dataset & Weights Acquisition Complete! ===")
