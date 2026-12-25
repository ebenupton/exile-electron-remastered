#!/bin/bash
# gate/controls.sh NAME: the player's controls against the camera (the coordinator, 2026-12-25: the view keys slipped through because nothing pressed them): the view keys, the fifteen scripted scenes, the session from the disc by the real keys
cd "$(dirname "$0")/.."; q=0
gate/viewkeys.sh $1 || q=$((q + 1)); gate/camera.sh $1 || q=$((q + 1)); . bench/limit.sh; while [ "$(emu 1)" = 0 ]; do sleep 1; done; python3 gate/viewflow.py $1 || q=$((q + 1))
[ $q = 0 ] && echo "CONTROLS PASS: view keys, 15 scenes, the disc" || echo "CONTROLS FAIL: $q of 3"; exit $q
