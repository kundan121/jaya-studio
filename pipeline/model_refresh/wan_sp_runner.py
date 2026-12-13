"""JAY-62: run the official Wan2.2 generate.py (WSL distro studio-sp, /opt/Wan2.2, pinned) for the sequence-parallel
(Ulysses + FSDP) test without flash-attn: flash_attention is replaced by a PyTorch SDPA equivalent with the same
varlen semantics (keys past k_lens are dropped, query rows past q_lens are zero). The repo itself is not modified.
Prints wall time and per-rank peak CUDA memory as one JSON line per rank (prefix SPSTAT).
usage (inside WSL): torchrun --nproc_per_node=2 wan_sp_runner.py <generate.py args...>"""
import json, os, runpy, sys, time
sys.path.insert(0, '/opt/Wan2.2')
import importlib.abc, importlib.machinery, importlib.util, types
# The wan package imports the animate and speech-to-video pipelines at load time. Their extra packages (decord, librosa,
# soundfile, ...) are never called by i2v, so missing ones are stubbed instead of installed.
OPTIONAL = {'decord', 'librosa', 'soundfile', 'pyloudnorm', 'onnxruntime', 'peft', 'sam2', 'moviepy', 'cosyvoice'}


class _Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith('__'): raise AttributeError(name)
        return _Stub(f'{self.__name__}.{name}')
    def __call__(self, *a, **k): raise RuntimeError(f'{self.__name__} is a JAY-62 stub (not installed)')


class _StubFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path, target=None):
        top = name.split('.')[0]
        if top in OPTIONAL and importlib.machinery.PathFinder.find_spec(top) is None:
            return importlib.machinery.ModuleSpec(name, self, is_package=True)
        return None
    def create_module(self, spec): m = _Stub(spec.name); m.__path__ = []; return m
    def exec_module(self, module): pass


sys.meta_path.append(_StubFinder())
STUBBED = sorted(n for n in OPTIONAL if importlib.machinery.PathFinder.find_spec(n) is None)
import torch
import torch.nn.functional as F
import wan.modules.attention as A
import wan.modules.model as M
import wan.distributed.ulysses as U


def sdpa_attention(q, k, v, q_lens=None, k_lens=None, dropout_p=0., softmax_scale=None, q_scale=None, causal=False,
                   window_size=(-1, -1), deterministic=False, dtype=torch.bfloat16, version=None):
    assert window_size == (-1, -1) or tuple(window_size) == (-1, -1), 'sliding window not supported by the SDPA shim'
    out_dtype = q.dtype
    half = lambda x: x if x.dtype in (torch.float16, torch.bfloat16) else x.to(dtype)
    q, k, v = half(q), half(k), half(v)
    if q_scale is not None:
        q = q * q_scale
    b, lq = q.shape[:2]
    outs = []
    for i in range(b):
        kl = int(k_lens[i]) if k_lens is not None else k.shape[1]
        ql = int(q_lens[i]) if q_lens is not None else lq
        qi = q[i:i + 1, :ql].transpose(1, 2)
        ki = k[i:i + 1, :kl].transpose(1, 2)
        vi = v[i:i + 1, :kl].transpose(1, 2)
        if ki.shape[1] != qi.shape[1]:  # GQA: repeat kv heads
            r = qi.shape[1] // ki.shape[1]
            ki, vi = ki.repeat_interleave(r, 1), vi.repeat_interleave(r, 1)
        o = F.scaled_dot_product_attention(qi, ki, vi, dropout_p=dropout_p, is_causal=causal, scale=softmax_scale)
        o = o.transpose(1, 2)
        if ql < lq:
            o = torch.cat([o, o.new_zeros(1, lq - ql, *o.shape[2:])], 1)
        outs.append(o)
    return torch.cat(outs, 0).to(out_dtype)


for mod in (A, M, U):
    mod.flash_attention = sdpa_attention

t0 = time.time()
sys.argv = ['/opt/Wan2.2/generate.py'] + sys.argv[1:]
os.chdir('/opt/Wan2.2')
try:
    runpy.run_path('/opt/Wan2.2/generate.py', run_name='__main__')
finally:
    rank = int(os.environ.get('RANK', 0))
    stat = {'rank': rank, 'wall_s': round(time.time() - t0, 1)}
    if torch.cuda.is_available():
        stat['peak_alloc_mb'] = round(torch.cuda.max_memory_allocated() / 2**20)
        stat['peak_reserved_mb'] = round(torch.cuda.max_memory_reserved() / 2**20)
    print('SPSTAT ' + json.dumps(stat), flush=True)
