"""
Script to test Stop-and-Wait protocol with different RTT values and loss ratios.
Tests throughput vs 1/RTT relationship.
"""

import subprocess
import re
import matplotlib.pyplot as plt
import numpy as np

def run_simulation(rtt_min, ticks=10000, loss_ratio=0.0):
    """Run the stop-and-wait simulation and extract the final sequence number."""
    cmd = [
        "python", "run_reliability_simulation.py",
        "--seed", "1",
        "--rtt-min", str(rtt_min),
        "--ticks", str(ticks),
        "--loss-ratio", str(loss_ratio),
        "stop-and-wait"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stdout
    
    # Extract the maximum in-order sequence number
    match = re.search(r"Maximum in order received sequence number (\d+)", output)
    if match:
        max_seq = int(match.group(1))
        throughput = (max_seq + 1) / ticks  # packets per tick
        return throughput, max_seq + 1
    else:
        return None, None

def main():
    # Test different RTT values
    rtt_values = [2, 5, 10, 20, 40, 50, 100]
    ticks = 10000
    
    print("=" * 80)
    print("Testing Stop-and-Wait Protocol WITHOUT Loss")
    print("=" * 80)
    
    # Test without loss
    results_no_loss = []
    for rtt in rtt_values:
        throughput, packets = run_simulation(rtt, ticks, loss_ratio=0.0)
        if throughput is not None:
            predicted = 1.0 / rtt
            results_no_loss.append({
                'rtt': rtt,
                'throughput': throughput,
                'packets': packets,
                'predicted': predicted,
                'one_over_rtt': 1.0 / rtt
            })
            print(f"RTT={rtt:3d}: Throughput={throughput:.6f} packets/tick, "
                  f"Predicted={predicted:.6f}, Packets={packets}")
    
    print("\n" + "=" * 80)
    print("Testing Stop-and-Wait Protocol WITH 1% Loss")
    print("=" * 80)
    
    # Test with 1% loss
    results_with_loss = []
    for rtt in rtt_values:
        throughput, packets = run_simulation(rtt, ticks, loss_ratio=0.01)
        if throughput is not None:
            predicted = 1.0 / rtt
            results_with_loss.append({
                'rtt': rtt,
                'throughput': throughput,
                'packets': packets,
                'predicted': predicted,
                'one_over_rtt': 1.0 / rtt
            })
            print(f"RTT={rtt:3d}: Throughput={throughput:.6f} packets/tick, "
                  f"Predicted={predicted:.6f}, Packets={packets}")
    
    # Plot results
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Plot 1: Throughput vs 1/RTT (No Loss)
    if results_no_loss:
        one_over_rtt_no_loss = [r['one_over_rtt'] for r in results_no_loss]
        throughput_no_loss = [r['throughput'] for r in results_no_loss]
        predicted_no_loss = [r['predicted'] for r in results_no_loss]
        
        ax1.plot(one_over_rtt_no_loss, throughput_no_loss, 'bo-', label='Simulated Throughput', markersize=8)
        ax1.plot(one_over_rtt_no_loss, predicted_no_loss, 'r--', label='Predicted (1/RTT)', linewidth=2)
        ax1.set_xlabel('1/RTT (1/ticks)', fontsize=12)
        ax1.set_ylabel('Throughput (packets/tick)', fontsize=12)
        ax1.set_title('Stop-and-Wait: Throughput vs 1/RTT (No Loss)', fontsize=14)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
    
    # Plot 2: Comparison with and without loss
    if results_no_loss and results_with_loss:
        rtt_labels = [r['rtt'] for r in results_no_loss]
        throughput_no_loss = [r['throughput'] for r in results_no_loss]
        throughput_with_loss = [r['throughput'] for r in results_with_loss]
        predicted = [r['predicted'] for r in results_no_loss]
        
        x = np.arange(len(rtt_labels))
        width = 0.25
        
        ax2.bar(x - width, throughput_no_loss, width, label='No Loss', alpha=0.8)
        ax2.bar(x, throughput_with_loss, width, label='1% Loss', alpha=0.8)
        ax2.bar(x + width, predicted, width, label='Predicted (1/RTT)', alpha=0.8)
        
        ax2.set_xlabel('RTT (ticks)', fontsize=12)
        ax2.set_ylabel('Throughput (packets/tick)', fontsize=12)
        ax2.set_title('Stop-and-Wait: Effect of 1% Loss', fontsize=14)
        ax2.set_xticks(x)
        ax2.set_xticklabels(rtt_labels)
        ax2.legend()
        ax2.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig('stop_and_wait_analysis.png', dpi=300, bbox_inches='tight')
    print("\n" + "=" * 80)
    print("Plot saved as: stop_and_wait_analysis.png")
    print("=" * 80)
    
    # Analysis
    print("\n" + "=" * 80)
    print("ANALYSIS")
    print("=" * 80)
    
    print("\n1. Throughput vs 1/RTT Relationship (No Loss):")
    if results_no_loss:
        for r in results_no_loss:
            ratio = r['throughput'] / r['predicted'] if r['predicted'] > 0 else 0
            print(f"   RTT={r['rtt']:3d}: Actual/Predicted = {ratio:.4f} "
                  f"({r['throughput']:.6f}/{r['predicted']:.6f})")
    
    print("\n2. Effect of 1% Loss:")
    if results_no_loss and results_with_loss:
        for no_loss, with_loss in zip(results_no_loss, results_with_loss):
            degradation = (no_loss['throughput'] - with_loss['throughput']) / no_loss['throughput'] * 100
            divergence_no_loss = abs(no_loss['throughput'] - no_loss['predicted']) / no_loss['predicted'] * 100
            divergence_with_loss = abs(with_loss['throughput'] - with_loss['predicted']) / with_loss['predicted'] * 100
            
            print(f"   RTT={no_loss['rtt']:3d}: Degradation={degradation:.2f}%, "
                  f"Divergence (no loss)={divergence_no_loss:.2f}%, "
                  f"Divergence (1% loss)={divergence_with_loss:.2f}%")
    
    print("\n3. Divergence Trend with Increasing RTT:")
    if results_with_loss:
        divergences = []
        for r in results_with_loss:
            div = abs(r['throughput'] - r['predicted']) / r['predicted'] * 100
            divergences.append(div)
        
        if len(divergences) > 1:
            trend = "DECREASING" if divergences[-1] < divergences[0] else "INCREASING"
            print(f"   As RTT increases from {results_with_loss[0]['rtt']} to {results_with_loss[-1]['rtt']},")
            print(f"   divergence changes from {divergences[0]:.2f}% to {divergences[-1]:.2f}% ({trend})")

if __name__ == "__main__":
    main()
