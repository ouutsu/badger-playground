#!/bin/bash
# Guest: put the playground and the crates it uses side by side as packages of Rattle's own workspace, from copies, so the
# checked library there is reused. For the other scripts: `. tools/build.sh`, then `lay_out DIR` and `build TARGET...`.
# The other repos are looked for next to this one, or where BADGER_MATH, BADGER_SOFTRENDER, BADGER_WINDOW, BADGER_ECS and
# BADGER_CORE say.
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd) || exit 2
rattle=${RATTLE_DIR:-/opt/badger/rattle/rattle}
math=${BADGER_MATH:-$repo/../badger-math} softrender=${BADGER_SOFTRENDER:-$repo/../badger-softrender}
window=${BADGER_WINDOW:-$repo/../badger-window} ecs=${BADGER_ECS:-$repo/../badger-ecs} core=${BADGER_CORE:-$repo/../badger-core}
overlay=$(mktemp -d); trap 'rm -rf "$overlay"' EXIT

copy_crate() { # FROM NAME
  mkdir "$overlay/$2" || return
  local part
  for part in BUILD.bazel src specs proofs lemmas; do
    if [ -e "$1/$part" ]; then cp -r "$1/$part" "$overlay/$2" || return; fi
  done
}

lay_out() { # the cube's own files are in $1/cube and $1/app
  copy_crate "$math" badger_math && copy_crate "$softrender" badger_softrender && copy_crate "$1/cube" badger_cube &&
    copy_crate "$window" badger_window && copy_crate "$window/shell" badger_window_shell && copy_crate "$1/app" badger_cube_app
}

lay_out_swarm() { # the swarm's own files are in $1/swarm and $1/swarm_app
  copy_crate "$math" badger_math && copy_crate "$ecs" badger_ecs && copy_crate "$core" badger_core &&
    copy_crate "$window" badger_window && copy_crate "$window/shell" badger_window_shell &&
    copy_crate "$1/swarm" badger_swarm && copy_crate "$1/swarm_app" badger_swarm_app
}

build() { (cd "$rattle" && bazel build --package_path="%workspace%:$overlay" --symlink_prefix=/ --noshow_progress "$@"); }

take_program() { # TARGET_DIR TO: copies a built program out of Bazel's folder
  local bin
  bin=$(cd "$rattle" && bazel info --package_path="%workspace%:$overlay" --symlink_prefix=/ bazel-bin 2>/dev/null) &&
    install -m 755 "$bin/$1/$1" "$2"
}

split_hash() { sha256sum | cut -c1-64 | sed 's/....../&-/g'; }
