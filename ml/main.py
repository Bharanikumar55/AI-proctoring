from fastapi import FastAPI, UploadFile, File
import cv2
import numpy as np

from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load Haar Cascade once
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)


@app.post("/detect-faces")
async def detect_faces(file: UploadFile = File(...)):

    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return {"status": "Invalid image"}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    detected_faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.05,
        minNeighbors=6,
        minSize=(50, 50)
    )

    faces = []
    img_height, img_width = gray.shape

    for (x, y, w, h) in detected_faces:
        center_x = x + w // 2

        if w > 90 and h > 90:
            if img_width * 0.25 < center_x < img_width * 0.75:
                faces.append((x, y, w, h))

    face_count = len(faces)

    if face_count == 0:
        return {"face_count": 0, "status": "No face detected"}

    if face_count == 1:
        return {"face_count": 1, "status": "Single face detected"}

    return {"face_count": face_count, "status": "Multiple faces detected"}





# laptop and mobile detection
from ultralytics import YOLO
model = YOLO("yolov8n.pt")

@app.post("/detect-device")
async def detect_device(file: UploadFile = File(...)):
    
    # Read image file
    contents = await file.read()
    
    # Convert to numpy array
    nparr = np.frombuffer(contents, np.uint8)
    
    # Decode image
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return {"status": "Invalid image"}

    # Detect devices
    results = model.predict(img, imgsz=320, conf=0.4, verbose=False)
    for r in results:
        for box in r.boxes:
            cls=int(box.cls[0])
            label=model.names[cls]
            confidence=float(box.conf[0])
            if label=="laptop" or label=="cell phone":
                return {
                    "device_count": 1,
                    "status": "Device detected"
                }
    return {
        "device_count": 0,
        "status": "No device detected"
    }



import mediapipe as mp


mp_face_mesh = mp.solutions.face_mesh


@app.post('/detect-head-pose')
async def detect_head_pose(file: UploadFile = File(...)):

    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return {"status": "Invalid image"}

    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Create FaceMesh inside route (important)
    with mp_face_mesh.FaceMesh(
        static_image_mode=True, 
        max_num_faces=1, 
        refine_landmarks=True, 
        min_detection_confidence=0.5
    ) as face_mesh:
        results = face_mesh.process(img_rgb)

    if not results.multi_face_landmarks:
        return {"status": "No face detected"}

    face_landmarks = results.multi_face_landmarks[0]

    h, w, _ = img.shape

    landmarks = [
        face_landmarks.landmark[1],    
        face_landmarks.landmark[152],  
        face_landmarks.landmark[33],   
        face_landmarks.landmark[263],  
    ]

    points = []
    for lm in landmarks:
        x = int(lm.x * w)
        y = int(lm.y * h)
        points.append((x, y))

    left_eye_x = points[2][0]
    right_eye_x = points[3][0]

    face_center = (left_eye_x + right_eye_x) // 2
    frame_center = w // 2
    if face_center < frame_center - 40:
        return {"status": "Looking Left"}
    elif face_center > frame_center + 40:
        return {"status": "Looking Right"}
    else:
        return {"status": "Facing Forward"}

import librosa
import numpy as np
import joblib
import tempfile
import os


# Load trained model and scaler
trigger = joblib.load("trigger_model (2).pkl")
scaler = joblib.load("scaler (3).pkl")

SAMPLE_RATE = 16000

@app.post("/predict-audio")
async def predict_audio(file: UploadFile = File(...)):

    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(await file.read())
        temp_filename = tmp.name

    try:
        # Load audio
        audio, sr = librosa.load(temp_filename, sr=SAMPLE_RATE)

        # Extract MFCC
        mfcc = librosa.feature.mfcc(y=audio, sr=SAMPLE_RATE, n_mfcc=20)
        feature = np.mean(mfcc.T, axis=0).reshape(1, -1)

        feature = scaler.transform(feature)

        # Predict
        proba = trigger.predict_proba(feature)[0]
        trigger_prob = float(proba[1])

        result = "trigger" if trigger_prob > 0.5 else "normal"

        return {
            "prediction": result,
            "trigger_probability": trigger_prob
        }
    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

registered_embedding = None

MODEL = "ArcFace"
DETECTOR = "retinaface"
THRESHOLD = 1.12


# -----------------------------
# Register User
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


# -----------------------------
# Verify User
# -----------------------------
@app.post("/recognize-face")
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

    # -----------------------------
    # STEP 1: Normalize embeddings
    # -----------------------------
    reg = np.array(registered_embedding)
    new = np.array(new_embedding)

    reg = reg / norm(reg)
    new = new / norm(new)

    distance = norm(reg - new)

    return {
        "status": "Authorized" if distance < THRESHOLD else "Unauthorized",
        "distance": float(distance)
    }