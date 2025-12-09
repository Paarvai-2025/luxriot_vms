from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn
import random
import uuid

app = FastAPI()


@app.post("/sample-detect")
async def sample_detect(request: Request):
    """
    SAMPLE API
    Returns fixed/random YOLO + FACE metadata
    Use this only for testing your EVO streaming pipeline.
    """

    # Read incoming JSON, but not needed for this sample
    body = await request.json()

    # ---------- SAMPLE PERSON DETECTION ----------
    detections = [
        {
            "bbox": [100, 150, 350, 600],   # x1, y1, x2, y2
            "conf": 0.88,
            "class_id": 0,
            "class_name": "person"
        }
    ]

    # ---------- SAMPLE FACE METADATA ----------
    face_name = random.choice(["Unknown", "Muthu", "Sarav", "Priya"])

    face_meta = {
        "bbox": [150, 200, 270, 380],
        "conf": 0.95,
        "name": face_name,
        "person_id": str(uuid.uuid4()) if face_name != "Unknown" else "",
        "role": "employee" if face_name != "Unknown" else "visitor",
        "status": "blocked" if face_name == "Muthu" else "allowed"
    }

    response = {
        "yolo": detections,
        "faces": [face_meta]
    }

    return JSONResponse(response)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9000)
