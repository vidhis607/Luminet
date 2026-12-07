# Luminet

**Low Light Enhancement using Zero-DCE, Edge Detection, Depth Estimation, YOLO Object Detection and Collision-Risk Warning**

**Team:** Vidhi Singh, Shamita Dhamankar, Blythe Pinto

---

## Project Description

Luminet is a full-stack web application for improving what can be seen and detected in low-light images. A dark image is brightened with the Zero-DCE deep curve estimation network. The enhanced image is then passed through edge detection, depth estimation and object detection, and the website reports measurable results such as processing speed, brightness, entropy and Near/Medium/Far pixel counts.

A separate section of the website applies the same enhancement to night-time road scenes and adds a proximity-based collision-risk warning for vehicles and pedestrians.

## Features

- Upload a JPG or PNG image (up to 10 MB), or pick an image from the **Dataset** tab.
- Results shown one below the other: original, enhanced, edge map, YOLO detections, depth map and Near/Medium/Far depth levels.
- Pixel counts and percentages for Far, Medium and Near regions.
- Metric cards with units and ideal values, coloured green when the ideal is met.
- **Collision Risk** section for road images, with High risk, Caution and Safe labels and written warnings.
- Loading spinners, file validation and clear error messages. If one stage fails, the other stages still show, and a warning explains what failed.

## Workflow

```mermaid
flowchart LR
    A[Upload image or pick from dataset] --> B[Zero-DCE enhancement]
    B --> C[Canny edge detection]
    B --> D[MiDaS depth estimation]
    B --> E[YOLOv8n object detection]
    C --> F[Results and metrics]
    D --> F
    E --> F
```

1. The user uploads an image or selects one from the Dataset tab in the React frontend.
2. Axios sends the image to the Flask backend (`POST /api/process`).
3. The backend enhances the image with Zero-DCE, then runs edge detection, depth estimation and object detection on the enhanced result.
4. The backend returns the processed images and the metrics, and the frontend displays them.

**Collision section:** the user uploads a road image (`POST /api/collision`). The image is enhanced, YOLO detects vehicles and pedestrians, depth is estimated, and the backend returns the risk image with a list of warnings.

## Technologies Used

| Layer | Technology | Used for |
|---|---|---|
| Frontend | React with Vite | User interface and components |
| Frontend | Tailwind CSS | Styling and responsive layout |
| Frontend | Axios | Communication with the Flask API |
| Backend | Python, Flask | REST API and pipeline orchestration |
| Enhancement | PyTorch, Zero-DCE | Low-light image enhancement |
| Depth | PyTorch, MiDaS (small) | Monocular depth estimation |
| Detection | Ultralytics YOLOv8n | Object detection |
| Image processing | OpenCV, NumPy | Canny edges, colour maps, drawing |
| Metrics | scikit-image | PSNR and SSIM functions (`metrics.py`) |

## How Each Stage Works

**1. Enhancement (Zero-DCE).** A small network of seven convolutional layers (32 channels each) predicts 24 curve-parameter maps. They are applied as eight successive light-enhancement curves to brighten the image without needing paired training data. It runs on CPU.

**2. Edge detection.** Grayscale conversion, Gaussian blur (5 x 5) and Canny edge detection (thresholds 50 and 150).

**3. Depth estimation.** MiDaS small predicts relative depth. Values are scaled to 0 to 1 (2nd to 98th percentile) and smoothed. Pixels below 0.33 are Far, 0.33 to 0.66 are Medium and 0.66 or above are Near. The page shows a smooth depth map and the Near/Medium/Far map with pixel counts.

**4. Object detection.** YOLOv8n (confidence 0.25, input size 640) on the enhanced image.

**5. Collision-risk warning (road section).** For each detected vehicle or pedestrian:

- **Size:** the box height divided by the image height is the main cue for how close the object is.
- **Depth:** the median depth inside the box helps when the box is already reasonably large.
- **Position:** the middle half of the image is treated as the driving path.

An object that is in the path and very close is **High risk**. One that is in the path and close, or a very large object beside the vehicle, is **Caution**. Everything else is **Safe**. The thresholds are tuned by hand and are listed at the top of `backend/collision.py`.

## Metrics

| Metric | Unit | Ideal value shown on the card |
|---|---|---|
| Pipeline speed | FPS | 24 to 30 or more (real-time) |
| Zero-DCE speed | FPS | 24 to 30 or more (real-time) |
| Total time | s | under 0.04 s per frame (real-time) |
| Brightness (original / enhanced) | out of 255 | about 100 to 140 (well exposed) |
| Entropy (original / enhanced) | bits | higher is better; natural images about 6.5 to 7.5 (max 8) |
| Objects detected | count | not applicable |
| Far / Medium / Near pixels | pixels and % | not applicable |

