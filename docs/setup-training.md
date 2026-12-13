# Fresh installation — recreate trained models
This reproduces the original fine-tuning workflow starting from publicly distributed base weights, not random initialization. The original checkpoint bytes and MLflow database are excluded from Git. The original trained weights are now available in [release v0.7.0](https://github.com/yousfino/intelligent-video-analytics/releases/tag/v0.7.0); follow [pretrained setup](setup-pretrained.md) to use those exact weights without retraining. This guide reproduces the fine-tuning workflow but not identical checkpoint bytes.

## 1. Fresh clone and CUDA training environment

From a completely empty development directory, clone first:

```powershell
git clone https://github.com/yousfino/intelligent-video-analytics.git
cd intelligent-video-analytics
```

Install Python 3.11 and NVIDIA drivers before running the following commands. A CUDA-capable GPU is required to execute the original fine-tuning scripts.

### Python environment
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install torch==2.14.1 torchvision==0.29.1 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu126
python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu126
$env:PYTHONPATH = "src"
python -c "import torch; print(torch.__version__, torch.cuda.is_available()); assert torch.cuda.is_available()"
```
The requirements file is the historical Windows environment snapshot; availability of all pinned packages must be verified. Do not silently substitute versions. Training requires CUDA. Stop competing GPU workloads.

## 2. Download and prepare Penn-Fudan
```powershell
New-Item -ItemType Directory -Force data/raw | Out-Null
Invoke-WebRequest "https://www.cis.upenn.edu/~jshi/ped_html/PennFudanPed.zip" -OutFile data/raw/PennFudanPed.zip
Expand-Archive data/raw/PennFudanPed.zip -DestinationPath data/raw
python scripts/prepare_penn_fudan.py --raw data/raw/PennFudanPed --output data/processed/penn_fudan --seed 42
python scripts/validate_dataset.py
```
Verify PNGImages and PedMasks exist under data/raw/PennFudanPed. The converter derives bounding boxes from instance masks and writes matching YOLO and COCO splits. Expect 118/25/27 images for the original 170-image dataset (verify the printed manifest). No test images should be used for training.

## 3. Fine-tune one or both models
```powershell
python -m video_analytics.training.train_yolo --dataset data/processed/penn_fudan/yolo/data.yaml --epochs 20 --batch 4 --imgsz 640
python -m video_analytics.training.train_rf_detr --dataset data/processed/penn_fudan/coco --epochs 10 --batch 1 --grad-accum 4
```
Run sequentially. Base weights download on first use. Verify best.pt and checkpoint_best_total.pth at the paths in [pretrained setup](setup-pretrained.md). The YOLO script prints test.pt due to a historical logging mistake; the deployment expects best.pt, not test.pt. If GPU memory is exhausted, reduce batch size and record the changed experiment. Do not assume identical metrics.

## 4. Evaluate and benchmark
```powershell
python scripts/evaluate_yolo.py --weights outputs/training/yolo-penn-fudan/weights/best.pt --data data/processed/penn_fudan/yolo/data.yaml
python scripts/evaluate_rfdetr.py --weights outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth --dataset data/processed/penn_fudan/coco
python scripts/benchmark_models.py --model yolo --weights outputs/training/yolo-penn-fudan/weights/best.pt --images data/processed/penn_fudan/yolo/test/images --warmup 20 --iterations 100
python scripts/benchmark_models.py --model rfdetr --weights outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth --images data/processed/penn_fudan/coco/test --warmup 20 --iterations 100
python scripts/log_benchmarks_mlflow.py
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
```
Open localhost:5000; stop MLflow with Ctrl+C. See [historical results](model-evaluation.md). If training only one model, run only its evaluation/benchmark and skip combined logging until both results exist.

## 5. Run the application with your **newly trained** checkpoint

The bootstrap must skip the released-model checksum comparison because newly trained weights will have a different SHA-256 hash. It still builds the containers, generates a startup MP4, creates/migrates PostgreSQL and launches the UI.

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap.ps1 -Model rfdetr -UseLocalWeights
```

For your newly trained YOLO model, use `-Model yolo -UseLocalWeights` (or add `-Cpu` for CPU mode). Confirm the expected checkpoint file exists first. Refer to [deployment](deployment.md) for testing and maintenance.
