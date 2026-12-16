"""Step 2: run the SQL analysis, compute the statistical test, and build the dashboard."""
from pathlib import Path
import json, math, sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
J = "FROM assignments a JOIN orders o USING(user_id) JOIN users u USING(user_id)"


def main():
    con = sqlite3.connect(ROOT / "data" / "ab_test.db")
    q = lambda s: pd.read_sql(s, con).to_dict("records")
    res = {
        "groups": q("SELECT variant, COUNT(*) users FROM assignments GROUP BY 1"),
        "main": q(f"SELECT variant, SUM(reached_checkout) reached, SUM(converted) conv, "
                  f"ROUND(AVG(order_value),2) aov, ROUND(AVG(checkout_seconds),1) secs {J} GROUP BY 1"),
        "device": q(f"SELECT device, variant, SUM(reached_checkout) reached, SUM(converted) conv {J} GROUP BY 1,2"),
        "daily": q(f"SELECT u.signup_date d, variant, SUM(reached_checkout) reached, SUM(converted) conv "
                   f"{J} GROUP BY 1,2 ORDER BY 1"),
        "aov_median": q(f"SELECT variant, ROUND(AVG(order_value),2) aov_all {J} "
                        f"WHERE converted=1 AND order_value<200 GROUP BY 1"),
    }
    m = {r["variant"]: r for r in res["main"]}
    g = {r["variant"]: r["users"] for r in res["groups"]}
    c, t = m["control"], m["treatment"]

    # two-proportion z-test (H1: treatment > control), 95% CI for the difference
    p1, p2 = c["conv"] / c["reached"], t["conv"] / t["reached"]
    pooled = (c["conv"] + t["conv"]) / (c["reached"] + t["reached"])
    se = math.sqrt(pooled * (1 - pooled) * (1 / c["reached"] + 1 / t["reached"]))
    se_diff = math.sqrt(p1 * (1 - p1) / c["reached"] + p2 * (1 - p2) / t["reached"])
    z = (p2 - p1) / se
    # sample ratio mismatch: chi-square against a 50/50 split
    total = g["control"] + g["treatment"]
    chi = sum((n - total / 2) ** 2 / (total / 2) for n in g.values())
    res["stats"] = dict(p_control=p1, p_treat=p2, abs_lift=p2 - p1, rel_lift=(p2 - p1) / p1, z=z,
                        p=math.erfc(abs(z) / math.sqrt(2)), ci_lo=p2 - p1 - 1.96 * se_diff,
                        ci_hi=p2 - p1 + 1.96 * se_diff, srm_chi=chi, srm_p=math.erfc(math.sqrt(chi / 2)))

    (ROOT / "data" / "results.json").write_text(json.dumps(res, indent=2))
    html = (ROOT / "dashboard" / "template.html").read_text().replace("__DATA__", json.dumps(res))
    (ROOT / "dashboard" / "index.html").write_text(html)
    s = res["stats"]
    print(f"control {p1:.2%} | treatment {p2:.2%} | lift {s['rel_lift']:+.1%} | z={z:.2f} | p={s['p']:.4f}")
    print("dashboard -> dashboard/index.html")


if __name__ == "__main__":
    main()
