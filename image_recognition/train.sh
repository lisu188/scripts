#!/usr/bin/env bash

#--random_crop 10 --random_scale 10 --random_brightness 10 --flip_left_right
python3 remove_exploded_gifs.py
python3 explode_gifs.py
python3 retrain.py --image_dir ~/data/labeled --print_misclassified_test_images --how_many_training_steps 100000 --bottleneck_dir ~/bottleneck --output_graph ~/graph.pb --output_labels ~/output_labels.txt --tfhub_module https://tfhub.dev/google/imagenet/pnasnet_large/feature_vector/2
python3 label.py
