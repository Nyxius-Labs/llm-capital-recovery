"""Power and retrodesign (Gelman-Carlin 2014) for H2: ratio of programming to overall half-life.

Effect D is in log points (ratio 2 -> ln 2 = 0.69), discounted by half per the gate (-> 0.35).
Censoring lowers the effective sample: with KM/Cox, information is roughly the number of observed
events, so n_eff = n * (share observed).

Usage: python3 -I power.py [SD_LOG_HALFLIFE]
"""
import math
import random
import statistics as st
import sys
from statistics import NormalDist

N = NormalDist()


def power(D, se, z=1.96):
    return 1 - N.cdf(z - D / se) + N.cdf(-z - D / se)


def retrodesign(D, se, sims=200_000, seed=1):
    rng = random.Random(seed)
    z = 1.96
    est = [rng.gauss(D, se) for _ in range(sims)]
    sig = [e for e in est if abs(e) > z * se]
    return power(D, se), sum(e < 0 for e in sig) / len(sig), st.mean(abs(e) for e in sig) / D


def main(sd_pilot):
    D = math.log(2) / 2
    print(f"Discounted prior: {D:.3f} log points (ratio {math.exp(D):.2f}); significance 5%, two-sided\n")
    print(f"{'SD':>5} {'n':>3} {'observed':>8} {'design':10} {'rho':>4} {'SE':>6} {'MDE ratio':>9} {'power':>6} {'TypeS':>6} {'TypeM':>6}")
    for sd in (0.8, sd_pilot):
        for n in (25, 40, 60):
            for obs in (1.0, 0.7):
                n_eff = n * obs
                for design, rho in (("two-sample", None), ("paired", 0.3), ("paired", 0.5)):
                    se = sd * math.sqrt(2 / n_eff) if design == "two-sample" else sd * math.sqrt(2 * (1 - rho) / n_eff)
                    p, ts, tm = retrodesign(D, se, sims=50_000)
                    print(f"{sd:5.2f} {n:3d} {obs:8.0%} {design:10} {rho if rho else '':>4} {se:6.3f} "
                          f"{math.exp(2.8 * se):9.2f} {p:6.2f} {ts:6.3f} {tm:6.2f}")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.55)
