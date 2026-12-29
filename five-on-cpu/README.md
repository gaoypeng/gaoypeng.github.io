# Five on CPU

**One 4,343-byte Python controller passed 498 of 500 held-out trials** across five simulated tabletop tasks. The same program controls two Cartesian grippers. It receives the task name and synthetic overhead RGB images. No neural network, demonstration trajectories or training loop are used.

[Watch the 29.67 s film](https://gaoypeng.github.io/five-on-cpu/) · [Download the MP4](https://gaoypeng.github.io/five-on-cpu/media/demo.mp4) · [Download source and logs](https://gaoypeng.github.io/five-on-cpu/five-on-cpu.zip)

[![One, four, then sixteen simulated trials per task. Click to watch the full English film.](media/preview.gif)](https://gaoypeng.github.io/five-on-cpu/)

The preview above plays at twice the speed of the video. Each chapter in the full film lasts 178 frames at 30 fps. The first test reset fills the screen, followed by a 2×2 grid and a 4×4 grid. Each new tile starts at its own initial pose. Replays are accelerated at different rates to finish together. The sixteen tiles per task are the **first sixteen draws** in the [ordered seed list](results/manifest.json), including any failures. All 80 pictured trials passed. The header scores include all 100 trials per task.

## Results

| Task | Development | Held-out | Test position error P95 |
|---|---:|---:|---:|
| Arrange JEPA | 60/60 | 100/100 | 0.858 mm |
| Turn one cube face 90° and set it down | 60/60 | 100/100 | 1.679 mm |
| Place two horizontal markers upright in a cup | 60/60 | 100/100 | 0.286 mm |
| Insert an earbud and close the lid | 60/60 | 100/100 | 0.332 mm |
| Recover J after four pushes | 59/60 | 98/100 | 1.027 mm |
| **Total** | **299/300** | **498/500** | |

[Development records](results/development.csv) · [Test records](results/test.csv) · [Scorer](sim.py) · [Scene generator](scene.py)

P95 uses all trials and the maximum planar error over the scored objects and checkpoints in each trial. For the cube it measures the final center relative to the table origin. For the earbud it measures the head relative to the socket. These are errors in the model. Known shapes, hard contacts, self-centering grasps and a calibrated camera can yield subpixel errors in simulation.

Both test failures occurred during recovery. Seed **175187923** missed the target by up to **8.69 mm** and seed **304179955** by **5.33 mm**. Both finished within tolerance on the fourth push. An earlier missed checkpoint still fails the trial. The test included all 24 letter permutations and 400 pushes, with maximum displacement per push ranging from 80.1 to 282.7 mm.

## How we checked for overfitting

* We used 60 development seeds per task (33001–33060) to examine sensitivity to camera translation, lighting and friction. This is a development split for manual code changes. The uncalibrated code passed 270/300 on that split. The added 769 bytes use the background color and the left wrist at home to estimate color gains and image translation.
* We kept the existing V1.1 policy, scene and scorer unchanged for this test. We locked their hashes and the evaluation script alongside an ordered sample of 100 unique, newly drawn seeds before running the test. See [protocol.py](protocol.py) and the manifest. All earlier tuning runs used seeds below 100,000. We generated this test in the range 1,000,000 to 999,999,999. Each task uses the same list, so the 500 results share 100 seed values.
* No seed enters [policy.py](policy.py) or [calibrate.py](calibrate.py). A rule can still be specific to this distribution. Colors, dimensions, targets, camera angle and the broad direction of disturbance are known. This experiment cannot rule out overfitting to this simulator or establish a hardware success rate. Even 100/100 gives a one-sided 95% exact lower bound of only 97.05% for one task under independent draws.
* Run [fresh.py](fresh.py) to generate another batch in a disjoint range. Anyone can supply their own key. No motion or pose logs are required to produce new trials.

## Reproduce on CPU

Run these commands inside the downloaded source directory. Linux and Python 3.12 were used. The two full sweeps shared a 4-core CPU quota. The test used four worker processes and took about 72 seconds in that run, excluding rendering. Worker count is configurable. Graphics are optional for evaluation.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python audit.py
python evaluate.py --split development --out runs/dev.csv -j 4
python evaluate.py --out runs/test.csv -j 4
python audit.py runs/test.csv
python fresh.py -n 20 -j 4
```

The first audit needs only the Python standard library. It checks hashes, split membership and order, trial counts, reported error limits, and recovery records. Run the simulator to verify the physical events. The second audit compares the replay with the published data. Floating-point or physics differences across platforms may change the results. A quick video-only run uses `python evaluate.py --video-only` to generate the first 16 traces for each task.

### Render the film

On Linux, install FFmpeg with libx264, DejaVu Sans and Mesa EGL. Allow about 5 GB of scratch space. The renderer reads replay poses, adds presentation lighting, shadows and decorative finger-mount details, and never feeds its output to the controller. Parked grippers may extend outside the crop.

```sh
python evaluate.py --video-only
python views.py -j 4 --out runs/layers
python movie.py --root runs/layers --out media/demo.mp4
sh preview.sh
```

### Test distribution and scoring

The controller uses thresholded colors, minimum-area rectangles, fixed grasp offsets and smooth joint targets. The first four tasks use a single initial image. Recovery polls for movement while idle, waits for sliding to settle and looks again before grasping. The overhead observation is a simple flat-shaded orthographic raster, 600 × 400 at 1 mm per pixel. It contains no depth or object IDs. Grippers have XYZ and three local rotation axes with independent finger slides. Position servos interpolate 50 Hz targets in a 2 ms MuJoCo simulation. Free objects are lifted through frictional contact without attachment or snapping.

Across the two splits the camera moves independently up to 4 pixels on each axis. Color gains vary from 0.90 to 1.08 per channel. Sliding friction is scaled by a common factor from 0.6 to 1.1. All offsets and yaw values below use uniform sampling.

| Task | Randomization | What passes |
|---|---|---|
| JEPA | Permuted columns, X ±24 mm, Y ±82.5 mm, yaw ±0.54 rad | All four rise above 35 mm. Each finishes within 5 mm, 5° and 1 mm of its target plane height. |
| Cube | X/Y ±72 mm, yaw ±0.51 rad | Both grippers touch the correct parts during the turn above 100 mm. Final turn within 5° of 90°, center within 5 mm of origin and height within 1 mm of 30 mm. Only one layer rotates. |
| Markers | Each X/Y ±34.5 mm, yaw ±0.60 rad | Both square-section pens rise above 120 mm and stand inside one fixed square cup. Center error under 8 mm and tilt under 8°. |
| Earbud | X/Y ±42 mm, yaw ±0.48 rad | Right gripper lifts a T-shaped bud above 60 mm. It seats stem-down within 5 mm of the fixed socket before left fingers touch the lid. Closed angle under 4°. |
| Recovery | Letters start aligned. Four 80 ms pulses start at 0.4, 5, 9.6 and 14.2 s plus independent 0–0.75 s jitter. X force ±0.055 N, positive Y force 0.205–0.249 N. | J must move over 40 mm and rise over 35 mm in every cycle. All four letters must meet alignment tolerances 3.76 s after each push. |

All six final checks at 100 ms intervals must pass. A MuJoCo warning, nonfinite pose or a missing detection fails the trial. CSV columns include the seed, zero-based draw index, pass flag, worst errors, frame and observation counts. Each recovery record includes four arrays of displacement, peak height, alignment error, orientation error and height error. Physical thresholds were chosen for this reconstruction.

## Credits and limits

Inspired by [Jiayi Weng’s heuristic learning article](https://trinkle23897.github.io/beating-neural-nets/#en-hl) and [RoboParty’s INTACT-Zero demonstrations](https://roboparty.github.io/INTACT-Zero/). This is an independent, simplified MuJoCo experiment. It uses no original robot arms, hardware or official scoring protocol. It does not test full-arm reach, collisions with links, real camera noise or sim-to-real transfer. Do not send these commands to hardware.

The byte count includes all uncompressed Python source in the two policy files, including constants, comments, perception and motion rules. It excludes the interpreter, libraries, scene, rasterizer, low-level servos, scoring and rendering code.
