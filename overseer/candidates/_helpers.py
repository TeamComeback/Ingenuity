"""Shared walk-forward helpers for candidates. Everything here learns only from `history`."""
import statistics as st

def seg_offset(game, history, in_seg, min_n=15, cap=1.5, shrink=20):
    """Mean error of earlier games in the same segment, shrunk toward 0 by sample size."""
    if not in_seg(game):
        return None
    errs = [h["final"] - h["proj"]["model"] for h in history if in_seg(h)]
    if len(errs) < min_n:
        return None
    off = st.mean(errs) * len(errs) / (len(errs) + shrink)
    return game["proj"]["model"] + max(-cap, min(cap, off))

snap = lambda g: g["proj"]["snap"]
