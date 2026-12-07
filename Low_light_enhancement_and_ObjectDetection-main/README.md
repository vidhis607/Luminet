# Luminet

**Low Light Enhancement using Zero-DCE, Edge Detection, Depth Estimation, YOLO Object Detection and Collision-Risk Warning**

**Team:** Vidhi Singh, Shamita Dhamankar, Blythe Pinto

---

## Project Description

Luminet is a full-stack web application for improving what can be seen and detected in low-light images. A dark image is brightened with the Zero-DCE deep curve estimation network. The enhanced image is then passed through edge detection, depth estimation and object detection, and the website reports measurable results such as processing speed, brightness, entropy and Near/Medium/Far pixel counts.

A separate section of the website applies the same enhancement to night-time road scenes and adds a proximity-based collision-risk warning for vehicles and pedestrians.

## Datasets

Luminet was developed and tested on two datasets that cover the two parts of the project: paired low-light photographs for the enhancement pipeline, and night-time driving scenes for the collision-risk warning.

```mermaid
flowchart LR
    A["LoL dataset<br/>500 low-light / normal-light pairs"] --> B["Enhancement testing<br/>Dataset tab: 15 test pairs"]
    C["BDD100K night-time subset<br/>3,077 annotated images"] --> D["Collision-risk testing<br/>night-time road scenes"]
    B --> E["Luminet pipeline"]
    D --> E
```

| | LoL (Low-Light) dataset | BDD100K night-time subset |
|---|---|---|
| **What it is** | A benchmark of real low-light photographs, each with a matching normal-light photograph of the same scene | The night-time part of BDD100K, a large driving dataset recorded from moving vehicles in diverse conditions |
| **Size** | 500 image pairs (485 for training, 15 for testing) | 3,077 images with object-detection annotations |
| **Image type** | Low-light and normal-light photographs of the same scene, captured with different exposure settings | Forward-facing driving frames at night: street lights, headlights, vehicles and pedestrians |
| **Used in Luminet for** | Testing the Zero-DCE enhancement on paired low-light images through the Dataset tab (the 15 test pairs) | Testing detection, depth and the collision-risk warning on realistic night-time road scenes |
| **Why we chose it** | Its paired images show clearly how much an image improves after enhancement | It matches the intended use: night-time driving, where visibility and detection matter most |
| **Reference** | Wei et al., "Deep Retinex Decomposition for Low-Light Enhancement", BMVC 2018 | Yu et al., "BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning", CVPR 2020. Night-time subset from Roboflow Universe, public domain |

## Features

- Upload a JPG or PNG image (up to 10 MB), or pick an image from the **Dataset** tab.
- Results shown one below the other: original, enhanced, edge map, YOLO detections, depth map and Near/Medium/Far depth levels.
- Pixel counts and percentages for Far, Medium and Near regions.
- Metric cards with units and ideal values, coloured green when the ideal is met.
- **Collision Risk** section for road images, with High risk, Caution and Safe labels and written warnings.
- Loading spinners, file validation and clear error messages. If one stage fails, the other stages still show, and a warning explains what failed.

## System Architecture

```mermaid
flowchart LR
    subgraph FE["Frontend: React + Vite + Tailwind CSS"]
        U["Upload image<br/>or pick from dataset"]
        R["Results page<br/>images + metric cards"]
    end
    subgraph BE["Backend: Flask REST API"]
        P["Processing pipeline<br/>PyTorch + OpenCV + YOLOv8"]
    end
    U -- "Axios POST request" --> P
    P -- "JSON: images + metrics" --> R
```

## Processing Pipeline

```mermaid
flowchart TD
    IN["Low-light input image"] --> N

    subgraph ZD["Stage 1: Zero-DCE enhancement"]
        direction TB
        N["DCE-Net<br/>7 convolution layers, 32 channels, ReLU<br/>symmetric skip connections, Tanh output"]
        M["24 curve parameter maps<br/>8 iterations x 3 colour channels"]
        C["Iterative light-enhancement curves<br/>LE(x) = x + A(x² - x), applied 8 times"]
        N --> M --> C
    end

    C --> EN["Enhanced image"]

    EN --> E1
    EN --> D1
    EN --> Y1

    subgraph ED["Stage 2: Edge detection"]
        direction TB
        E1["Grayscale"] --> E2["Gaussian blur 5x5"] --> E3["Canny edge map"]
    end

    subgraph DP["Stage 3: Depth estimation"]
        direction TB
        D1["MiDaS small<br/>relative depth"] --> D2["Normalise to 0 - 1"] --> D3["Far / Medium / Near<br/>pixel classes"]
    end

    subgraph OD["Stage 4: Object detection"]
        direction TB
        Y1["YOLOv8n<br/>confidence 0.25"] --> Y2["Bounding boxes + class labels"]
    end

    E3 --> OUT
    D3 --> OUT
    Y2 --> OUT
    OUT["Results: processed images + metrics<br/>speed, brightness, entropy, pixel counts, objects"]
```

