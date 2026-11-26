# =============================================================================
# E6. Check of the excluded submissions (added in revision)
#
# What this code is for:
#   47 of the 182 submissions were excluded from the main analysis. For 40 of them,
#   the per-task results are stored only in "per_instance_details.json" (a different
#   file format from results/results.json), so they were not in the outcome matrix.
#   This step scores those 40 submissions from that file, at the same pinned commit,
#   and checks whether any of them would fall within the top-20 score range or above
#   the leading submission. It does not change any other result in the chapter.
#   (The other 7 excluded submissions have no per-task results and cannot be scored.)
#
# Output:
#   data/excluded_scores_40f164d.csv  (submission, n_tasks, score)
#   one printed summary line beginning with "E6"
# =============================================================================
import os
import numpy as np
import pandas as pd
import requests

SHA = "40f164d5b8f1d249bf95a6df8b74b577fd8e519d"    # same pinned commit as the chapter
S7 = SHA[:7]
N_TASKS = 500
LOG = f"data/submission_log_{S7}.csv"               # submission inclusion/exclusion log
MAT = f"data/swebench_verified_outcomes_{S7}.csv"   # 135 x 500 outcome matrix
EXCL = f"data/excluded_scores_{S7}.csv"             # output of this step
RAW = f"https://raw.githubusercontent.com/SWE-bench/experiments/{SHA}/evaluation/verified"


def score_excluded_submissions():
    """Score the excluded submissions whose per-task results exist only in
    per_instance_details.json. Downloads once, then reuses the saved CSV."""
    if os.path.exists(EXCL):
        return pd.read_csv(EXCL)

    # 1. Select the excluded submissions that have per_instance_details.json
    log = pd.read_csv(LOG)
    is_excluded = ~log["included"].astype(bool)
    has_per_instance = log["exclusion_reason"].str.contains("per_instance_details.json", na=False)
    excluded = sorted(log.loc[is_excluded & has_per_instance, "submission"])

    # 2. Download each file and compute the resolved rate (resolved tasks / 500)
    rows = []
    for sub in excluded:
        r = requests.get(f"{RAW}/{sub}/per_instance_details.json", timeout=60)
        if r.status_code != 200:
            rows.append((sub, None, None))
            continue
        details = r.json()
        n_resolved = sum(bool(v.get("resolved", False)) for v in details.values())
        rows.append((sub, len(details), n_resolved / N_TASKS))

    # 3. Save the scores
    scores = pd.DataFrame(rows, columns=["submission", "n_tasks", "score"])
    scores = scores.sort_values("score", ascending=False)
    scores.to_csv(EXCL, index=False)
    return scores


def compare_with_top20():
    """Compare the excluded scores with the top-20 range of the analysed submissions."""
    included_scores = pd.read_csv(MAT, index_col=0).mean(axis=1)
    top20_cutoff = included_scores.nlargest(20).min()   # 20th-highest score
    leader = included_scores.max()

    excl = score_excluded_submissions()
    n_scored = excl["score"].notna().sum()
    n_in_top20 = int((excl["score"] >= top20_cutoff).sum())
    n_above_leader = int((excl["score"] > leader).sum())

    print(f"E6 excluded (per_instance_details only): {n_scored} scored; "
          f"{n_in_top20} within top-20 range ({top20_cutoff*100:.1f}-{leader*100:.1f}%); "
          f"highest {excl['score'].max()*100:.1f}%; {n_above_leader} above the leader")


if __name__ == "__main__":
    compare_with_top20()
