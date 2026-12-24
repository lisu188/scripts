#!/usr/bin/env bash
set -euo pipefail

DATA_DIR="${IMAGE_RECOGNITION_DATA_DIR:-$HOME/data}"
LABELED_DIR="${IMAGE_RECOGNITION_LABELED_DIR:-$DATA_DIR/labeled}"
BOTTLENECK_DIR="${IMAGE_RECOGNITION_BOTTLENECK_DIR:-$DATA_DIR/bottleneck}"
GRAPH_PATH="${IMAGE_RECOGNITION_GRAPH:-$HOME/graph.pb}"
LABELS_PATH="${IMAGE_RECOGNITION_LABELS:-$HOME/output_labels.txt}"

python3 remove_exploded_gifs.py
python3 explode_gifs.py
python3 retrain.py \
  --image_dir "$LABELED_DIR" \
  --print_misclassified_test_images \
  --how_many_training_steps 100000 \
  --bottleneck_dir "$BOTTLENECK_DIR" \
  --output_graph "$GRAPH_PATH" \
  --output_labels "$LABELS_PATH" \
  --tfhub_module https://tfhub.dev/google/imagenet/pnasnet_large/feature_vector/2
python3 label.py
