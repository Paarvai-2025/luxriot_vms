import cv2
import numpy as np
import faiss
from insightface.app import FaceAnalysis
import os

class FaceRecognizer:
    def __init__(self, threshold=0.45, database_url=None, embeddings=None, metadata=None):
        self.threshold = threshold
        self.app = FaceAnalysis(name="buffalo_l")
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        
        if embeddings is not None and metadata is not None:
            self._build_index_from_embeddings(embeddings, metadata)
        else:
            self._load_index_from_database(database_url)
    
    def _build_index_from_embeddings(self, embeddings, metadata):
        if len(embeddings) == 0:
            self.index = None
            self.metadata = None
            return
        
        dimension = embeddings[0].shape[0]
        self.index = faiss.IndexFlatL2(dimension)
        embeddings_array = np.vstack(embeddings).astype('float32')
        self.index.add(embeddings_array)
        
        self.metadata = {}
        for idx, meta in enumerate(metadata):
            self.metadata[idx] = meta
    
    def _load_index_from_database(self, database_url):
        if database_url:
            from ai_service.core.support_ware.db_loader import DatabaseEmbeddingLoader
            loader = DatabaseEmbeddingLoader(database_url)
            embeddings, metadata = loader.load_all_embeddings()
            if embeddings is not None and metadata is not None:
                self._build_index_from_embeddings(embeddings, metadata)
                return
        
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        INDEX_PATH = os.path.join(BASE_DIR, "models/embeddings/index.faiss")
        META_PATH = os.path.join(BASE_DIR, "models/embeddings/people.npy")
        
        if os.path.exists(INDEX_PATH):
            self.index = faiss.read_index(INDEX_PATH)
            self.metadata = np.load(META_PATH, allow_pickle=True).item()
        else:
            self.index = None
            self.metadata = None
    
    def detect(self, frame):
        return self.app.get(frame)
    
    def get_embedding(self, face):
        return face.normed_embedding
    
    def recognize(self, face_crop):
        faces = self.app.get(face_crop)
        if len(faces) == 0:
            return "Unknown"
        face = faces[0]
        emb = face.normed_embedding.reshape(1, -1).astype("float32")
        name = "Unknown"
        if self.index is not None:
            distances, indices = self.index.search(emb, 1)
            distance = distances[0][0]
            idx = indices[0][0]
            if distance < self.threshold:
                name = self.metadata[idx]["name"]
        return name
    
    def detect_and_identify(self, frame):
        faces = self.app.get(frame)
        results = []
        for face in faces:
            x1,y1,x2,y2 = face.bbox.astype(int)
            emb = face.normed_embedding.reshape(1, -1).astype("float32")
            name = "Unknown"
            person_id = None
            if self.index is not None:
                distances, indices = self.index.search(emb, 1)
                distance = distances[0][0]
                idx = indices[0][0]
                if distance < self.threshold:
                    name = self.metadata[idx]["name"]
                    person_id = self.metadata[idx].get("person_id")
            yaw = 0.0
            if hasattr(face, 'pose') and face.pose is not None:
                yaw = face.pose[0]
            
            landmarks = None
            if hasattr(face, 'kps') and face.kps is not None:
                kps = face.kps
                if len(kps) >= 5:
                    landmarks = {
                        "left_eye": kps[0],
                        "right_eye": kps[1],
                        "nose": kps[2],
                        "left_mouth": kps[3],
                        "right_mouth": kps[4],
                        "yaw": yaw
                    }
            
            results.append({
                "bbox": (x1,y1,x2,y2),
                "name": name,
                "embedding": emb,
                "person_id": person_id,
                "yaw": yaw,
                "landmarks": landmarks
            })
        return results
    
    def add_embedding_to_index(self, embedding, name, person_id=None, role=None):
        if self.index is None:
            dimension = embedding.shape[1]
            self.index = faiss.IndexFlatL2(dimension)
            self.metadata = {}
        
        embedding_flat = embedding.flatten().astype('float32')
        idx = self.index.ntotal
        self.index.add(embedding_flat.reshape(1, -1))
        self.metadata[idx] = {
            "name": name,
            "person_id": person_id,
            "role": role
        }
