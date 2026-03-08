# AI Proctoring System for Low-Bandwidth Environments

## Overview

This project presents an **AI-powered remote proctoring system optimized for low-bandwidth environments**. Traditional online proctoring systems rely heavily on continuous video streaming, which is often impractical in areas with unstable or slow internet connectivity.

To address this challenge, our system adopts a **lightweight monitoring approach** that prioritizes **audio analysis and periodic image snapshots** instead of full video streaming. This significantly reduces bandwidth consumption while still enabling effective exam monitoring.

The system analyzes audio signals and visual cues to detect suspicious activities such as:

* Multiple faces in frame
* Identity verification
* Device usage detection
* Face orientation changes
* Suspicious audio patterns (murmuring or external assistance)

Instead of streaming video continuously, the frontend captures **low-quality images at periodic intervals (every ~5 seconds)** and sends them to the backend for analysis.

This approach allows the system to function efficiently in **low-bandwidth or rural network conditions**.

---

# Key Features

## 1. Audio-First Monitoring

Audio analysis is prioritized because it consumes **much less bandwidth than video**.

The system:

* Establishes a **baseline audio profile** for the student
* Extracts **MFCC (Mel-Frequency Cepstral Coefficients)** features
* Detects anomalies by comparing live audio with the baseline

Possible detections:

* Whispering or murmuring
* Presence of another person speaking
* Unusual background noise
* Sudden energy spikes

---

## 2. Lightweight Visual Monitoring

Instead of continuous video streaming:

* A **single image frame is captured every 5 seconds**
* Images are sent to the backend for analysis
* Reduces network usage drastically

Visual checks include:

* Face detection
* Identity verification
* Multiple face detection
* Head pose monitoring

---

## 3. Face Registration and Verification

The system verifies the candidate's identity during the exam.

Process:

1. Student registers using a face image
2. Face embedding is generated
3. During the exam, new frames are compared against the registered embedding

Technologies used:

* DeepFace
* ArcFace model
* RetinaFace detector

---

## 4. Metadata Logging for Monitoring

The backend stores proctoring data in **MongoDB**.

Each exam session records:

* Timestamp
* Face count
* Head pose status
* Device detection status
* Audio anomaly label

This allows administrators to:

* Review suspicious events
* Generate exam session heatmaps
* Analyze candidate behavior patterns

---

# System Architecture

Frontend (Browser / Client)
│
│ Audio + Snapshot images
│
▼
FastAPI Backend
│
├── Audio Anomaly Detection
├── Face Detection & Verification
├── Head Pose Monitoring
└── Metadata Logging
│
▼
MongoDB Database
│
▼
Admin Dashboard / Review System

---

# Technologies Used

### Backend

* FastAPI
* Python

### Machine Learning / Computer Vision

* DeepFace
* MediaPipe
* OpenCV HaarCascade
* Librosa
* NumPy

### Database

* MongoDB
* Motor (Async MongoDB Driver)

### Audio Processing

* MFCC Feature Extraction
* Energy-based anomaly detection

---

# API Endpoints

## Audio Endpoints

### Set Audio Baseline

Records a reference audio sample from the student.

POST `/set-baseline/`

### Monitor Audio

Detects anomalies by comparing incoming audio with the baseline.

POST `/monitor-audio/`

---

## Face Recognition

### Register Student Face

Registers the student's face embedding.

POST `/register`

### Verify Student Identity

Verifies whether the incoming face matches the registered student.

POST `/verify`

---

## Logging

### Log Proctoring Metadata

Stores exam monitoring data.

POST `/log-metadata`

Example log fields:

* student_id
* exam_id
* face_count
* head_pose
* device_detected
* audio_label

---

## Admin Monitoring

### Retrieve Session Heatmap

GET `/admin/heatmap/{student_id}/{exam_id}`

Returns a timeline of suspicious events detected during the exam session.

---

# Current Limitations

The current implementation is a **prototype built for experimentation and hackathon demonstration**. Some components are intentionally lightweight.

Known limitations:

* Head pose detection currently uses a **simple 2D approach**
* Eye gaze detection is not implemented yet
* HaarCascade face detection may produce false positives
* Audio anomaly detection is based on simple thresholds
* No deep audio classification model yet

---

# Future Improvements

## 1. 3D Head Pose Estimation

Current head pose estimation is based on simple heuristics.

Future improvements:

* MediaPipe Face Mesh
* PnP head pose estimation
* 3D orientation detection

This would allow accurate detection of:

* Looking away from screen
* Turning head frequently
* Suspicious gaze direction

---

## 2. Eye Gaze Tracking

Planned feature.

Goal:
Detect whether the candidate is frequently looking away from the screen.

Possible tools:

* MediaPipe Face Mesh
* OpenCV Eye Landmark Detection

---

## 3. Better Face Detection

Replace HaarCascade with modern detectors such as:

* RetinaFace
* YOLOv8 Face
* MediaPipe Face Detection

---

## 4. Deep Audio Classification

Instead of simple anomaly thresholds, implement:

* CNN audio classifier
* Whisper detection
* Speech activity detection

Possible models:

* YAMNet
* Wav2Vec
* PyTorch audio models

---

## 5. Device Detection

Detect suspicious objects such as:

* Mobile phones
* Secondary screens
* Notes or papers

Possible models:

* YOLOv8 object detection

---

# Running the Project

## Install Dependencies

```
pip install fastapi uvicorn librosa numpy motor deepface opencv-python mediapipe
```

---

## Run Backend

```
uvicorn app:app --reload
```

Server runs at:

```
http://127.0.0.1:8000
```

API documentation available at:

```
http://127.0.0.1:8000/docs
```

---

# Hackathon Context

This project was developed as part of a **hackathon prototype exploring AI-assisted remote proctoring solutions for low-bandwidth environments**.

The main goal was to demonstrate that effective proctoring can be achieved **without relying on continuous video streaming**, making the solution accessible to students in **rural or low-connectivity regions**.

---

# Contributors

* Bharani Kumar
* Nishith
* Dinesh
* Yaswanth

---

# License

This project is intended for **research and educational purposes**.
