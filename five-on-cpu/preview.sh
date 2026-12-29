#!/bin/sh
set -eu
ffmpeg -v error -y -ss 1.73 -i media/demo.mp4 -frames:v 1 -q:v 2 media/poster.jpg
ffmpeg -v error -y -i media/demo.mp4 -filter_complex "[0:v]fps=16,scale=576:-2:flags=lanczos,setpts=0.5*PTS,fps=8,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" -loop 0 media/preview.gif
