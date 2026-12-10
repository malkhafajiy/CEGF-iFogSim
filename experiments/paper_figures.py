"""Publication figures for the paper, redrawn from the saved pipeline results (no simulation is run).

Each figure is drawn at the size it is printed in the paper (text width 6.1 in), so the font sizes below are the
sizes a reader sees. White background, no titles (captions live in LaTeX), PNG only (300 dpi).

Inputs : dataset/greenhouse_challenge_2019/trace/ (trace + metadata), results/02_policy_validation/, results/03_simulation/raw/
Output : experiments/paper/figures/  (or the folder given as the first argument)

  workload_a_streams.png  workload_b_time.png  workload_c_entropy.png  workload_d_threshold.png  workload_e_sensors.png
  policy_validation_jobs.png  policy_validation_data.png
  fig1_data_flow_real_trace.png  fig2_entropy_threshold.png  fig3_job_distribution.png  fig4_threshold_sensitivity.png  fig5_policy_change.png

Run from the repository root:   python experiments/paper_figures.py [out_dir]
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
TRACE_DIR = os.path.join(ROOT, "dataset", "greenhouse_challenge_2019", "trace")
D2 = os.path.join(ROOT, "results", "02_policy_validation")
RAW = os.path.join(ROOT, "results", "03_simulation", "raw")

BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
INK, INK2, GRID = "#111111", "#444444", "#dddddd"
FULL, HALF = 6.1, 3.0           # printed widths in inches (full text width, half of it)

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.edgecolor": "#888888", "axes.linewidth": 0.7, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "legend.frameon": False, "lines.linewidth": 1.6, "lines.markersize": 4.5,
})
VARIANTS = [("UG", "Ungoverned (plain MQTT)"), ("SS", "All-HTTPS"), ("CEGF03", "CEGF θ = 0.3"), ("CEGF01", "CEGF θ = 0.1")]
VCOL = {"UG": ORANGE, "SS": YELLOW, "CEGF03": BLUE, "CEGF01": AQUA}
T95 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 8: 2.31, 10: 2.26, 15: 2.14, 20: 2.09, 30: 2.05}


def ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 2:
        return (x.mean() if len(x) else np.nan), 0.0
    k = max(k for k in T95 if k <= len(x) - 1)
    return x.mean(), T95[k] * x.std(ddof=1) / np.sqrt(len(x))


def save(fig, out, name):
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, name + ".png")
    fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print("  figure:", os.path.relpath(p, ROOT), flush=True)


# ============================================================ workload (5 separate panels)
def workload(out):
    tr = pd.read_csv(os.path.join(TRACE_DIR, "trace.csv"))
    meta = json.load(open(os.path.join(TRACE_DIR, "trace_meta.json")))
    kind = lambda c: ("substrate water content" if c.startswith("WC") else "substrate EC" if c.startswith("EC")
                      else "substrate temperature" if c.startswith("t_slab") else "greenhouse climate")
    tr["kind"] = tr.channel.map(kind)
    sz = (HALF, 2.25)

    # (a) example streams
    fig, a = plt.subplots(figsize=sz)
    ex = [("WC_slab1", "water content"), ("t_slab1", "substrate temp."), ("EC_slab1", "substrate EC"), ("Tair", "air temperature")]
    for (ch, lab), col in zip(ex, (BLUE, ORANGE, AQUA, MAGENTA)):
        d = tr[tr.channel == ch]; d = d[d.stream_id == d.stream_id.iloc[0]]
        z = (d.value - d.value.mean()) / (d.value.std() + 1e-9)
        a.plot(d.t_ms / 60000, z, color=col, lw=1.1, label=lab)
        u = d.useful == 1
        a.scatter(d.t_ms[u] / 60000, z[u], s=14, color=col, edgecolor="white", linewidth=0.5, zorder=3)
    a.set_xlabel("simulated time (min)"); a.set_ylabel("z-scored value")
    a.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.28), handlelength=1.4, columnspacing=1.0)
    save(fig, out, "workload_a_streams")

    # (b) useful share and entropy over time
    fig, a = plt.subplots(figsize=sz)
    b = (tr.t_ms // 300000).astype(int)
    g = tr.groupby(b).agg(useful=("useful", "mean"), entropy=("entropy", "mean"))
    a.bar(g.index * 5 + 2.5, 100 * g.useful, 4.2, color=BLUE, label="useful readings (%)")
    a.plot(g.index * 5 + 2.5, 100 * g.entropy, color=ORANGE, marker="o", label="mean entropy × 100")
    sun = (meta["sunrise_hour"] - meta["real_start_hour"]) * 3600 / meta["params"]["speedup"] / 60
    if 0 < sun < meta["sim_horizon_s"] / 60:
        a.axvline(sun, color=INK2, ls=":", lw=1.1)
        a.text(sun + 0.6, a.get_ylim()[1] * 0.9, "sunrise", fontsize=8, color=INK2)
    a.set_xlabel("simulated time (min)"); a.set_ylabel("%")
    a.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.2), handlelength=1.4, columnspacing=1.0)
    save(fig, out, "workload_b_time")

    # (c) entropy distribution
    fig, a = plt.subplots(figsize=sz)
    bins = np.linspace(0, 1, 26)
    a.hist(tr.entropy[tr.useful == 0], bins, color=ORANGE, alpha=0.75, label="other")
    a.hist(tr.entropy[tr.useful == 1], bins, color=BLUE, alpha=0.75, label="useful")
    a.set_yscale("log"); a.set_xlabel("entropy score $H$"); a.set_ylabel("readings (log scale)")
    a.legend(loc="upper right")
    a.text(0.98, 0.62, f"AUC = {meta['auc_entropy_vs_useful']:.2f}", transform=a.transAxes, ha="right", fontsize=8, color=INK2)
    save(fig, out, "workload_c_entropy")

    # (d) what a threshold keeps (trace only)
    fig, a = plt.subplots(figsize=sz)
    th = sorted(meta["theta_sweep"], key=float); x = [float(t) for t in th]
    a.plot(x, [100 * meta["theta_sweep"][t]["recall"] for t in th], color=BLUE, marker="o", label="useful readings kept")
    a.plot(x, [100 * meta["theta_sweep"][t]["forwarded"] for t in th], color=ORANGE, marker="s", label="readings forwarded")
    a.set_xlabel("entropy threshold θ"); a.set_ylabel("%"); a.set_ylim(0, 105)
    a.legend(loc="upper right")
    save(fig, out, "workload_d_threshold")

    # (e) useful share per sensor type
    fig, a = plt.subplots(figsize=sz)
    by = tr.groupby("kind").agg(streams=("stream_id", "nunique"), useful=("useful", "mean")).reset_index().sort_values("useful")
    a.barh(by.kind.str.replace("substrate ", "substrate\n"), 100 * by.useful, color=AQUA, height=0.6)
    for i, (v, s) in enumerate(zip(by.useful, by.streams)):
        a.text(100 * v + 0.4, i, f"{100 * v:.0f} %  ({s} streams)", va="center", fontsize=8)
    a.set_xlabel("useful readings (%)"); a.set_xlim(0, 100 * by.useful.max() * 1.75); a.grid(axis="y", visible=False)
    save(fig, out, "workload_e_sensors")


# ============================================================ policy validation (2 files)
def policy_validation(out):
    cases = pd.read_csv(os.path.join(D2, "oval_vs_simulator_decisions.csv"))
    pv = json.load(open(os.path.join(D2, "policy_validation.json")))
    rec = cases[cases.policy == "job_recipient"].copy()
    for c in ("critical", "confidential"):
        rec[c] = rec[c].astype(str).str.lower() == "true"
    av = sorted(rec.availability.astype(float).unique()); tr = sorted(rec.trust.astype(float).unique())
    cmap = matplotlib.colors.ListedColormap([ORANGE, BLUE])
    combos = [(True, False, "critical"), (False, True, "confidential"), (True, True, "critical and confidential"), (False, False, "neither")]
    fig, axs = plt.subplots(2, 2, figsize=(FULL, 4.9), sharex=True, sharey=True)
    for a, (cr, cf, title) in zip(axs.ravel(), combos):
        d = rec[(rec.critical == cr) & (rec.confidential == cf)]
        M = np.zeros((len(av), len(tr))); X = np.zeros_like(M)
        for _, r in d.iterrows():
            i, j = av.index(float(r.availability)), tr.index(float(r.trust))
            M[i, j] = bool(r.oval); X[i, j] = r.oval != r.simulator
        a.imshow(M, cmap=cmap, vmin=0, vmax=1, aspect="auto", origin="lower")
        a.axhline(av.index(pv["alpha"]) - 0.5, color="white", lw=1.6); a.axvline(tr.index(pv["tau"]) - 0.5, color="white", lw=1.6)
        for i, j in zip(*np.where(X > 0)):
            a.text(j, i, "×", ha="center", va="center", color="white", fontweight="bold")
        a.set_xticks(range(len(tr))); a.set_xticklabels([f"{t:g}" for t in tr], fontsize=7, rotation=45)
        a.set_yticks(range(len(av))); a.set_yticklabels([f"{x:g}" for x in av], fontsize=7)
        a.grid(False); a.set_title(f"{title} job", loc="left", fontsize=9)
    for a in axs[1]: a.set_xlabel("recipient trust")
    for a in axs[:, 0]: a.set_ylabel("recipient availability")
    h = [matplotlib.patches.Patch(color=BLUE, label="move permitted"), matplotlib.patches.Patch(color=ORANGE, label="move prohibited")]
    fig.legend(handles=h, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(h_pad=1.2, w_pad=1.0)
    save(fig, out, "policy_validation_jobs")

    fig, a = plt.subplots(figsize=(HALF, 2.0))
    en = cases[cases.policy == "entropy"].copy(); en["entropy"] = en.entropy.astype(float); en = en.sort_values("entropy")
    a.step(en.entropy, en.oval.astype(int), where="post", color=BLUE, lw=2, label="OVAL")
    a.scatter(en.entropy, en.simulator.astype(int) * 0.94 + 0.03, color=ORANGE, marker="+", s=60, zorder=3, label="simulator")
    a.axvline(pv["theta"], color=INK2, ls=":", lw=1.1); a.text(pv["theta"] + 0.02, 0.45, f"θ = {pv['theta']}", fontsize=8, color=INK2)
    a.set_xlabel("entropy of the reading $H$"); a.set_yticks([0, 1]); a.set_yticklabels(["not selected", "selected"]); a.set_ylim(-0.15, 1.2)
    a.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.25))
    save(fig, out, "policy_validation_data")


# ============================================================ simulation figures
def fig1(out):
    e1 = pd.read_csv(os.path.join(RAW, "e1_modes_real_trace.csv"))
    panels = [("TUDR", "useful items on time (%)", 100, "{:.0f}"), ("recall_read", "useful readings sent (%)", 100, "{:.0f}"),
              ("uplink_MB", "uplink traffic (MB/h)", 1, "{:.1f}")]
    fig, axs = plt.subplots(1, 3, figsize=(FULL, 2.55))
    for a, (col, yl, mult, fmt) in zip(axs, panels):
        top = 0
        for j, cam in enumerate((1.0, 1.5)):
            for i, (v, lab) in enumerate(VARIANTS):
                m, e = ci(e1[(e1.variant == v) & (e1.cam == cam)][col] * mult)
                x = j * 5.4 + i
                a.bar(x, m, 0.9, color=VCOL[v], label=lab if j == 0 else None)
                a.errorbar(x, m, e, color=INK, lw=0.8, capsize=1.5)
                a.text(x, m + e + (1.5 if mult == 100 else 0.4), fmt.format(m), ha="center", va="bottom", fontsize=7, rotation=90)
                top = max(top, m + e)
        a.set_xticks([1.5, 6.9]); a.set_xticklabels(["12 cameras", "18 cameras"]); a.set_ylabel(yl); a.grid(axis="x", visible=False)
        a.set_ylim(0, 125 if mult == 100 else top * 1.3)
    fig.legend(*axs[0].get_legend_handles_labels(), loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.08), handlelength=1.2, columnspacing=1.2)
    fig.tight_layout(w_pad=1.2)
    save(fig, out, "fig1_data_flow_real_trace")


def fig2(out):
    e1t = pd.read_csv(os.path.join(RAW, "e1_theta_sweep.csv"))
    fig, axs = plt.subplots(1, 3, figsize=(FULL, 2.3))
    for w, c, ls, mk, lab in (("real trace", BLUE, "-", "o", "real trace"), ("synthetic", ORANGE, "--", "s", "synthetic readings")):
        g = e1t[e1t.workload == w].groupby("theta")
        r, v = 100 * g.recall_read.mean(), 100 * g.volume_sel_read.mean()
        axs[0].plot(r.index, r, color=c, ls=ls, marker=mk, label=lab)
        axs[1].plot(v.index, v, color=c, ls=ls, marker=mk)
        axs[2].plot(v, r, color=c, ls=ls, marker=mk)
    for a, (x, y) in zip(axs, [("entropy threshold θ", "useful readings sent (%)"), ("entropy threshold θ", "readings sent (%)"), ("readings sent (%)", "useful readings sent (%)")]):
        a.set_xlabel(x); a.set_ylabel(y); a.set_ylim(0, 105)
    axs[2].set_xlim(0, 105); axs[2].plot([0, 100], [0, 100], color=INK2, ls=":", lw=1)
    axs[2].text(58, 44, "random", fontsize=8, color=INK2, rotation=38)
    fig.legend(*axs[0].get_legend_handles_labels(), loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout(w_pad=1.2)
    save(fig, out, "fig2_entropy_threshold")


def fig3(out):
    e2 = pd.read_csv(os.path.join(RAW, "e2_jobs_vs_load.csv"))
    PC = {"cegf": (BLUE, "o", "CEGF"), "greedy": (ORANGE, "s", "Greedy"), "random": (AQUA, "^", "Random"),
          "static": (YELLOW, "D", "Static"), "cloud": (MAGENTA, "v", "Cloud-only")}
    fig, axs = plt.subplots(2, 2, figsize=(FULL, 4.4), sharex=True)
    spec = [("violations_pct", "policy violations (%)", False), ("miss_critical", "critical deadline misses (%)", False),
            ("lat_p95_irrig", "irrigation p95 latency (s)", True), ("conf_viol_pct", "confidential jobs on\nuntrusted nodes (%)", False)]
    for a, (col, yl, log) in zip(axs.ravel(), spec):
        for p in ("greedy", "random", "static", "cloud", "cegf"):
            c, mk, lab = PC[p]; g = e2[e2.policy == p].groupby("load")[col]
            a.errorbar(g.mean().index, g.mean(), g.std() * 2.09 / np.sqrt(g.count()), color=c, marker=mk,
                       lw=2.2 if p == "cegf" else 1.3, capsize=2, label=lab, zorder=3 if p == "cegf" else 2)
        a.set_ylabel(yl)
        if log: a.set_yscale("log")
    for a in axs[1]: a.set_xlabel("edge load (1.0 = edge capacity)")
    h, l = axs[0][0].get_legend_handles_labels(); order = [l.index(x) for x in ("CEGF", "Greedy", "Random", "Static", "Cloud-only")]
    fig.legend([h[i] for i in order], [l[i] for i in order], loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.05))
    fig.tight_layout(h_pad=1.0, w_pad=1.5)
    save(fig, out, "fig3_job_distribution")


def fig4(out):
    e2t = pd.read_csv(os.path.join(RAW, "e2_thresholds.csv"))
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("seq", ["#eaf1fb", BLUE, "#0d2f63"])
    fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.6))
    for a, (col, title) in zip(axs, [("miss_critical", "critical deadline misses (%)"), ("rejected_pct", "jobs rejected (%)")]):
        piv = e2t.groupby(["alpha", "tau"])[col].mean().unstack()
        vmax = max(20, np.nanmax(piv.values))
        a.imshow(piv.values, cmap=cmap, aspect="auto", vmin=0, vmax=vmax, origin="lower")
        a.set_xticks(range(len(piv.columns))); a.set_xticklabels([f"{t:g}" for t in piv.columns])
        a.set_yticks(range(len(piv.index))); a.set_yticklabels([f"{x:g}" for x in piv.index])
        a.set_xlabel("trust threshold τ"); a.set_ylabel("availability threshold α"); a.grid(False)
        a.set_title(title, loc="left", fontsize=9)
        for s in a.spines.values(): s.set_visible(False)
        for i in range(piv.shape[0]):
            for j in range(piv.shape[1]):
                v = piv.values[i, j]
                a.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8.5, color="white" if v > 0.45 * vmax else INK)
    fig.tight_layout(w_pad=2.0)
    save(fig, out, "fig4_threshold_sensitivity")


def fig5(out):
    e3 = pd.read_csv(os.path.join(RAW, "e3_policy_change.csv"))
    names = [("No change", "no change"), ("Runtime swap (CEGF)", "runtime swap\n(CEGF)"), ("Hard-coded, 30 s redeploy", "hard-coded,\n30 s redeploy")]
    fig, a = plt.subplots(figsize=(HALF + 0.4, 2.4))
    top = 0
    for i, (n, lab) in enumerate(names):
        d = e3[e3.variant == n]
        for j, (col, c, leg) in enumerate([("miss_crit_pre", "#9fc0ea", "before the change"), ("miss_crit_post", BLUE, "after the change")]):
            m, e = ci(d[col]); x = i * 2.6 + j
            a.bar(x, m, 0.9, color=c, label=leg if i == 0 else None)
            a.errorbar(x, m, e, color=INK, lw=0.8, capsize=2)
            a.text(x, m + e + 0.15, f"{m:.1f}", ha="center", va="bottom", fontsize=8)
            top = max(top, m + e)
    a.set_xticks([i * 2.6 + 0.5 for i in range(3)]); a.set_xticklabels([l for _, l in names])
    a.set_ylabel("critical deadline misses (%)"); a.set_ylim(0, top * 1.2); a.grid(axis="x", visible=False)
    a.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.2))
    save(fig, out, "fig5_policy_change")


def make_all(out):
    workload(out); policy_validation(out); fig1(out); fig2(out); fig3(out); fig4(out); fig5(out)


if __name__ == "__main__":
    make_all(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "paper", "figures"))
