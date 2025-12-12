from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import threading
import time

from detector import VideoProcessor, event_store

app = FastAPI()

origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

video_processor = VideoProcessor()

latest_frame = None
lock = threading.Lock()

def capture_loop():
    global latest_frame
    while True:
        frame_bytes, _ = video_processor.process_frame()
        if frame_bytes is not None:
            with lock:
                latest_frame = frame_bytes
        time.sleep(0.2)

thread = threading.Thread(target=capture_loop, daemon=True)
thread.start()

@app.get("/frame")
def get_frame():
    with lock:
        if latest_frame is None:
            return Response(status_code=503)
        return Response(content=latest_frame, media_type="image/jpeg")

@app.get("/events")
def list_events():
    return event_store.list_events()

@app.post("/events/{event_id}/ack")
def ack_event(event_id: str):
    event_store.acknowledge(event_id)
    return {"status": "ok"}

@app.get("/")
def root():
    return {"message": "Smart Patient Monitoring Backend"}
