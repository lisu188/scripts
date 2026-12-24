import os
from pathlib import Path


DATA_DIR = Path(os.environ.get("IMAGE_RECOGNITION_DATA_DIR", Path.home() / "data")).expanduser()
BOTTLENECK_DIR = Path(os.environ.get("IMAGE_RECOGNITION_BOTTLENECK_DIR", DATA_DIR / "bottleneck")).expanduser()
LABELED_DIR = Path(os.environ.get("IMAGE_RECOGNITION_LABELED_DIR", DATA_DIR / "labeled")).expanduser()
IMAGES_DIR = Path(os.environ.get("IMAGE_RECOGNITION_IMAGES_DIR", DATA_DIR / "images")).expanduser()
TEST_DIR = Path(os.environ.get("IMAGE_RECOGNITION_TEST_DIR", DATA_DIR / "test")).expanduser()
SIMILAR_DIR = Path(os.environ.get("IMAGE_RECOGNITION_SIMILAR_DIR", DATA_DIR / "similar")).expanduser()
EXPLODE_DIR = Path(os.environ.get("IMAGE_RECOGNITION_EXPLODE_DIR", DATA_DIR / "explode")).expanduser()
GRAPH_PATH = Path(os.environ.get("IMAGE_RECOGNITION_GRAPH", Path.home() / "graph.pb")).expanduser()
LABELS_PATH = Path(os.environ.get("IMAGE_RECOGNITION_LABELS", Path.home() / "output_labels.txt")).expanduser()