The ideal values are general guidance and not benchmarks from our own experiments. Speeds are measured on CPU, excluding model loading, so they are far below real-time on a laptop. A GPU would be much faster. PSNR and SSIM need a normal-light reference image of the same scene, so they are not shown for uploaded images.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Checks that the backend is running |
| POST | `/api/process` | Runs the full pipeline on an uploaded image |
| GET | `/api/dataset` | Lists the images in the dataset folder |
| GET | `/api/dataset/image/<kind>/<name>` | Returns one dataset image |
| POST | `/api/collision` | Collision-risk warning for a road image |

## Project Structure

```
Luminet/
├── .gitignore
├── README.md
└── Low_light_enhancement_and_ObjectDetection-main/
    ├── backend/
    │   ├── app.py            Flask routes for the main pipeline
    │   ├── pipeline.py       Zero-DCE, edges, depth, YOLO
    │   ├── metrics.py        Brightness, entropy, PSNR and SSIM functions
    │   ├── collision.py      Collision-risk warning
    │   ├── dataset.py        Dataset browsing routes
    │   ├── requirements.txt
    │   ├── models/           zero_dce.pth goes here
    │   └── dataset/          low/ and high/ image folders
    ├── frontend/
    │   └── src/
    │       ├── App.jsx
    │       └── components/   UploadBox, ResultPanel, MetricCard,
    │                         DepthSection, DatasetPicker, CollisionPage
    └── (original prototype files from the base project, kept for reference)
```

## Installation and Running

**Requirements:** Python 3.10 or newer (tested with 3.12) and Node.js 20 or newer.

### 1. Backend

```bash
cd Low_light_enhancement_and_ObjectDetection-main/backend
python -m pip install -r requirements.txt
```

`requirements.txt` contains: `flask`, `numpy`, `opencv-python`, `pillow`, `scikit-image`, `torch`, `torchvision`, `timm`, `ultralytics`.

Download the pretrained Zero-DCE weights `Epoch99.pth` from the official repository (`Zero-DCE_code/snapshots` folder at github.com/Li-Chongyi/Zero-DCE), put it in `backend/models/` and rename it to `zero_dce.pth`.

Start the backend:

```bash
python app.py
```

It runs on http://127.0.0.1:5000. On the first run, MiDaS (through `torch.hub`) and `yolov8n.pt` download automatically, so an internet connection is needed once.

### 2. Frontend

Open a second terminal:

```bash
cd Low_light_enhancement_and_ObjectDetection-main/frontend
npm install
npm run dev
```

Open http://localhost:5173 in the browser. Keep both terminals running.

### 3. Dataset tab (optional)

Copy paired images into `backend/dataset/low` (dark images) and `backend/dataset/high` (normal-light images) with identical filenames. We used the 15 test pairs (`eval15`) of the LoL dataset.

## Datasets

- **LoL (Low-Light) dataset:** 500 pairs of low-light and normal-light images, used for testing the Dataset tab.
- **BDD100K night-time subset** (Roboflow Universe) and **ExDark:** night-time road and street images used to test the collision section.

## Limitations

- Processing runs on CPU, so one image takes several seconds, and the first request after starting the server is slower because the models load.
- Depth is relative and is scaled per image. It is not a distance in metres.
- The collision warning is an experimental proximity indicator based on object size, depth and position. It works on single images, so it has no tracking, relative velocity or time-to-collision, and it is not a validated safety system.

## Team

- Vidhi Singh
- Shamita Dhamankar
- Blythe Pinto

## Acknowledgements and References

- **Base project:** the original low-light enhancement and object detection prototype (Zero-DCE model code, YOLOv3 pipeline, Jupyter notebook and Streamlit app) is by Sai Kaushik Soma and Venkata Harsha Vardhan Gangala, ECE 285, UC San Diego, Spring 2023 (github.com/somakaushik98/Low_light_enhancement_and_ObjectDetection). Luminet extends it with a React and Flask web application, edge detection, depth estimation, YOLOv8 and a collision-risk warning.
- **Zero-DCE:** Guo et al., "Zero-Reference Deep Curve Estimation for Low-Light Image Enhancement", CVPR 2020 (github.com/Li-Chongyi/Zero-DCE).
- **MiDaS:** Ranftl et al., monocular depth estimation (github.com/isl-org/MiDaS).
- **YOLOv8:** Ultralytics (github.com/ultralytics/ultralytics).
- **LoL dataset:** Wei et al., "Deep Retinex Decomposition for Low-Light Enhancement", BMVC 2018.
- **ExDark:** Loh and Chan, "Getting to know low-light images with the Exclusively Dark dataset".
- **BDD100K:** Yu et al., a large-scale diverse driving video database.





