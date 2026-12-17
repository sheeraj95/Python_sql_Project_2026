import pandas as pd  # type: ignore
from database import run_query


def compute_future_projections():
    """Computes marginal package returns across DSA tiers and projects future
    hiring inflation curves for technical profiles.
    """

    placed_df = run_query("""
    SELECT DSA_Problem_solved, Pakage_lpa, College_Tier, GitHub_Contributions
    FROM Students
    WHERE placement_status = 'Placed';
    """)

    if placed_df.empty:
        return {"dsa_curve": [], "tier_parity": []}

    placed_df = placed_df.copy()
    placed_df["DSA_Problem_solved"] = pd.to_numeric(
        placed_df["DSA_Problem_solved"], errors="coerce"
    )
    placed_df["Pakage_lpa"] = pd.to_numeric(placed_df["Pakage_lpa"], errors="coerce")
    placed_df = placed_df.dropna(subset=["DSA_Problem_solved", "Pakage_lpa"])

    # Group DSA counts into bins of 100
    bins = pd.cut(
        placed_df["DSA_Problem_solved"],
        bins=range(0, 1200, 100),
        include_lowest=True,
    )
    dsa_agg = (
        placed_df.groupby(bins, observed=False)["Pakage_lpa"]
        .mean()
        .rename("Package_LPA")
        .reset_index()
        .rename(columns={"DSA_Problem_solved": "dsa_bin"})
    )
    dsa_agg["mid_bin"] = dsa_agg["dsa_bin"].map(lambda b: int(b.mid))
    dsa_agg = dsa_agg.dropna(subset=["mid_bin"]).copy()

    # Model projected skill premium curve (exponential compounding on technical milestones)
    dsa_agg["projected_lpa"] = dsa_agg["Package_LPA"] * (
        1 + (dsa_agg["mid_bin"] / 1000) * 0.35
    )

    # Tier parity comparison by skill band
    placed_df["skill_band"] = pd.qcut(
        placed_df["DSA_Problem_solved"],
        q=3,
        labels=["Foundational (<1200)", "Intermediate (120-220)", "Advanced (>220)"],
        duplicates="drop",
    )
    tier_parity = (
        placed_df.groupby(["skill_band", "College_Tier"], observed=False)["Pakage_lpa"]
        .mean()
        .rename("Package_LPA")
        .reset_index()
    )

    return {
        "dsa_curve": dsa_agg.to_dict(orient="records"),
        "tier_parity": tier_parity.to_dict(orient="records"),
    }

