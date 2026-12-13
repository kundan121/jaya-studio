#!/bin/bash
# JAY-62: import-only check of the SP runner (no GPU work): loads the shim and the wan package, then exits.
source /opt/sp/bin/activate
cd /opt/Wan2.2
python - <<'EOF'
import runpy, sys
sys.argv = ['x']
src = open('/mnt/d/youtube_channel/pipeline/model_refresh/wan_sp_runner.py').read().split('t0 = time.time()')[0]
exec(compile(src, 'wan_sp_runner_head', 'exec'))
import wan, wan.image2video
print('IMPORT_OK stubbed:', STUBBED)
EOF
