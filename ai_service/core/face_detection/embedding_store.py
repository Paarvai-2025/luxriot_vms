import faiss
import numpy as np

class EmbeddingStore:
    def __init__(self, index_path, metadata_path):
        self.index = faiss.read_index(index_path)
        self.metadata = np.load(metadata_path, allow_pickle=True).item()

    def search(self, embedding, k=1):
        D, I = self.index.search(np.array([embedding]).astype('float32'), k)
        if D[0][0] > 0.6:
            return None
        person_id = list(self.metadata.keys())[I[0][0]]
        return self.metadata[person_id]
