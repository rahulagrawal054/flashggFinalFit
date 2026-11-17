#!/usr/bin/env python3
"""Collect run_percategory.sh results -> percategory.{json,csv,md} and CMS-style plots in figs/.

    python3 summarize_percategory.py      (after cmsenv)
"""
import csv, glob, json, os
import numpy as np, uproot
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplhep as hep

HERE = os.path.dirname(os.path.abspath(__file__))
FITS = os.path.join(HERE, "fits")
FIG = os.path.join(HERE, "figs"); os.makedirs(FIG, exist_ok=True)
YIELDS = os.path.join(HERE, "..", "plots_statOnly_partialRun3", "yields_prune0p001", "yield_table_all.csv")
CATS = ["ttH_had_1", "ttH_had_2", "ttH_had_3", "ttH_had_4", "ttH_lep_1", "ttH_lep_2", "ttH_lep_3", "ttH_lep_4",
        "tH_had_1", "tH_had_2", "tH_had_3", "tH_had_4", "tH_lep_1", "tH_lep_2", "bkg_had", "bkg_lep"]
GROUPS = ["ttH", "tH", "tHbkg", "all"]
SUB, LUMI = "Private work", 172.4


def read(label, what, poi):
    f = glob.glob(os.path.join(FITS, label, "%s_%s" % (what, poi), "higgsCombine*.root"))
    st = os.path.join(FITS, label, "%s_%s" % (what, poi), "exit_status.txt")
    if not f or not os.path.exists(st) or open(st).read().strip() != "0":
        return None
    t = uproot.open(f[0])["limit"].arrays(["limit", "quantileExpected"], library="np")
    if what == "sig":
        return float(t["limit"][0])
    q = {round(float(k), 3): float(v) for k, v in zip(t["quantileExpected"], t["limit"])}
    return [float(q.get(k, np.nan)) for k in (0.025, 0.16, 0.5, 0.84, 0.975)]


def entry(label):
    return {"Z_ttH": read(label, "sig", "r_ttH"), "Z_tHq": read(label, "sig", "r_tHq"), "lim_tHq": read(label, "lim", "r_tHq")}


R = {"alone": {c: entry("alone_" + c) for c in CATS}, "drop": {c: entry("drop_" + c) for c in CATS},
     "groups": {"%s_%s" % (g, o): entry("grp_%s_%s" % (g, o)) for g in GROUPS for o in ("prof", "fixed")}}
Y = {}
if os.path.exists(YIELDS):
    for row in csv.DictReader(open(YIELDS)):
        k = list(row.values())[0]
        Y[k] = row
R["yields"] = {c: Y.get(c) for c in CATS}
json.dump(R, open(os.path.join(HERE, "percategory.json"), "w"), indent=1)

f = lambda x, n=2: "-" if x is None else ("%.*f" % (n, x))
ref = R["groups"]["all_prof"]
with open(os.path.join(HERE, "percategory.csv"), "w") as fo, open(os.path.join(HERE, "percategory.md"), "w") as md:
    w = csv.writer(fo)
    w.writerow(["category", "A_Z_ttH", "A_Z_tHq", "A_lim_tHq_med", "B_Z_ttH_without", "B_Z_tHq_without", "B_lim_tHq_med_without"])
    md.write("# Per-category contributions (0.1%% pruned card, ttHtHW_tHq-fiducial, SM Asimov D2)\n\n"
             "All 16 categories, other POI profiled: Z_ttH = %s, Z_tHq = %s, median limit r_tHq = %s\n\n"
             "| category | A: Z_ttH (r_tHq=1) | A: Z_tHq (r_ttH=1) | A: limit r_tHq | B: Z_ttH without | B: Z_tHq without | B: limit without |\n"
             "|---|---|---|---|---|---|---|\n" % (f(ref["Z_ttH"]), f(ref["Z_tHq"]), f(ref["lim_tHq"] and ref["lim_tHq"][2])))
    for c in CATS:
        a, b = R["alone"][c], R["drop"][c]
        la = a["lim_tHq"] and a["lim_tHq"][2]; lb = b["lim_tHq"] and b["lim_tHq"][2]
        w.writerow([c, a["Z_ttH"], a["Z_tHq"], la, b["Z_ttH"], b["Z_tHq"], lb])
        md.write("| %s | %s | %s | %s | %s | %s | %s |\n" % (c, f(a["Z_ttH"]), f(a["Z_tHq"]), f(la, 1), f(b["Z_ttH"]), f(b["Z_tHq"]), f(lb)))
    md.write("\n| group | other POI | Z_ttH | Z_tHq | limit r_tHq median [-1s, +1s] |\n|---|---|---|---|---|\n")
    for g in GROUPS:
        for o in ("prof", "fixed"):
            e = R["groups"]["%s_%s" % (g, o)]; l = e["lim_tHq"]
            md.write("| %s | %s | %s | %s | %s |\n" % (g, "profiled" if o == "prof" else "fixed at 1", f(e["Z_ttH"]), f(e["Z_tHq"]),
                     "-" if l is None else "%.2f [%.2f, %.2f]" % (l[2], l[1], l[3])))

# ---------------- plots ----------------
plt.style.use(hep.style.CMS)
LAB = [c.replace("_", " ") for c in CATS]
yy = np.arange(len(CATS))[::-1]
nz = lambda v: np.nan if v is None else v

