# SPDX-License-Identifier: AGPL-3.0-only
#
# When SSH'ing into a device running Sxmo + dwm, sxmo_init.sh's
# `_sxmo_is_running` test does `DISPLAY=:0 xrandr` to detect dwm.
# That requires X authority, which SSH doesn't propagate. Without
# it, the check prints "Sxmo is not running" even though dwm is
# alive.
#
# Pull the auth path from the live `xinit -auth ...` cmdline of
# the running session. Falling back to the most recent
# /home/user/.serverauth.* covers cases where xinit is gone but
# its X server is still up.

if [ -n "$SSH_CONNECTION" ] && [ -z "$XAUTHORITY" ]; then
	auth=""
	for pidfile in /proc/[0-9]*/cmdline; do
		# cmdline uses NUL separators; convert to spaces
		c=$(tr '\0' ' ' < "$pidfile" 2>/dev/null) || continue
		case "$c" in
		*"xinit "*"-auth /home/user/.serverauth."*)
			# extract the value after "-auth "
			a=${c#*-auth }
			a=${a%% *}
			[ -r "$a" ] && auth=$a && break
			;;
		esac
	done

	if [ -z "$auth" ]; then
		# Fallback: pick the newest .serverauth.* by mtime.
		# `ls -t` lists newest first.
		for f in $(ls -t /home/user/.serverauth.* 2>/dev/null); do
			[ -r "$f" ] && auth=$f && break
		done
	fi

	if [ -n "$auth" ]; then
		export XAUTHORITY="$auth"
		export DISPLAY=:0
	fi
fi
