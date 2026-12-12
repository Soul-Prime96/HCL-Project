from pathlib import Path
import pandas as pd

path = next(Path(r"C:\Users\rg894\Downloads\HCL Project").rglob("flights_clean.csv"))
df = pd.read_csv(path)

g = df.groupby("AIRLINE")
out = pd.DataFrame({
    "total": g.size(),
    "cancelled": g.IS_CANCELLED.sum(),
    "completed": g.IS_COMPLETED.sum(),
    "diverted": g.IS_DIVERTED.sum(),
})
out["cancel_rate"] = out.cancelled / out.total * 100
out["avg_dep_delay"] = df[~df.IS_CANCELLED].groupby("AIRLINE").DEPARTURE_DELAY.mean()
comp = df[df.IS_COMPLETED]
out["avg_arr_delay"] = comp.groupby("AIRLINE").ARRIVAL_DELAY.mean()
out["on_time_pct"] = (comp.ARRIVAL_DELAY < 15).groupby(comp.AIRLINE).mean() * 100
print(out.loc[["AA", "DL", "WN"]].round(6).to_string())