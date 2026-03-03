"""
Script to test AIMD protocol with different queue limits.
Analyzes sawtooth pattern and throughput.
The AIMD host automatically saves window size plots to aimd-window-sizes.png
"""

import subprocess
import re
import matplotlib.pyplot as plt
import numpy as np
import os
import shutil

def run_aimd_simulation(queue_limit, rtt_min=10, ticks=10000, seed=1):
    """Run the AIMD simulation and capture output. Returns max_seq and throughput."""
    cmd = [
        "python", "run_reliability_simulation.py",
        "--seed", str(seed),
        "--rtt-min", str(rtt_min),
        "--ticks", str(ticks),
        "--queue-limit", str(queue_limit),
        "aimd"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stdout
    
    # Extract the maximum in-order sequence number
    match = re.search(r"Maximum in order received sequence number (\d+)", output)
    max_seq = 0
    if match:
        max_seq = int(match.group(1))
    
    throughput = (max_seq + 1) / ticks
    
    # The simulation automatically creates aimd-window-sizes.png
    # We'll rename it to preserve it for each queue limit
    if os.path.exists('aimd-window-sizes.png'):
        new_name = f'aimd-window-sizes-queue-{queue_limit}.png'
        shutil.copy('aimd-window-sizes.png', new_name)
        print(f"  Saved window size plot as: {new_name}")
    
    return max_seq, throughput, output


def analyze_sawtooth_period(queue_limit):
    """
    Estimate sawtooth period from window size plot.
    This is a rough estimate based on AIMD theory.
    """
    # The period depends on queue limit and RTT
    # Rough estimate: period ≈ 2 * queue_limit * RTT
    # (time to grow from half capacity to full, then drop back)
    rtt = 10
    estimated_period = 2 * queue_limit * rtt
    return estimated_period


def main():
    queue_limits = [1, 10, 20, 50]
    rtt_min = 10
    ticks = 10000
    
    print("=" * 80)
    print("Testing AIMD Protocol with Different Queue Limits")
    print(f"RTT_min = {rtt_min} ticks, Total ticks = {ticks}")
    print("=" * 80)
    
    results = {}
    
    for queue_limit in queue_limits:
        print(f"\n--- Running with Queue Limit = {queue_limit} ---")
        max_seq, throughput, output = run_aimd_simulation(
            queue_limit, rtt_min, ticks
        )
        
        # Estimate sawtooth period
        period_estimate = analyze_sawtooth_period(queue_limit)
        
        results[queue_limit] = {
            'max_seq': max_seq,
            'throughput': throughput,
            'packets': max_seq + 1,
            'period_estimate': period_estimate
        }
        
        print(f"  Max sequence number: {max_seq}")
        print(f"  Throughput: {throughput:.6f} packets/tick")
        print(f"  Packets completed: {max_seq + 1}")
        print(f"  Estimated sawtooth period: ~{period_estimate} ticks")
    
    print("\n" + "=" * 80)
    print("Window size plots saved for each queue limit:")
    for queue_limit in queue_limits:
        print(f"  - aimd-window-sizes-queue-{queue_limit}.png")
    print("=" * 80)
    
    # Print summary analysis
    print("\n" + "=" * 80)
    print("DETAILED ANALYSIS")
    print("=" * 80)
    
    print("\n1. Throughput Analysis:")
    print("-" * 70)
    print(f"{'Queue Limit':<15} {'Packets':<12} {'Throughput':<25} {'% of Link':<15}")
    print("-" * 70)
    link_capacity = 1.0  # approximately 1 packet per tick
    for queue_limit in queue_limits:
        result = results[queue_limit]
        pct_link = (result['throughput'] / link_capacity * 100) if link_capacity > 0 else 0
        print(f"{queue_limit:<15} {result['packets']:<12} "
              f"{result['throughput']:.6f} pkt/tick    {pct_link:>6.2f}%")
    
    print("\n2. Sawtooth Pattern Period (Estimated):")
    print("-" * 70)
    print(f"{'Queue Limit':<15} {'Est. Period (ticks)':<25} {'Notes':<30}")
    print("-" * 70)
    for queue_limit in queue_limits:
        result = results[queue_limit]
        period = result['period_estimate']
        print(f"{queue_limit:<15} ~{period:<23} Based on queue*RTT")
    
    print("\n3. Queue Limit Impact:")
    print("-" * 70)
    if len(results) >= 2:
        baseline_q = queue_limits[0]
        baseline_throughput = results[baseline_q]['throughput']
        
        for queue_limit in queue_limits:
            result = results[queue_limit]
            if queue_limit == baseline_q:
                print(f"  Queue={queue_limit:3d}: {result['throughput']:.6f} (baseline)")
            else:
                improvement = ((result['throughput'] - baseline_throughput) / baseline_throughput * 100) if baseline_throughput > 0 else 0
                print(f"  Queue={queue_limit:3d}: {result['throughput']:.6f} (+{improvement:5.1f}% vs queue={baseline_q})")
    
    print("\n4. AIMD Sawtooth Pattern Observations:")
    print("-" * 70)
    print("  Expected behavior in window size plots:")
    print("  - Additive Increase: Linear growth phase (slope = 1/RTT per packet)")
    print("  - Multiplicative Decrease: Sharp drops to half when timeout occurs")
    print("  - Sawtooth Pattern: Repeated cycles of increase -> decrease")
    print("  ")
    print("  Queue Limit Effects:")
    print(f"  - Small queue (1-10): Frequent packet drops -> frequent drops in cwnd")
    print(f"  - Large queue (20-50): Fewer drops -> more sustained growth -> higher avg cwnd")
    
    print("\n5. Queue Purpose in AIMD:")
    print("-" * 70)
    print("  The queue serves as a buffer to absorb bursts when cwnd grows beyond")
    print("  the link capacity. Without adequate queue:")
    print("  - AIMD increases window -> sends burst of packets")
    print("  - No queue space -> packets dropped immediately")
    print("  - Frequent drops -> cwnd keeps resetting -> low throughput")
    print("  ")
    print("  With adequate queue:")
    print("  - AIMD can probe for bandwidth safely")
    print("  - Queue absorbs temporary bursts")
    print("  - Timeout signals true congestion (not just buffer overflow)")
    print("  - AIMD achieves throughput close to link capacity")
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    max_throughput_val = max(r['throughput'] for r in results.values())
    min_throughput_val = min(r['throughput'] for r in results.values())
    print(f"  Maximum throughput achieved: {max_throughput_val:.6f} pkt/tick")
    print(f"  Minimum throughput achieved: {min_throughput_val:.6f} pkt/tick")
    print(f"  Throughput range: {(max_throughput_val-min_throughput_val)/min_throughput_val*100:.1f}% improvement")
    print(f"  ")
    print(f"  Window size plots show AIMD sawtooth pattern for each queue limit.")
    print(f"  Check the generated PNG files for visual confirmation.")
    print("=" * 80)

if __name__ == "__main__":
    main()
