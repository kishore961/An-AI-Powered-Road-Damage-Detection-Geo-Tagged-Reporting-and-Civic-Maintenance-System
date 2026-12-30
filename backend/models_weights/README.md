# YOLOv8 Model Weights Directory

Place your trained road-damage YOLOv8 weights file here as:

```
backend/models_weights/road_damage_yolov8.pt
```

> **Important:** Trained `.pt` files are excluded from Git (see root `.gitignore`).
> Do NOT treat a generic COCO model (`yolov8n.pt`) as a road-damage detector — it does not contain pothole/crack classes.
> When `road_damage_yolov8.pt` is missing, the RoadCare AI backend explicitly reports that model weights are unavailable instead of returning fake detections.

Dataset preparation, annotation, training, validation, and testing guides will be added in **Phase 9** under `ai_training/`.
