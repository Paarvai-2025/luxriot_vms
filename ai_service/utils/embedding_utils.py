import numpy as np
from collections import deque

class EmbeddingSmoother:

    def __init__(self, maxlen=8):
  
        self.track_embeddings = {}
        self.maxlen = maxlen
    
    def get_smoothed_embedding(self, track_id, new_embedding):
     
        if track_id not in self.track_embeddings:
            self.track_embeddings[track_id] = deque(maxlen=self.maxlen)
        
        self.track_embeddings[track_id].append(new_embedding.copy())
        
        if len(self.track_embeddings[track_id]) > 0:
            smoothed = np.mean(list(self.track_embeddings[track_id]), axis=0)
            norm = np.linalg.norm(smoothed)
            if norm > 1e-8:
                smoothed = smoothed / norm
            return smoothed
        return new_embedding
    
    def cleanup_inactive_tracks(self, active_track_ids):

        for track_id in list(self.track_embeddings.keys()):
            if track_id not in active_track_ids:
                del self.track_embeddings[track_id]

