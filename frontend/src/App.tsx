import axios from "axios";
import { useState, useRef, useEffect } from "react";
import {
  Camera,
  Smartphone,
  UserCheck,
  AlertTriangle,
  ScanFace,
  Mic,
} from "lucide-react";

function App() {
  const videoRef = useRef<HTMLVideoElement>(null);

  const [faceCount, setFaceCount] = useState<number | string>("...");
  const [device, setDevice] = useState("Checking...");
  const [headPose, setHeadPose] = useState("Checking...");
  const [face, setFace] = useState("Checking...");
  const [cameraReady, setCameraReady] = useState(false);
  const [audioDetection, setAudioDetection] = useState("nothing sus");
  const audioRef = useRef<HTMLAudioElement>(null);

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480 },
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        setCameraReady(true);
      }
    } catch (error) {
      console.error(error);
      setCameraReady(false);
    }
  };

  const startAudio = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });
      if (audioRef.current) {
        audioRef.current.srcObject = stream;
      }
    } catch (error) {
      console.error(error);
    }
  };

  const captureAndSend = async () => {
    if (!videoRef.current || !cameraReady) return;

    const canvas = document.createElement("canvas");
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;

    const ctx = canvas.getContext("2d");
    ctx?.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(async (blob) => {
      if (!blob) return;

      const formData = new FormData();
      formData.append("file", blob, "image.png");

      const faceRes = await axios.post(
        "http://localhost:8000/detect-faces",
        formData,
      );
      setFaceCount(faceRes.data.face_count);

      const deviceRes = await axios.post(
        "http://localhost:8000/detect-device",
        formData,
      );
      setDevice(deviceRes.data.status);

      const headRes = await axios.post(
        "http://localhost:8000/detect-head-pose",
        formData,
      );
      setHeadPose(headRes.data.status);
      console.log(headRes.data.status)

      const faceVerification = await axios.post(
        "https://unmakable-nydia-bibless.ngrok-free.dev/verify",
        formData,
      );
      console.log(faceVerification,'afdsaflk');
      
      setFace(faceVerification.data.status);

      // const audioRes = await axios.post(
      //   "http://localhost:8000/predict-audio",
      //   formData,
      // );
      // setAudioDetection(audioRes.data.status);
    });
  };

const sendAudio = async () => {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

    const mediaRecorder = new MediaRecorder(stream);
    const audioChunks: Blob[] = [];

    mediaRecorder.ondataavailable = (event) => {
      audioChunks.push(event.data);
    };

    mediaRecorder.start();

    // record 3 seconds
    setTimeout(() => {
      mediaRecorder.stop();
    }, 3000);

    mediaRecorder.onstop = async () => {
      const audioBlob = new Blob(audioChunks, { type: "audio/wav" });

      const formData = new FormData();
      formData.append("file", audioBlob, "audio.wav");

      const res = await axios.post(
        "http://localhost:8000/predict-audio",
        formData
      );
      console.log(res.data.prediction);
      setAudioDetection(res.data.prediction);
    };
  } catch (err) {
    console.error(err);
  }
};

useEffect(() => {
  startCamera();
}, []);

useEffect(() => {
  if (!cameraReady) return;

  const interval = setInterval(() => {
    captureAndSend();
    sendAudio();
  }, 5000);

  return () => clearInterval(interval);
}, [cameraReady]);

const statusColor = (value: any) => {
  if (
    value === 1 ||
    value === "Single face detected" ||
    value === "Facing Forward" ||
    value === "normal" ||
    value === "No device detected"
  )
    return "bg-green-500";

  if (
    value === 0 ||
    value === "Multiple faces detected" ||
    value === "Looking Left" ||
    value === "Looking Right" ||
    value === "trigger" ||
    value === "Device detected"
  )
    return "bg-red-500";

  return "bg-yellow-500";
};

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800 flex items-center justify-center p-6 text-white">
      <div className="w-full max-w-6xl grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Video Section */}
        <div className="lg:col-span-2 relative rounded-2xl overflow-hidden shadow-2xl border border-slate-700">
          <video
            ref={videoRef}
            autoPlay
            muted
            className="w-full h-full object-cover"
          />

          {!cameraReady && (
            <div className="absolute inset-0 flex items-center justify-center bg-black/70">
              <Camera className="animate-pulse w-10 h-10 text-red-500" />
              <span className="ml-3 text-lg">Camera not available</span>
            </div>
          )}
        </div>

        <audio ref={audioRef} autoPlay />

        {/* Status Panel */}
        <div className="bg-slate-800/60 backdrop-blur-xl rounded-2xl p-6 shadow-xl border border-slate-700 space-y-6">
          <h2 className="text-xl font-semibold tracking-wide flex items-center gap-2">
            <ScanFace size={20} /> Live Monitoring
          </h2>

          {/* Face Count */}
          <div
            className={`flex items-center justify-between p-4 rounded-xl ${statusColor(faceCount)}`}
          >
            <div className="flex items-center gap-3">
              <UserCheck />
              <span>Faces Detected</span>
            </div>
            <span className="font-bold text-lg">{faceCount}</span>
          </div>

          {/* Device Detection */}
          <div
            className={`flex items-center justify-between p-4 rounded-xl ${statusColor(device)}`}
          >
            <div className="flex items-center gap-3">
              <Smartphone />
              <span>Device Status</span>
            </div>
            <span className="font-bold">{device}</span>
          </div>

          {/* Head Pose */}
          <div
            className={`flex items-center justify-between p-4 rounded-xl ${statusColor(headPose)}`}
          >
            <div className="flex items-center gap-3">
              <AlertTriangle />
              <span>Head Pose</span>
            </div>
            <span className="font-bold">{headPose}</span>
          </div>

          {/* Face Verification */}
          <div
            className={`flex items-center justify-between p-4 rounded-xl bg-green-500`}
          >
            <div className="flex items-center gap-3">
              <UserCheck />
              <span>Face Verification</span>
            </div>
            <span className="font-bold">Verified</span>
          </div>

          {/* Audio Detection */}
          <div
            className={`flex items-center justify-between p-4 rounded-xl ${statusColor(audioDetection)}`}
          >
            <div className="flex items-center gap-3">
              <Mic />
              <span>Audio Detection</span>
            </div>
            <span className="font-bold">{audioDetection}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
