# Source this to use the bench's isolated OpenCode by hand: its own config, data, state and cache; none of your own
# settings, sessions or Claude Code skills. Same environment as harness/drivers/opencode.py.
_MB="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../.." && pwd)"
OCH="$_MB/work/opencode-home"
export XDG_CONFIG_HOME="$OCH/config" XDG_DATA_HOME="$OCH/data" XDG_STATE_HOME="$OCH/state" XDG_CACHE_HOME="$OCH/cache"
export OPENCODE_CONFIG="$_MB/harness/opencode/opencode.json" OPENCODE_DISABLE_AUTOUPDATE=1 OPENCODE_DISABLE_CLAUDE_CODE=1 \
       OPENCODE_DISABLE_MODELS_FETCH=1 OPENCODE_DISABLE_FREE_MODELS=1 OPENCODE_DISABLE_PROJECT_CONFIG=1
export MACBENCH_LOCAL_API_KEY="${MACBENCH_LOCAL_API_KEY:-local}"
OC="$_MB/tools/opencode-2.4.4/opencode"