## Collision-Risk Model

```mermaid
flowchart LR
    A["Road image"] --> B["Zero-DCE<br/>enhancement"]
    B --> C["YOLOv8n<br/>vehicles and pedestrians"]
    B --> D["MiDaS<br/>relative depth"]
    C --> E["For each detected object"]
    D --> E
    E --> F["Size<br/>box height / image height"]
    E --> G["Depth<br/>median inside the box"]
    E --> H["Position<br/>inside the central driving path?"]
    F --> I{"Risk decision"}
    G --> I
    H --> I
    I -- "in path and very close" --> J["HIGH RISK"]
    I -- "in path and close,<br/>or very large beside the vehicle" --> K["CAUTION"]
    I -- "otherwise" --> L["SAFE"]

    classDef high fill:#fecaca,stroke:#dc2626,color:#111
    classDef caution fill:#fed7aa,stroke:#ea580c,color:#111
    classDef safe fill:#bbf7d0,stroke:#16a34a,color:#111
    class J high
    class K caution
    class L safe
```

## Technologies Used

| Layer | Technology | Used for |
|---|---|---|
| Frontend | React with Vite | User interface and reusable components |
| Frontend | Tailwind CSS | Styling and responsive layout |
| Frontend | Axios | Communication with the Flask API |
| Backend | Python, Flask | REST API and pipeline orchestration |
| Enhancement | PyTorch, Zero-DCE | Low-light image enhancement |
| Depth | PyTorch, MiDaS (small) | Monocular depth estimation |
| Detection | Ultralytics YOLOv8n | Object detection |
| Image processing | OpenCV, NumPy | Edge detection, colour maps, drawing |
| Metrics | scikit-image | Image-quality metrics (PSNR and SSIM) |

## How Each Stage Works

**1. Enhancement (Zero-DCE).** A small network of seven convolutional layers (32 channels each, ReLU) with symmetric skip connections predicts 24 curve-parameter maps through a final Tanh layer. They are applied as eight successive light-enhancement curves, one per iteration with three maps for the three colour channels, which brightens the image without needing paired training data. It runs on CPU.

**2. Edge detection.** Grayscale conversion, Gaussian blur (5 x 5) and Canny edge detection (thresholds 50 and 150).

**3. Depth estimation.** MiDaS small predicts relative depth. Values are scaled to 0 to 1 (2nd to 98th percentile) and smoothed. Pixels below 0.33 are Far, 0.33 to 0.66 are Medium and 0.66 or above are Near. The page shows a smooth depth map and the Near/Medium/Far map with pixel counts.

**4. Object detection.** YOLOv8n (confidence 0.25, input size 640) on the enhanced image.

**5. Collision-risk warning.** For each detected vehicle or pedestrian:

- **Size:** the box height divided by the image height is the main cue for how close the object is.
- **Depth:** the median depth inside the box helps when the box is already reasonably large.
- **Position:** the middle half of the image is treated as the driving path.

An object that is in the path and very close is **High risk**. One that is in the path and close, or a very large object beside the vehicle, is **Caution**. Everything else is **Safe**. The thresholds are tuned by hand.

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

The ideal values are general guidance and not benchmarks from our own experiments. Speeds are measured on CPU, excluding model loading, so they are far below real-time on a laptop. A GPU would be much faster.

## Limitations

- Processing runs on CPU, so one image takes several seconds, and the first request after starting the server is slower because the models load.
- Depth is relative and is scaled per image. It is not a distance in metres.
- The collision warning is an experimental proximity indicator based on object size, depth and position. It works on single images, so it has no tracking, relative velocity or time-to-collision, and it is not a validated safety system.
- The thresholds were tuned by hand on a small number of sample images.

## Team

- Vidhi Singh
- Shamita Dhamankar
- Blythe Pinto

## References

- **Zero-DCE:** Guo et al., "Zero-Reference Deep Curve Estimation for Low-Light Image Enhancement", CVPR 2020.
- **MiDaS:** Ranftl et al., "Towards Robust Monocular Depth Estimation: Mixing Datasets for Zero-Shot Cross-Dataset Transfer", TPAMI 2022.
- **YOLOv8:** Ultralytics (github.com/ultralytics/ultralytics).
- **LoL dataset:** Wei et al., "Deep Retinex Decomposition for Low-Light Enhancement", BMVC 2018.
- **BDD100K:** Yu et al., "BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning", CVPR 2020.
