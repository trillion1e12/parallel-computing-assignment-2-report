"""Vẽ các hình của Bài tập 2 từ số liệu benchmark trong repo mã nguồn.

Cách dùng:
    python images/exercise-2/plot_figures.py <.../Assignment-2-Concurrent-Set/results>

Mỗi điểm là trung vị của 3 lần đo, dải mờ là khoảng min-max. Hình xuất dạng PDF
(vector), bề ngang bằng bề rộng văn bản nên cỡ chữ in ra đúng như khai báo.
"""

import csv
import os
import statistics
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
TEXT_WIDTH_IN = 5.8
THREADS = [1, 2, 4, 6, 8, 12, 16]
INK, INK_2, GRID, AXIS = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7"

# Màu gắn với biến thể, giữ nguyên ở mọi hình; marker là kênh phân biệt thứ hai.
STYLE = {
    "coarse": ("#2a78d6", "o", "Coarse"),
    "coarse_rw": ("#eb6834", "D", "Coarse (RW lock)"),
    "fine": ("#1baf7a", "s", "Fine-grained"),
    "optimistic": ("#eda100", "^", "Optimistic"),
    "lazy": ("#e87ba4", "v", "Lazy"),
}

plt.rcParams.update({
    "font.family": ["DejaVu Sans"], "font.size": 7, "axes.titlesize": 7.5, "axes.titlecolor": INK,
    "axes.labelcolor": INK_2, "axes.edgecolor": AXIS, "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "legend.labelcolor": INK, "pdf.fonttype": 42,
})


def load(results):
    runs = defaultdict(list)
    for platform in ("linux-wsl2", "windows11-mingw"):
        with open(os.path.join(results, f"bench_{platform}.csv"), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["retry_backoff"] == "0":
                    runs[platform, r["mix"], int(r["range"]), r["variant"], r["lock"],
                         int(r["threads"])].append(float(r["mops"]))
    return runs


def draw(ax, runs, platform, mix, rng, variant, lock, dashed=False):
    color, marker, _ = STYLE[variant]
    if variant == "coarse_rw":
        lock = "shared_mutex"
    values = [runs[platform, mix, rng, variant, lock, t] for t in THREADS]
    ax.fill_between(THREADS, [min(v) for v in values], [max(v) for v in values], color=color, alpha=0.15, lw=0)
    ax.plot(THREADS, [statistics.median(v) for v in values], color=color, marker=marker, lw=1.4, ms=3.6,
            mec="white", mew=0.5, ls=(0, (3, 1.6)) if dashed else "-")


def finish(fig, axes, handles, path, rows_bottom, top, ncol):
    for ax in axes:
        ax.set_xticks(THREADS)
        ax.set_xticklabels([str(t) for t in THREADS])
        ax.tick_params(length=0, pad=2)
    for ax in rows_bottom:
        ax.set_xlabel("số luồng")
    fig.legend(handles=handles, loc="upper center", ncol=ncol, bbox_to_anchor=(0.5, 1.0), handlelength=2.4,
               columnspacing=1.3)
    fig.tight_layout(rect=(0, 0, 1, top), w_pad=0.9, h_pad=0.9)
    fig.savefig(os.path.join(OUT, path))
    plt.close(fig)
    print("wrote", path)


def line_handle(variant):
    color, marker, label = STYLE[variant]
    return Line2D([], [], color=color, marker=marker, lw=1.4, ms=4, mec="white", mew=0.5, label=label)


def fig_set(runs, platform, path):
    mixes = [("90/5/5", "đọc nhiều 90/5/5"), ("50/25/25", "cân bằng 50/25/25"), ("0/50/50", "chỉ ghi 0/50/50")]
    fig, axes = plt.subplots(2, 3, figsize=(TEXT_WIDTH_IN, 3.9))
    for i, rng in enumerate((64, 1024)):
        for j, (mix, title) in enumerate(mixes):
            ax = axes[i][j]
            for v in STYLE:
                draw(ax, runs, platform, mix, rng, v, "ttas")
            ax.set_title(f"{title}, ~{rng // 2} phần tử")
            ax.set_ylim(bottom=0)
        axes[i][0].set_ylabel("thông lượng (Mops/s)")
    finish(fig, axes.flat, [line_handle(v) for v in STYLE], path, axes[1], 0.94, 5)


def fig_hold(runs):
    variants = ["coarse", "fine", "optimistic", "lazy"]
    fig, axes = plt.subplots(1, 2, figsize=(TEXT_WIDTH_IN, 2.15))
    for ax, rng in zip(axes, (64, 1024)):
        for v in variants:
            draw(ax, runs, "linux-wsl2", "hold", rng, v, "ttas")
        ax.set_title(f"~{rng // 2} phần tử")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("thông lượng (Mops/s)")
    finish(fig, axes, [line_handle(v) for v in variants], "hold_linux_ttas.pdf", axes, 0.90, 4)


def fig_locks(runs):
    variants = ["coarse", "fine", "lazy"]
    fig, axes = plt.subplots(1, 2, figsize=(TEXT_WIDTH_IN, 2.5), sharey=True)
    for ax, (platform, title) in zip(axes, (("linux-wsl2", "Linux (WSL2)"), ("windows11-mingw", "Windows 11 (MinGW)"))):
        for v in variants:
            draw(ax, runs, platform, "90/5/5", 1024, v, "ttas")
            draw(ax, runs, platform, "90/5/5", 1024, v, "mutex", dashed=True)
        ax.set_title(title)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:g}"))
        ax.minorticks_off()
    axes[0].set_ylabel("thông lượng (Mops/s, thang log)")
    handles = [line_handle(v) for v in variants] + [
        Line2D([], [], color=INK_2, lw=1.4, label="TTAS"),
        Line2D([], [], color=INK_2, lw=1.4, ls=(0, (3, 1.6)), label="std::mutex"),
    ]
    finish(fig, axes, handles, "locks_linux_windows.pdf", axes, 0.91, 5)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data = load(sys.argv[1])
    fig_set(data, "linux-wsl2", "set_linux_ttas.pdf")
    fig_set(data, "windows11-mingw", "set_windows_ttas.pdf")
    fig_hold(data)
    fig_locks(data)
