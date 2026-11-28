# Train Plate Detector (Google Colab)

```python
!pip install ultralytics
from ultralytics import YOLO

# data.yaml should point to train/val/test images and have class: number_plate
model = YOLO('yolov8n.pt')
results = model.train(data='/content/dataset/data.yaml', epochs=50, imgsz=640, batch=16, device=0)
metrics = model.val(data='/content/dataset/data.yaml')
print(metrics.box.map50, metrics.box.map)
```

After training, download `runs/detect/train/weights/best.pt` and place it as:

`models/trained_weights/plate_best.pt`

## Notes
- Use only datasets you are permitted to use.
- Keep train/val/test splits vehicle-disjoint to prevent leakage.
- Report real metrics only.
