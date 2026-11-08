import numpy as np

def benign_weights(labels):
    y=np.asarray(labels)
    if y.ndim!=1 or not len(y) or not np.issubdtype(y.dtype,np.integer) or np.any((y<0)|(y>10)):raise ValueError('Nonempty integer RF11 labels 0..10 required')
    return np.where(y==0,2.,1.).astype(np.float64)
