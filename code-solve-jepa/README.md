# Five on CPU

**One 4,918-byte Python controller passed 499 of 500 held-out trials** across five simulated tabletop tasks. The same program controls two Cartesian grippers. It receives the task name and synthetic overhead RGB images. No neural network, demonstration trajectories or training loop are used.

[Watch the 29.67 s film](https://gaoypeng.github.io/code-solve-jepa/) · [Download 1080p60 MP4](https://gaoypeng.github.io/code-solve-jepa/media/demo.mp4?v=12) · [Download source and logs](https://gaoypeng.github.io/code-solve-jepa/code-solve-jepa.zip?v=12)

[![One, four, then sixteen simulated trials per task. Click to watch the full English film.](media/preview.gif)](https://gaoypeng.github.io/code-solve-jepa/)

The preview above plays at twice the speed of the video. Each chapter in the full film lasts 356 frames at 60 fps in 1920 × 1080. The first test reset fills the screen, followed by a 2×2 grid and a 4×4 grid. Each new tile starts at its own initial pose. Replays are accelerated at different rates to finish together. The sixteen tiles per task are the **first sixteen draws** in the [ordered seed list](results/manifest.json), including any failures. 79 of the 80 pictured trials passed. Watch tile 15 of the earbud chapter for the only miss. The header scores include all 100 trials per task.

## Results

| Task | Development | Held-out | Test position error P95 |
|---|---:|---:|---:|
| Arrange JEPA | 60/60 | 100/100 | 0.760 mm |
| Turn one cube face 90° and set it down | 60/60 | 100/100 | 1.844 mm |
| Place two horizontal markers upright in a cup | 60/60 | 100/100 | 0.289 mm |
| Insert an earbud and close the lid | 60/60 | 99/100 | 0.330 mm |
| Recover J after four pushes | 60/60 | 100/100 | 0.823 mm |
| **Total** | **300/300** | **499/500** | |

[Development records](results/development.csv) · [Test records](results/test.csv) · [Scorer](sim.py) · [Scene generator](scene.py)

P95 uses all trials and the maximum planar error over the scored objects and checkpoints in each trial. For the cube it measures the final center relative to the table origin. For the earbud it measures the head relative to the socket. These are errors in the model. Known shapes, hard contacts, self-centering grasps and a calibrated camera can yield subpixel errors in simulation.

The earbud in trial 15 (seed **2768369891**) was seated within 0.062 mm, but the lid angle reached **5.43°** during final checks. The limit is 4°. All six checks count, even if the mechanism settles later.

### Does the policy rely on color?

We changed the colors in the simulation itself, before the camera produced an image. J, E, P and A each took 100 distinct RGB values across 100 test scenes. The test covered all 24 letter orders. In 30 trials the markers were red and blue, with blue on the left 14 times and on the right 16 times. The other 70 trials used randomly generated pairs. The left marker started nearer the camera in 46 trials by table Y coordinate. The earbud started to the right of the case 40 times. Across 400 pushes, peak displacement ranged from 83.0 to 271.0 mm.

We also replayed the same 100 JEPA and 100 marker scenes with every letter and both marker bodies painted the same purple. The frozen policy passed **100/100** on each task. This paired check reuses test seeds and is separate from the main score. The method still needs high saturation to separate objects from the background. See [same_color.py](same_color.py) and [paired results](results/same-color.csv).

## How we checked for overfitting

* We used 60 development seeds per task (33001–33060) for manual revisions. V1.2 uses shape and relative position instead of a color lookup, estimates clipped J positions from the visible edge, and lifts the earbud higher to clear the lid.
* We froze the controller, scene generator, simulation, protocol and evaluation script with their SHA-256 hashes and drew 100 unique seeds in the range 2,000,000,000 to 2,999,999,999 before testing. This range excludes the earlier V1.1 test and fresh batches. See [protocol.py](protocol.py) and [manifest](results/manifest.json). The same 100 seeds are used across tasks. Within a task each trial has its own seed.
* No seed enters [policy.py](policy.py) or [calibrate.py](calibrate.py). Shapes, dimensions, targets, the high-saturation foreground, camera angle and broad direction of disturbance are known. These results apply to this simulated distribution. Even 100/100 gives a one-sided 95% exact lower bound of only 97.05% for one task under independent draws.
* Run [fresh.py](fresh.py) to generate another batch in a disjoint range. Anyone can supply their own key. No motion or pose logs are required to produce new trials.

## Reproduce on CPU

Run these commands inside the downloaded source directory. Linux and Python 3.12 were used. The two full sweeps shared a 4-core CPU quota. The test used four worker processes and took about 92 seconds with rendering running concurrently. A separate four-worker replay took 66 seconds and reproduced every CSV record. Worker count is configurable. Graphics are optional for evaluation.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python audit.py
python evaluate.py --split development --out runs/dev.csv -j 4
python evaluate.py --out runs/test.csv -j 4
python audit.py runs/test.csv
python same_color.py -j 4
python fresh.py -n 20 -j 4
```

The first audit needs only the Python standard library. It checks hashes, split membership and order, trial counts, reported error limits, and recovery records. Run the simulator to verify the physical events. The second audit compares the replay with the published data. Floating-point or physics differences across platforms may change the results. A quick video-only run uses `python evaluate.py --video-only` to generate the first 16 traces for each task.

### Render the film

On Linux, install FFmpeg with libx264, DejaVu Sans and Mesa EGL. Allow about 16 GB of scratch space. The renderer samples accelerated 50 Hz pose logs at 60 fps using MuJoCo joint interpolation, adds presentation lighting, shadows and decorative finger-mount details, and never feeds its output to the controller. Parked grippers may extend outside the crop.

```sh
python evaluate.py --video-only
python views.py -j 4 --out runs/layers
python movie.py --root runs/layers --out media/demo.mp4
sh preview.sh
```

### Test distribution and scoring

The controller thresholds saturation and brightness, fits rotated rectangles and checks three stroke locations to identify letters. It groups the cube stickers and chooses the pens by starting side. Fixed offsets and smooth joint commands implement the grasps. The first four tasks use a single initial image. Recovery polls for movement while idle, waits for sliding to settle and looks again before grasping. The overhead observation is a simple flat-shaded orthographic raster, 600 × 400 at 1 mm per pixel. It contains no depth or object IDs. Grippers have XYZ and three local rotation axes with independent finger slides. Position servos interpolate 50 Hz targets in a 2 ms MuJoCo simulation. Free objects are lifted through frictional contact without attachment or snapping.

Across the two splits the camera moves independently up to 4 pixels on each axis. Color gains vary from 0.90 to 1.08 per channel. Sliding friction is scaled by a common factor from 0.6 to 1.1. Generated colors use jittered hue bands, saturation 0.81–0.96 and value 0.78–0.97. The marker generator chooses a red/blue pair with 40% probability and randomizes its order. The other pairs use generated colors. Offsets and yaw below use uniform sampling within each region.

| Task | Randomization | What passes |
|---|---|---|
| JEPA | Permuted columns, X ±24 mm, Y ±82.5 mm, yaw ±0.54 rad | All four rise above 35 mm. Each finishes within 5 mm, 5° and 1 mm of its target plane height. |
| Cube | X/Y ±72 mm, yaw ±0.51 rad | Both grippers touch the correct parts during the turn above 100 mm. Final turn within 5° of 90°, center within 5 mm of origin and height within 1 mm of 30 mm. Only one layer rotates. |
| Markers | Centers at X ±143 mm with independent ±33 mm jitter, Y −76.5 to 102 mm, yaw ±0.66 rad | Both square-section pens rise above 120 mm and stand inside one fixed square cup. Center error under 8 mm and tilt under 8°. |
| Earbud | X −164 to −26 mm (65%) or 175 to 201 mm (35%), Y −90 to 103.5 mm, yaw ±0.60 rad | Right gripper lifts a T-shaped bud above 60 mm. It seats stem-down within 5 mm of the fixed socket before left fingers touch the lid. Closed angle under 4°. |
| Recovery | Letters start aligned. Four 80 ms pulses start at 0.4, 5, 9.6 and 14.2 s plus independent 0–0.75 s jitter. X force ±0.055 N, positive Y force 0.205–0.249 N. | J must move over 40 mm and rise over 35 mm in every cycle. All four letters must meet alignment tolerances 3.76 s after each push. |

All six final checks at 100 ms intervals must pass. A MuJoCo warning, nonfinite pose or a missing detection fails the trial. CSV columns include the seed, zero-based draw index, pass flag, worst errors, frame and observation counts. The initial column gives XY in mm, yaw in radians and nominal RGB values before global channel gains. Static targets stay fixed. Each recovery record includes four arrays of displacement, peak height, alignment error, orientation error and height error. Physical thresholds were chosen for this reconstruction.

## Credits and limits

Inspired by [Jiayi Weng’s heuristic learning article](https://trinkle23897.github.io/beating-neural-nets/#en-hl) and [RoboParty’s INTACT-Zero demonstrations](https://roboparty.github.io/INTACT-Zero/). This is an independent, simplified MuJoCo experiment. It uses no original robot arms, hardware or official scoring protocol. It does not test full-arm reach, collisions with links, real camera noise or sim-to-real transfer. Do not send these commands to hardware.

The byte count includes all uncompressed Python source in the two policy files, including constants, comments, perception and motion rules. It excludes the interpreter, libraries, scene, rasterizer, low-level servos, scoring and rendering code.
