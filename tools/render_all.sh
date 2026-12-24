#!/bin/bash
# All review pictures, in three Blender sessions at the same time; every MCP command is short (the client gives up after 180 s).
R=$(cd "$(dirname "$0")/.." && pwd); T=$R/tools; M=$R/Yinxing_v1_master.blend; P=${BLENDER_PORT:-9876}; L=${YX_WORK:-$R/_work}; mkdir -p "$L"
A="CAM_A01_Front CAM_A02_Front34 CAM_A03_Left CAM_A04_Back CAM_A05_Right CAM_A06_Back34 CAM_H01_Face CAM_H02_Face34 CAM_H03_FaceLeft CAM_H06_Face34R CAM_KV_Full CAM_KV_Portrait inner clay barehead rig"
B="eyes bust back_hair sleeve train boots star flower belt hand face34 crown mannequin wire layers motion:idle,wave_a motion:wave_b,bow motion:bow_side,bow_back motion:talk_a,talk_b motion:turn_a,turn_b motion:turn_c,turn_d"
C="steps:0,1,2 steps:3,4,5 steps:6,7 steps:8,9 steps:10 stepsback:0,2,4 stepsback:6,8 pieces:Bodice,Skirt pieces:Belt,Collar pieces:Sleeve pieces:Train pieces:Boots,Choker pieces:Hair pieces:HairAcc faces:rest,happy,joy faces:relaxed,sad,angry faces:surprised,blink,blinkLeft faces:blinkRight,aa faces:ih,ou faces:ee,oh"
[ -n "$1" ] && { A=$1; B=$2; C=$3; }
i=0; for g in "$A" "$B" "$C"; do [ -z "$g" ] && continue; c=""; for n in $g; do c="$c${c:+ && }bmcp exec $R/scripts/yx_render.py $R/renders/views $n"; done; (sleep $i; BLENDER_PORT=$((P + i)) "$T/session.sh" "$M" - "$c" > "$L/render$i.log" 2>&1) & i=$((i + 1)); done; wait
grep -h "rror" "$L"/render?.log && exit 1; exit 0
