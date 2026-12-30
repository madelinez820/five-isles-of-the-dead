import numpy as np

def sh(d):
    x, y, z = d.T
    return np.stack([np.full(len(d), .282095), .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y, 1.092548 * y * z, .315392 * (3 * z * z - 1), 1.092548 * x * z, .546274 * (x * x - y * y)], -1).astype(np.float32)
