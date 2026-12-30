# RoadCare AI – YOLOv8 Training, Validation & Testing Guide

This guide explains how to prepare a real road-damage dataset, annotate images, train a YOLOv8 model, validate/test it properly, and deploy the weights into the RoadCare AI backend.

> **Critical Integrity Rule:** Do NOT copy a generic COCO model (`yolov8n.pt`) as `road_damage_yolov8.pt`. Generic COCO models only know cars/people/animals — they cannot detect potholes or cracks.

---

## 1. Recommended Public Datasets

Choose one (or combine carefully with consistent class labels):

- **RDD2022 (Road Damage Dataset 2022)** — multi-country street images with YOLO/VOC labels:
  - `D00` → longitudinal crack
  - `D10` → transverse crack
  - `D20` → alligator crack
  - `D40` → pothole
  - `D43` / `D44` → crosswalk/line blur or surface defect
- **Roboflow Universe Pothole / Road Crack Datasets** — export directly in **YOLOv8 format** (`images/`, `labels/`, `data.yaml`).
- **Local City Dataset (Best Accuracy)** — capture your own daylight & cloudy road images from safe sidewalks representing local asphalt, lighting, and markings.

---

## 2. Dataset Preparation & Splitting

Organize your dataset under `ai_training/datasets/road_damage/` (excluded from Git via `.gitignore`):

```text
ai_training/datasets/road_damage/
├── data.yaml
├── train/
│   ├── images/
│   └── labels/
├── val/
│   ├── images/
│   └── labels/
└── test/
    ├── images/
    └── labels/
```

**Recommended split:** `70% train / 20% validation / 10% held-out test`.
- Keep images from the **same road segment** inside the same split to prevent data leakage!
- Remove blurry, corrupted, duplicate, or privacy-sensitive frames (blur faces/license plates when publishing datasets).

Example `data.yaml`:
```yaml
path: ./ai_training/datasets/road_damage
train: train/images
val: val/images
test: test/images

nc: 5
names:
  0: pothole
  1: longitudinal_crack
  2: transverse_crack
  3: alligator_crack
  4: surface_defect
```

---

## 3. Annotation Format (YOLO Bounding Boxes)

Recommended free annotation tools: **LabelImg**, **CVAT**, or **Roboflow**.

Each image `photo_001.jpg` has a matching text file `photo_001.txt` containing one defect per line:

```text
<class_id> <x_center> <y_center> <width> <height>
```
All coordinates are normalized between `0.0` and `1.0`.
Example:
```text
0 0.512 0.648 0.240 0.185
```
**Annotation tips:**
- Draw tight boxes around the visible damaged edges.
- Label small and partially shadowed defects consistently.
- Review 10% of annotations manually for label noise before training.

---

## 4. Training YOLOv8 (Beginner-Friendly)

Install training dependencies in a GPU environment (Google Colab GPU or local CUDA PC is strongly recommended — CPU training is slow):

```bash
pip install ultralytics torch torchvision
```

Train starting from pretrained YOLOv8 transfer-learning weights:

```bash
yolo detect train \
  model=yolov8s.pt \
  data=ai_training/datasets/road_damage/data.yaml \
  epochs=60 \
  imgsz=640 \
  batch=16 \
  patience=15 \
  project=ai_training/runs \
  name=road_damage_v1
```

Training outputs appear in `ai_training/runs/road_damage_v1/`:
- `weights/best.pt` — best checkpoint on validation mAP
- `results.png` — loss and mAP curves
- `confusion_matrix.png` — per-class mistakes

---

## 5. Validation & Testing

Evaluate **validation** during tuning, and run the **held-out test set** ONLY once at the end:

```bash
# Validation
yolo detect val \
  model=ai_training/runs/road_damage_v1/weights/best.pt \
  data=ai_training/datasets/road_damage/data.yaml \
  split=val

# Final unbiased test
yolo detect val \
  model=ai_training/runs/road_damage_v1/weights/best.pt \
  data=ai_training/datasets/road_damage/data.yaml \
  split=test
```

Track these metrics (do NOT rely on accuracy alone):
- **Precision** — fewer false alarms (e.g., shadows/manholes mistaken for potholes).
- **Recall** — fewer missed dangerous potholes.
- **mAP@50** and **mAP@50-95** — localization + classification quality across IoU thresholds.
- **Per-class breakdown** — inspect potholes vs. thin cracks separately.

---

## 6. Deploying Weights into RoadCare AI Backend

1. Install inference dependencies in `backend/.venv`:
   ```powershell
   & "backend\.venv\Scripts\python.exe" -m pip install ultralytics torch
   ```
2. Copy your trained `best.pt` to:
   ```text
   backend/models_weights/road_damage_yolov8.pt
   ```
3. Restart FastAPI (`uvicorn`). Calling `GET /api/v1/ai/status` will automatically switch from `missing_weights` to `ready`!

---

## 7. Physical Severity Assessment (Separate from Confidence!)

RoadCare AI **strictly separates** detection confidence (`confidence_score` from YOLOv8) from physical damage severity (`bbox_area_class_weighted_v1` in `backend/app/ai/severity.py`):

```text
box_area_ratio = (bbox_width * bbox_height) / (image_width * image_height)
area_component = min(box_area_ratio / 0.15, 1.0) * 100
severity_score = min(area_component * class_risk_weight, 100)
```

| Severity Level | Score Range |
|----------------|-------------|
| `low`          | `< 20.0`    |
| `medium`       | `20.0 – 44.99` |
| `high`         | `45.0 – 74.99` |
| `critical`     | `>= 75.0`   |

> **Known limitation:** A single 2D photo cannot measure pothole **depth** or camera distance. Always treat this score as a preliminary screening aid pending human municipal inspection.
