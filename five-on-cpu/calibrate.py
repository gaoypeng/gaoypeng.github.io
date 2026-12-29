"""Optional V1.1 wrapper. The starting wrist and mat are visible references."""

import cv2
import numpy as np

from policy import play


def calibrated(task, see, send):
    warp = gain = None

    def camera():
        nonlocal warp, gain
        rgb = see()
        if warp is None:
            gain = np.float32([191, 204, 215]) / rgb[0, 0]
            # Locate the silver left wrist at home, nominal pixel (25,285).
            mask = cv2.inRange(rgb[250:320, :50], (94, 120, 135), (128, 160, 179))
            x, y, w, h = cv2.boundingRect(mask)
            warp = np.float32([[1, 0, 25 - x - w // 2], [0, 1, 35 - y - h // 2]])
        image = cv2.warpAffine(rgb, warp, (600, 400))
        return cv2.transform(image, np.diag(gain))

    play(task, camera, send)
