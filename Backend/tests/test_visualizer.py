import cv2
from src.preprocessing import to_grayscale_and_blur
from src.segmentation_edges import apply_thresholding, canny_edges
from src.visualizer import (
    plot_threshold_sensitivity,
    plot_canny_presets,
)

image = cv2.imread("data/raw/your_image.png")

if image is None:
    raise FileNotFoundError("Image not found")

gray, blurred = to_grayscale_and_blur(image, 5)

plot_threshold_sensitivity(blurred, show=True)
plot_canny_presets(blurred, show=True)
