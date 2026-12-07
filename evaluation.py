import random
import statistics
import math


# EXPERIMENT SETTINGS
NUMBER_OF_CASES = 200
POLL_INTERVALS = [240, 5]
NUMBER_OF_SEEDS = 20
BOOTSTRAP_SAMPLES = 1000


def calculate_wait(settlement_time, interval):
    """
    Calculate how long a payment waits until the next check.

    Example:
    If settlement happens at minute 7 and checks happen
    every 5 minutes, the next check is at minute 10.
    Waiting time = 3 minutes.
    """

    remainder = settlement_time % interval

    if remainder == 0:
        return 0

    return interval - remainder


def percentile(values, percentage):

    ordered = sorted(values)

    index = math.ceil(
        (percentage / 100) * len(ordered)
    ) - 1

    index = max(0, min(index, len(ordered) - 1))

    return ordered[index]


def bootstrap_mean_ci(values, samples=BOOTSTRAP_SAMPLES, seed=313):
    """
    Estimate a 95% confidence interval for the mean
    using bootstrap resampling.
    """

    rng = random.Random(seed)
    means = []

    for _ in range(samples):

        sample = [
            rng.choice(values)
            for _ in range(len(values))
        ]

        means.append(statistics.mean(sample))

    lower = percentile(means, 2.5)
    upper = percentile(means, 97.5)

    return lower, upper


def run_experiment(seed=313):

    rng = random.Random(seed)

    # Generate the same settlement times for both approaches.
    settlement_times = [
        rng.uniform(0, 240)
        for _ in range(NUMBER_OF_CASES)
    ]

    results = {}

    for interval in POLL_INTERVALS:

        waits = [
            calculate_wait(time, interval)
            for time in settlement_times
        ]

        lower, upper = bootstrap_mean_ci(
            waits,
            seed=seed + interval
        )

        results[interval] = {
            "mean": statistics.mean(waits),
            "median": statistics.median(waits),
            "p95": percentile(waits, 95),
            "ci_lower": lower,
            "ci_upper": upper
        }

    return results


def run_multiple_seeds():

    all_results = {
        240: [],
        5: []
    }

    for seed in range(1, NUMBER_OF_SEEDS + 1):

        result = run_experiment(seed)

        for interval in POLL_INTERVALS:
            all_results[interval].append(
                result[interval]["median"]
            )

    print("\nMULTI-SEED EXPERIMENT")
    print("=" * 65)

    for interval in POLL_INTERVALS:

        medians = all_results[interval]

        print(f"\nPolling interval: {interval} minutes")
        print(f"Number of seeds: {NUMBER_OF_SEEDS}")
        print(f"Average of seed medians: {statistics.mean(medians):.2f}")
        print(f"Median of seed medians: {statistics.median(medians):.2f}")
        print(f"Lowest seed median: {min(medians):.2f}")
        print(f"Highest seed median: {max(medians):.2f}")


def main():

    print("SYNTHETIC PAYMENT DETECTION EXPERIMENT")
    print("=" * 65)

    print(f"Number of synthetic cases: {NUMBER_OF_CASES}")
    print("Settlement times: Uniformly distributed between 0 and 240 minutes.")
    print("Random seed: 313")

    results = run_experiment(seed=313)

    print("\nSINGLE-SEED RESULTS")
    print("-" * 65)

    print(
        f"{'Metric':<25}"
        f"{'240-min checks':<20}"
        f"{'5-min checks':<20}"
    )

    print("-" * 65)

    metrics = [
        ("Mean wait", "mean"),
        ("Median wait", "median"),
        ("95th percentile", "p95")
    ]

    for label, key in metrics:

        print(
            f"{label:<25}"
            f"{results[240][key]:<20.2f}"
            f"{results[5][key]:<20.2f}"
        )

    print("\n95% BOOTSTRAP CONFIDENCE INTERVALS FOR MEAN WAIT")

    for interval in POLL_INTERVALS:

        result = results[interval]

        print(
            f"{interval}-minute checks: "
            f"{result['ci_lower']:.2f} to "
            f"{result['ci_upper']:.2f} minutes"
        )

    run_multiple_seeds()

    print("\nIMPORTANT:")
    print("These results are based on synthetic data.")
    print("They do not represent actual University of Ghana performance.")


if __name__ == "__main__":
    main()