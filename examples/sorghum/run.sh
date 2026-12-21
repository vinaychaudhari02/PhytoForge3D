#!/bin/bash
set -eu
cd "$(dirname "$0")"
root="$PWD"
B="${BLENDER:-blender}"
if [[ "$B" == blender && -x /Applications/Blender.app/Contents/MacOS/Blender ]]; then
    B=/Applications/Blender.app/Contents/MacOS/Blender
fi
P="${PYTHON:-python3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
blend() { "$B" -b --factory-startup --disable-autoexec -t "${THREADS:-2}" "$@" --python-exit-code 1 -P "$script"; }
stage() { script="$1"; blend; }
export PYTHONPATH="$root/Detail/Overlap:$root/Detail/Contacts"
unset SORGHUM_VARIANT
compile() { clang++ -std=c++17 -O3 -dynamiclib "$1.cpp" -o "$1.dylib"; }
case "${1:-base}" in
detailed)
    for step in heads pack contacts wind leaves rover surface motion; do
        echo "Running $step"
        bash "$root/run.sh" "$step"
    done
    "$P" compare.py
    ;;
base)
    "$P" Rebuild/design.py
    stage Rebuild/build_field.py
    script=Rebuild/verify_field.py
    blend "Rebuilt/Sorghum Field.blend"
    ;;
heads)
    stage Detail/build.py
    stage Detail/Revision/revise.py
    stage Detail/Overlap/extract.py
    ;;
pack)
    compile Detail/Overlap/intersect
    compile Detail/Packing/solve
    "$P" Detail/Packing/pack.py
    stage Detail/Packing/apply.py
    stage Detail/Packing/extract.py
    "$P" Detail/Packing/test.py
    "$P" Detail/Packing/verify.py
    ;;
contacts)
    compile Detail/Contacts/contact
    mkdir -p Detail/Contacts/Fitted
    stage Detail/Contacts/export.py
    "$P" Detail/Contacts/contacts.py
    stage Detail/Contacts/fit.py
    stage Detail/Contacts/export_fit.py
    SORGHUM_VARIANT=Fitted "$P" Detail/Contacts/contacts.py
    ;;
wind)
    compile Detail/Wind/leaf
    "$P" Detail/Wind/response.py
    stage Detail/Wind/bake.py
    stage Detail/Wind/measure.py
    "$P" Detail/Wind/leaf.py
    "$P" Detail/Wind/check.py
    ;;
leaves)
    compile Detail/Leaves/bend
    "$P" Detail/Leaves/solve.py
    "$P" Detail/Leaves/sample.py
    for pass in initial guarded; do
        if [[ "$pass" == guarded ]]; then
            "$P" Detail/Leaves/guard.py
            "$B" -b --factory-startup --disable-autoexec -t "${THREADS:-2}" --python-exit-code 1 -P Detail/Leaves/build.py -- --guarded
        else
            stage Detail/Leaves/build.py
        fi
        stage Detail/Leaves/extract.py
        "$P" Detail/Leaves/audit.py 0 1
    done
    ;;
rover)
    "$P" Rover/Contact/prepare.py
    (cd Rover/Contact && RATE=96 node trial.js)
    stage Rover/Contact/build.py
    ;;
surface)
    for dir in Foliage Anatomy Detail Variation; do stage "Production/$dir/build.py"; done
    stage Production/Variation/verify.py
    ;;
motion)
    for dir in Variation Flex; do
        if [[ "$dir" == Flex ]]; then stage Production/Flex/flex.py; fi
        stage "Production/$dir/wind.py"
        (cd "Production/$dir" && RATE=96 node trial.js)
        stage "Production/$dir/bake.py"
        stage "Production/$dir/clearance.py"
    done
    stage Production/Flex/check.py
    ;;
*) echo "Choose base, detailed, heads, pack, contacts, wind, leaves, rover, surface or motion" >&2; exit 2 ;;
esac
