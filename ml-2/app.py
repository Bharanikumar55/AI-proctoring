import os
import tempfile
from datetime import datetime
from typing import List, Dict, Any

import librosa
import numpy as np
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from numpy.linalg import norm
from pydantic import BaseModel
from motor.motor_asyncio import AsyncIOMotorClient
from deepface import DeepFace

# -----------------------------
# FastAPI app setup
# -----------------------------
app = FastAPI()

# Allow frontend access (adjust origins in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Constants & Globals
# -----------------------------
# Audio anomaly
SAMPLE_RATE = 16000
N_MFCC = 20
baseline_mfcc_mean = None
baseline_energy = None

# Face recognition
registered_embedding = None
MODEL = "ArcFace"
DETECTOR = "retinaface"
THRESHOLD = 1.12

# MongoDB
MONGO_DETAILS = "mongodb+srv://bharanikumarcbit_db_user:GYiPj4faLGeLTBDO@cluster0.r7rtbqk.mongodb.net/?retryWrites=true&w=majority"
client = AsyncIOMotorClient(MONGO_DETAILS)
db = client.proctoring_system

# -----------------------------
# Pydantic Models
# -----------------------------
class ProctorLog(BaseModel):
    student_id: str
    exam_id: str
    face_count: int
    head_pose: str
    device_detected: bool
    audio_label: str

# -----------------------------
# Root Endpoint
# -----------------------------
@app.get("/")
def home():
    return {"message": "Audio & Face Anomaly API Running"}

# -----------------------------
# Audio Anomaly Endpoints
# -----------------------------
@app.post("/set-baseline/")
async def set_baseline(file: UploadFile = File(...)):
    global baseline_mfcc_mean, baseline_energy

    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(await file.read())
        temp_filename = tmp.name

    audio, sr = librosa.load(temp_filename, sr=SAMPLE_RATE)
    os.remove(temp_filename)

    baseline_mfcc = librosa.feature.mfcc(
        y=audio, sr=SAMPLE_RATE, n_mfcc=N_MFCC
    )
    baseline_mfcc_mean = np.mean(baseline_mfcc.T, axis=0)
    baseline_energy = np.mean(np.abs(audio))

    return {"message": "Baseline recorded successfully"}


@app.post("/monitor-audio/")
async def monitor_audio(file: UploadFile = File(...)):
    global baseline_mfcc_mean, baseline_energy

    if baseline_mfcc_mean is None:
        raise HTTPException(status_code=400, detail="Baseline not set yet")

    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(await file.read())
        temp_filename = tmp.name

    audio, sr = librosa.load(temp_filename, sr=SAMPLE_RATE)
    os.remove(temp_filename)

    current_mfcc = librosa.feature.mfcc(
        y=audio, sr=SAMPLE_RATE, n_mfcc=N_MFCC
    )
    current_mfcc_mean = np.mean(current_mfcc.T, axis=0)
    current_energy = np.mean(np.abs(audio))

    mfcc_diff = np.linalg.norm(current_mfcc_mean - baseline_mfcc_mean)
    energy_ratio = current_energy / (baseline_energy + 1e-8)

    suspicious = mfcc_diff > 50 or energy_ratio > 2

    return {
        "mfcc_difference": float(mfcc_diff),
        "energy_ratio": float(energy_ratio),
        "status": "suspicious" if suspicious else "normal"
    }

# -----------------------------
# Face Recognition Endpoints
# -----------------------------
@app.post("/register")
async def register(file: UploadFile = File(...)):
    global registered_embedding

    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp:
        temp.write(await file.read())
        path = temp.name

    embedding = DeepFace.represent(
        img_path=path,
        model_name=MODEL,
        detector_backend=DETECTOR
    )[0]["embedding"]

    registered_embedding = embedding
    return {"status": "Registration Successful"}


@app.post("/verify")
async def verify(file: UploadFile = File(...)):
    global registered_embedding

    if registered_embedding is None:
        return {"status": "No registered user"}

    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp:
        temp.write(await file.read())
        path = temp.name

    new_embedding = DeepFace.represent(
        img_path=path,
        model_name=MODEL,
        detector_backend=DETECTOR
    )[0]["embedding"]

    reg = np.array(registered_embedding)
    new = np.array(new_embedding)

    reg = reg / norm(reg)
    new = new / norm(new)

    distance = norm(reg - new)

    return {
        "status": "Authorized" if distance < THRESHOLD else "Unauthorized",
        "distance": float(distance)
    }

# -----------------------------
# MongoDB Logging Endpoints
# -----------------------------
@app.post("/log-metadata")
async def log_metadata(data: ProctorLog):
    log_entry = {
        "timestamp": datetime.utcnow(),
        "face_count": data.face_count,
        "head_pose": data.head_pose,
        "device_detected": data.device_detected,
        "audio_label": data.audio_label
    }

    await db.exam_sessions.update_one(
        {"student_id": data.student_id, "exam_id": data.exam_id},
        {
            "$push": {"logs": log_entry},
            "$setOnInsert": {"start_time": datetime.utcnow()}
        },
        upsert=True
    )

    return {"status": "Metadata logged successfully"}


@app.get("/admin/heatmap/{student_id}/{exam_id}")
async def get_heatmap(student_id: str, exam_id: str):
    session = await db.exam_sessions.find_one(
        {"student_id": student_id, "exam_id": exam_id}
    )

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return session["logs"]