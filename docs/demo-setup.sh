#!/bin/sh
# Builds the throwaway project docs/demo.tape records against.
#
# It makes /tmp/runtest-demo holding a `Makefile` whose `test` target prints a
# believable three-suite run and exits 1, plus a stand-in `taskpolicy` that prints
# the policy it was handed and then execs the command. On macOS the real
# /usr/bin/taskpolicy does exactly that; the stand-in only exists because this
# recording is made on Linux. It also copies bin/runtest in, so `runtest` on PATH
# is this build and not some other install.
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
demo=${1-/tmp/runtest-demo}
marker=.runtest-demo

refuse() {
  printf 'demo-setup: refusing to use %s: %s\n' "$demo" "$1" >&2
  exit 1
}

while [ "$demo" != "/" ] && [ "${demo%/}" != "$demo" ]; do
  demo=${demo%/}
done

case "$demo" in
  "" | "/" | "." | "..")
    refuse "unsafe demo directory"
    ;;
  -*)
    refuse "unsafe demo directory name"
    ;;
esac

if [ -n "${HOME:-}" ]; then
  home=${HOME}
  while [ "$home" != "/" ] && [ "${home%/}" != "$home" ]; do
    home=${home%/}
  done
  if [ -n "$home" ] && [ "$demo" = "$home" ]; then
    refuse "refusing to replace the home directory"
  fi
fi

if [ -e "$demo" ] || [ -L "$demo" ]; then
  if [ -L "$demo" ] || [ ! -d "$demo" ]; then
    refuse "existing path is not a directory"
  fi
  resolved=$(CDPATH= cd -- "$demo" && pwd -P)
  if [ "$resolved" = "/" ] || [ "$resolved" = "." ] || [ "$resolved" = ".." ]; then
    refuse "unsafe demo directory"
  fi
  if [ -n "${HOME:-}" ]; then
    resolved_home=$(CDPATH= cd -- "$HOME" 2>/dev/null && pwd -P) || resolved_home=
    if [ -n "$resolved_home" ] && [ "$resolved" = "$resolved_home" ]; then
      refuse "refusing to replace the home directory"
    fi
  fi
  if [ ! -f "$demo/$marker" ]; then
    refuse "existing directory has no $marker marker"
  fi
  rm -rf -- "$demo"
fi

mkdir -p -- "$demo"
: > "$demo/$marker"
cp "$root/bin/runtest" "$demo/runtest"

cat > "$demo/taskpolicy" <<'STANDIN'
#!/bin/sh
printf '[taskpolicy] %s\n' "$1"
shift
exec "$@"
STANDIN
chmod +x "$demo/taskpolicy"

cat > "$demo/Makefile" <<'MAKEFILE'
test:
	@printf 'PASS  auth   1.20s\n'
	@sleep 1
	@printf 'PASS  cart   0.83s\n'
	@sleep 1
	@printf 'FAIL  feeds  expected 3, got 2\n'
	@exit 1
MAKEFILE

echo "demo project ready in $demo"
