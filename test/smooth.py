# import cv2
# import numpy as np

# def smooth_video(input_path, output_path, target_fps=30):
#     cap = cv2.VideoCapture(input_path)

#     if not cap.isOpened():
#         print("❌ Cannot open video:", input_path)
#         return

#     width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
#     height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

#     fourcc = cv2.VideoWriter_fourcc(*"mp4v")
#     out = cv2.VideoWriter(output_path, fourcc, target_fps, (width, height))

#     print("🎥 Smoothing video…")

#     last_frame = None

#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         if last_frame is None:
#             last_frame = frame

#         # Blend previous + current to reduce shaking
#         smooth = cv2.addWeighted(last_frame, 0.5, frame, 0.5, 0)

#         out.write(smooth)
#         last_frame = frame

#     cap.release()
#     out.release()
#     print("✅ Smooth video saved:", output_path)


# if __name__ == "__main__":
#     smooth_video(
#         input_path=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\2025-11-28_11-42-33.mp4",
#         output_path=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\input_smooth.mp4",
#         target_fps=30
#     )



######################################

import cv2
import numpy as np

def frames_similar(a, b, threshold=1.0):
    # Use MSE (mean squared error) to detect duplicate frames
    err = np.mean((a.astype("float") - b.astype("float")) ** 2)
    return err < threshold

def remove_freezes(input_path, output_path, fps=30):
    cap = cv2.VideoCapture(input_path)

    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    print("⚙️ Removing pauses…")

    prev_frame = None

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if prev_frame is None:
            out.write(frame)
            prev_frame = frame
            continue

        if not frames_similar(prev_frame, frame):  
            # Only write if the frame is different
            out.write(frame)
            prev_frame = frame

    cap.release()
    out.release()
    print("🎉 Freeze-free video saved:", output_path)


if __name__ == "__main__":
    remove_freezes(
        input_path=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\2025-11-28_15-19-16.mp4",
        output_path=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\2025-11-28_15-19-16_clean.mp4",
        fps=30
    )


