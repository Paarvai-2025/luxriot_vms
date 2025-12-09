import cv2
import subprocess

def get_duration(video_path):
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()

    return frames / fps

def restore_speed(original, cleaned, output):
    original_dur = get_duration(original)
    cleaned_dur = get_duration(cleaned)

    speed_factor = original_dur / cleaned_dur
    print("Original duration:", original_dur)
    print("Cleaned duration:", cleaned_dur)
    print("Speed factor:", speed_factor)

    cmd = [
        "ffmpeg", "-i", cleaned, "-filter:v",
        f"setpts={speed_factor}*PTS",
        output
    ]

    print("Running:", " ".join(cmd))
    subprocess.run(cmd)
    print("✅ Restored speed saved to:", output)


if __name__ == "__main__":
    restore_speed(
        original=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\face.mp4",
        cleaned=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\2025-11-28_15-19-16_clean.mp4",
        output=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\2025-11-28_15-19-16_smooth.mp4"
    )
