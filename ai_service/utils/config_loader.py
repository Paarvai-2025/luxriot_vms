import yaml
import os
from ai_service.utils.path_utils import get_ai_service_dir

def load_yaml(path):
    with open(path, "r") as f:
        return yaml.safe_load(f)

def load_config():
    ai_service_dir = get_ai_service_dir()
    config_path = os.path.join(ai_service_dir, "config", "general.yml")
    return load_yaml(config_path)

def load_database_config():
    ai_service_dir = get_ai_service_dir()
    config_path = os.path.join(ai_service_dir, "config", "database.yml")
    if os.path.exists(config_path):
        return load_yaml(config_path)
    return {}

def load_camera_config():
    ai_service_dir = get_ai_service_dir()
    config_path = os.path.join(ai_service_dir, "config", "cameras.yml")
    return load_yaml(config_path)

def get_camera_source():
    # Get the ai_service directory using robust path finder
    ai_service_dir = get_ai_service_dir()
    config_dir = os.path.join(ai_service_dir, "config")

    general_cfg = load_yaml(os.path.join(config_dir, "general.yml"))
    cameras_cfg = load_yaml(os.path.join(config_dir, "cameras.yml"))

    input_mode = general_cfg["input_mode"]

    if input_mode == "camera":
        camera_id = general_cfg["camera_id"]
        # Handle both "camera" and "cameras" keys in YAML
        camera_list = cameras_cfg.get("cameras", cameras_cfg.get("camera", []))
        for cam in camera_list:
            if cam["id"] == camera_id:
                return cam["url"]
        raise ValueError(f"Camera ID {camera_id} not found in cameras.yml")

    elif input_mode == "video":
        video_path = general_cfg["video_path"]
        # If path is relative, make it absolute relative to ai_service directory
        if not os.path.isabs(video_path):
            video_path = os.path.join(ai_service_dir, video_path)
        return video_path

    else:
        raise ValueError("input_mode must be either 'camera' or 'video'")