# method A: Z per category alone
fig, axs = plt.subplots(1, 2, figsize=(15, 8), sharey=True)
for ax, key, col, title, refkey in ((axs[0], "Z_ttH", "#5790fc", r"$Z_{ttH}$, $r_{tHq}$ fixed at 1", "Z_ttH"),
                                     (axs[1], "Z_tHq", "#e42536", r"$Z_{tHq}$, $r_{ttH}$ fixed at 1", "Z_tHq")):
    v = np.array([nz(R["alone"][c][key]) for c in CATS])
    ax.barh(yy, v, color=col, height=0.7)
    for y_, x_ in zip(yy, v):
        if np.isfinite(x_): ax.text(x_ + 0.02 * np.nanmax(v), y_, "%.2f" % x_, va="center", fontsize=13)
    fx = R["groups"]["all_fixed"][refkey]; pr = R["groups"]["all_prof"][refkey]
    if fx is not None: ax.axvline(fx, color="k", ls="--", lw=1.5, label="all 16, other POI fixed: %.2f" % fx)
    if pr is not None: ax.axvline(pr, color="k", ls=":", lw=1.5, label="all 16, other POI profiled: %.2f" % pr)
    qs = np.sqrt(np.nansum(v ** 2))
    ax.plot([], [], " ", label=r"$\sqrt{\sum Z_i^2}$ = %.2f" % qs)
    ax.set_xlabel("Expected significance (" + title + ")", fontsize=17)
    ax.set_xlim(0, 1.35 * max(np.nanmax(v), fx or 0, pr or 0)); ax.legend(fontsize=13, loc="lower right", frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    hep.cms.label(SUB, data=True, lumi=LUMI, com=13.6, ax=ax, fontsize=16)
axs[0].set_yticks(yy); axs[0].set_yticklabels(LAB, fontsize=14)
fig.tight_layout()
for ext in ("pdf", "png"): fig.savefig(os.path.join(FIG, "alone_significance.%s" % ext), dpi=150)
plt.close(fig)

# method A: limit on r_tHq per category alone
fig, ax = plt.subplots(figsize=(11, 8))
for y_, c in zip(yy, CATS):
    l = R["alone"][c]["lim_tHq"]
    if l is None or not np.isfinite(l[2]):
        ax.text(150, y_, "no tHq in category (fit stopped)", va="center", fontsize=12, color="gray"); continue
    ax.fill_betweenx([y_ - 0.35, y_ + 0.35], l[0], l[4], color="#F5BB54")
    ax.fill_betweenx([y_ - 0.35, y_ + 0.35], l[1], l[3], color="#607641")
    ax.plot([l[2], l[2]], [y_ - 0.35, y_ + 0.35], "k--", lw=1.5)
    ax.text(1.03, y_, "%.1f" % l[2], transform=ax.get_yaxis_transform(), va="center", fontsize=13)
l = R["groups"]["all_prof"]["lim_tHq"]
if l: ax.axvline(l[2], color="#e42536", lw=1.5, label="all 16 categories, $r_{ttH}$ profiled: %.2f" % l[2])
ax.set_xscale("log"); ax.set_xlim(1, 5000); ax.set_yticks(yy); ax.set_yticklabels(LAB, fontsize=14)
ax.set_xlabel(r"95% CL expected limit on $r_{tHq}$ (category alone, $r_{ttH}$ fixed at 1)", fontsize=16)
ax.legend(fontsize=13, loc=(0.52, 0.22), frameon=True, facecolor="white", edgecolor="white", framealpha=1)
hep.cms.label(SUB, data=True, lumi=LUMI, com=13.6, ax=ax, fontsize=16)
fig.tight_layout()
for ext in ("pdf", "png"): fig.savefig(os.path.join(FIG, "alone_limit_tHq.%s" % ext), dpi=150)
plt.close(fig)

# method B: loss when one category is removed
fig, axs = plt.subplots(1, 3, figsize=(18, 8), sharey=True)
for ax, key, col, xl in ((axs[0], "Z_ttH", "#5790fc", r"$\Delta Z_{ttH}$ = $Z_{all}$ - $Z_{without}$"),
                          (axs[1], "Z_tHq", "#e42536", r"$\Delta Z_{tHq}$ = $Z_{all}$ - $Z_{without}$"),
                          (axs[2], "lim", "#964a8b", r"limit$_{without}$ / limit$_{all}$ - 1  [%]")):
    if key == "lim":
        r0 = ref["lim_tHq"][2] if ref["lim_tHq"] else np.nan
        v = np.array([100 * (R["drop"][c]["lim_tHq"][2] / r0 - 1) if R["drop"][c]["lim_tHq"] else np.nan for c in CATS])
        fmt = "%+.1f"
    else:
        v = np.array([ref[key] - R["drop"][c][key] if R["drop"][c][key] is not None and ref[key] is not None else np.nan for c in CATS])
        fmt = "%+.3f"
    ax.barh(yy, v, color=col, height=0.7); ax.axvline(0, color="k", lw=1)
    span = np.nanmax(np.abs(v)) if np.isfinite(v).any() else 1
    for y_, x_ in zip(yy, v):
        if np.isfinite(x_): ax.text(x_ + (0.03 if x_ >= 0 else -0.03) * span, y_, fmt % x_, va="center",
                                    ha="left" if x_ >= 0 else "right", fontsize=12)
    ax.set_xlim(min(0, np.nanmin(v)) - 0.35 * span, max(0, np.nanmax(v)) + 0.45 * span)
    ax.set_xlabel(xl, fontsize=16)
    hep.cms.label(SUB, data=True, lumi=LUMI, com=13.6, ax=ax, fontsize=14)
axs[0].set_yticks(yy); axs[0].set_yticklabels(LAB, fontsize=14)
fig.tight_layout()
for ext in ("pdf", "png"): fig.savefig(os.path.join(FIG, "drop_one.%s" % ext), dpi=150)
plt.close(fig)
print(open(os.path.join(HERE, "percategory.md")).read())
