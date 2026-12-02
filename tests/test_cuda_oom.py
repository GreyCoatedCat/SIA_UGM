"""Regresi: kegagalan alokasi VRAM tidak boleh merusak pencarian berikutnya atau membocorkan memori GPU.

Tes yang menahan VRAM dilewati bila GPU sedang dipakai (mis. demo menyala) agar tidak mengganggunya.
"""

import mmap

import numpy as np
import pytest

rag_hpc = pytest.importorskip("rag_hpc", reason="modul C++ belum dibangun (bash cpp/build.sh)")
torch = pytest.importorskip("torch")
pytestmark = [
    pytest.mark.gpu,
    pytest.mark.skipif(rag_hpc.cuda_device_count() == 0, reason="tidak ada GPU CUDA"),
]

D, MIB = 384, 1 << 20
MAP_NORESERVE = 0x4000  # Linux


def _virtual(n: int) -> np.ndarray:
    """Matriks nol [n, D] virtual: halaman yang tidak ditulis tidak memakai RAM."""
    m = mmap.mmap(-1, n * D * 4, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS | MAP_NORESERVE)
    return np.frombuffer(m, dtype=np.float32).reshape(n, D)


def _unit(n: int, seed: int = 0) -> np.ndarray:
    x = np.random.default_rng(seed).standard_normal((n, D)).astype(np.float32)
    return x / np.linalg.norm(x, axis=1, keepdims=True)


@pytest.fixture
def idle_gpu():
    torch.cuda.empty_cache()
    free, total = torch.cuda.mem_get_info()
    if free < 0.7 * total:
        pytest.skip(f"GPU sedang dipakai ({free / 2**30:.1f} dari {total / 2**30:.1f} GB bebas); matikan demo dulu")
    yield
    torch.cuda.empty_cache()


def _hold(leave_mib: int):
    """Tahan VRAM sampai tersisa leave_mib (tidak pernah sampai nol: desktop memakai GPU yang sama)."""
    torch.cuda.empty_cache()
    free = torch.cuda.mem_get_info()[0]
    return torch.empty(max(0, free - leave_mib * MIB), dtype=torch.uint8, device="cuda")


def test_failed_construction_does_not_poison_other_index():
    E = _unit(5_000)
    index = rag_hpc.CudaTopK(E, fp16=True, device=0)
    ref = index.search(E[:1], 5)[0].tolist()
    n_too_big = torch.cuda.mem_get_info()[1] // (D * 4) + 100_000  # FP32 melebihi total VRAM
    with pytest.raises(RuntimeError, match="out of memory"):
        rag_hpc.CudaTopK(_virtual(n_too_big), fp16=False, device=0)
    assert index.search(E[:1], 5)[0].tolist() == ref  # thread yang sama, langsung sesudah OOM


def test_failed_construction_does_not_leak(idle_gpu):
    E = np.zeros((100_000, D), np.float32)
    E[:, 0] = 1
    keep = rag_hpc.CudaTopK(E[:1000], fp16=True, device=0)  # konteks CUDA sudah aktif sebelum diukur
    for leave in range(120, 260, 10):  # cari titik: matriks (73 MiB) muat, staging (64 MiB) tidak
        hold = _hold(leave)
        before = torch.cuda.mem_get_info()[0]
        try:
            rag_hpc.CudaTopK(E, fp16=True, device=0)
            msg = ""
        except RuntimeError as exc:
            msg = str(exc)
        leaked = (before - torch.cuda.mem_get_info()[0]) / MIB
        del hold
        if "staging" in msg:
            assert leaked < 32, f"bocor {leaked:.0f} MiB"
            break
    else:
        pytest.skip("titik gagal di alokasi staging tidak tercapai")
    assert keep.size == 1000


def test_failed_regrow_keeps_index_usable(idle_gpu):
    index = rag_hpc.CudaTopK(_virtual(2_000_000), fp16=True, device=0)
    Q = _unit(16, 1)
    index.search(Q[:1], 5)
    hold = _hold(70)  # skor batch 16 butuh 122 MiB
    with pytest.raises(RuntimeError, match="out of memory"):
        index.search(Q, 5)
    del hold
    torch.cuda.empty_cache()
    assert index.search(Q[:1], 5)[0].shape == (1, 5)
    assert index.search(Q, 5)[0].shape == (16, 5)
