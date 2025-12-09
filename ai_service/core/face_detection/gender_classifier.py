import cv2
import numpy as np
import onnxruntime
from typing import Tuple

from ai_service.utils.image_alignment import image_alignment


class GenderClassifier:
    def __init__(self, model_path="models/genderage.onnx"):
        self.model_path = model_path
        self.input_std = 1.0
        self.input_mean = 0.0
        self._initialize_model(model_path=model_path)
    
    def _initialize_model(self, model_path: str):
        self.session = onnxruntime.InferenceSession(
            model_path,
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"]
        )
        metadata = self.session.get_inputs()[0]
        input_shape = metadata.shape
        self.input_size = tuple(input_shape[2:4][::-1])
        self.input_names = [x.name for x in self.session.get_inputs()]
        self.output_names = [x.name for x in self.session.get_outputs()]
    
    def preprocess(self, image: np.ndarray, bbox: np.ndarray):
        width, height = bbox[2] - bbox[0], bbox[3] - bbox[1]
        center = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
        scale = self.input_size[0] / (max(width, height) * 1.5)
        transformed_image, M = image_alignment(image, center, self.input_size[0], scale)
        input_size = tuple(transformed_image.shape[0:2][::-1])
        
        blob = cv2.dnn.blobFromImage(
            transformed_image,
            1.0 / self.input_std,
            input_size,
            (self.input_mean, self.input_mean, self.input_mean),
            swapRB=True
        )
        return blob
    
    def postprocess(self, predictions: np.ndarray) -> Tuple[int, int]:
        gender = np.argmax(predictions[:2])
        age = int(np.round(predictions[2] * 100))
        return gender, age
    
    def predict(self, image: np.ndarray, bbox: np.ndarray) -> Tuple[int, int]:
        blob = self.preprocess(image, bbox)
        predictions = self.session.run(self.output_names, {self.input_names[0]: blob})[0][0]
        gender, age = self.postprocess(predictions)
        
        return gender, age
    
    def predict_gender(self, image: np.ndarray, bbox: np.ndarray) -> str:
        gender, _ = self.predict(image, bbox)
        return "Male" if gender == 1 else "Female"

    
