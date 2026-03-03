"""
Script to test Sliding Window protocol with different RTT values, window sizes, and loss ratios.
Tests throughput vs 1/RTT relationship with varying window sizes.
"""

import subprocess
import re
import matplotlib.pyplot as plt
import numpy as np

def run_simulation(rtt_min, window_size, ticks=10000, loss_ratio=0.0):
    """Run the sliding window simulation and extract the final sequence number."""
    cmd = [
        "python", "run_reliability_simulation.py",
        "--seed", "1",
        "--rtt-min", str(rtt_min),
        "--ticks", str(ticks),
        "--loss-ratio", str(loss_ratio),
        "sliding-window",
        "--window-size", str(window_size)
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
    window_sizes = [5, 10, 50, 100]  # Test different window sizes
    ticks = 10000
    
    print("=" * 80)
    print("Testing Sliding Window Protocol WITHOUT Loss")
    print("=" * 80)
    
    # Test without loss
    results_no_loss = {}
    for window_size in window_sizes:
        print(f"\n--- Window Size = {window_size} ---")
        results_no_loss[window_size] = []
        for rtt in rtt_values:
            throughput, packets = run_simulation(rtt, window_size, ticks, loss_ratio=0.0)
            if throughput is not None:
                predicted = window_size / rtt
                results_no_loss[window_size].append({
                    'rtt': rtt,
                    'throughput': throughput,
                    'packets': packets,
                    'predicted': predicted,
                    'one_over_rtt': 1.0 / rtt
                })
                print(f"RTT={rtt:3d}: Throughput={throughput:.6f} packets/tick, "
                      f"Predicted={predicted:.6f}, Ratio={throughput/predicted:.4f}")
    
    print("\n" + "=" * 80)
    print("Testing Sliding Window Protocol WITH 1% Loss")
    print("=" * 80)
    
    # Test with 1% loss
    results_with_loss = {}
    for window_size in window_sizes:
        print(f"\n--- Window Size = {window_size} ---")
        results_with_loss[window_size] = []
        for rtt in rtt_values:
            throughput, packets = run_simulation(rtt, window_size, ticks, loss_ratio=0.01)
            if throughput is not None:
                predicted = window_size / rtt
                results_with_loss[window_size].append({
                    'rtt': rtt,
                    'throughput': throughput,
                    'packets': packets,
                    'predicted': predicted,
                    'one_over_rtt': 1.0 / rtt
                })
                print(f"RTT={rtt:3d}: Throughput={throughput:.6f} packets/tick, "
                      f"Predicted={predicted:.6f}, Ratio={throughput/predicted:.4f}")
    
    # Create plots for different window sizes
    num_windows = len(window_sizes)
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    axes = axes.flatten()
    
    for idx, window_size in enumerate(window_sizes):
        ax = axes[idx]
        
        # Plot no loss
        if window_size in results_no_loss and results_no_loss[window_size]:
            one_over_rtt = [r['one_over_rtt'] for r in results_no_loss[window_size]]
            throughput_no_loss = [r['throughput'] for r in results_no_loss[window_size]]
            predicted = [r['predicted'] for r in results_no_loss[window_size]]
            
            ax.plot(one_over_rtt, throughput_no_loss, 'bo-', 
                   label='No Loss (Simulated)', markersize=8, linewidth=2)
            ax.plot(one_over_rtt, predicted, 'r--', 
                   label=f'Predicted (W/RTT, W={window_size})', linewidth=2)
        
        # Plot with loss
        if window_size in results_with_loss and results_with_loss[window_size]:
            one_over_rtt = [r['one_over_rtt'] for r in results_with_loss[window_size]]
            throughput_with_loss = [r['throughput'] for r in results_with_loss[window_size]]
            
            ax.plot(one_over_rtt, throughput_with_loss, 'gs-', 
                   label='1% Loss (Simulated)', markersize=8, linewidth=2)
        
        ax.set_xlabel('1/RTT (1/ticks)', fontsize=11)
        ax.set_ylabel('Throughput (packets/tick)', fontsize=11)
        ax.set_title(f'Window Size = {window_size}', fontsize=13, fontweight='bold')
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('sliding_window_analysis.png', dpi=300, bbox_inches='tight')
    print("\n" + "=" * 80)
    print("Plot saved as: sliding_window_analysis.png")
    print("=" * 80)
    
    # Create divergence analysis plot
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # Plot 1: Divergence vs RTT for different window sizes (with 1% loss)
    for window_size in window_sizes:
        if window_size in results_with_loss and results_with_loss[window_size]:
            rtts = [r['rtt'] for r in results_with_loss[window_size]]
            divergences = []
            for r in results_with_loss[window_size]:
                div = abs(r['throughput'] - r['predicted']) / r['predicted'] * 100
                divergences.append(div)
            ax1.plot(rtts, divergences, 'o-', label=f'Window={window_size}', 
                    markersize=8, linewidth=2)
    
    ax1.set_xlabel('RTT (ticks)', fontsize=12)
    ax1.set_ylabel('Divergence from Predicted (%)', fontsize=12)
    ax1.set_title('Divergence vs RTT (1% Loss)', fontsize=14, fontweight='bold')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Divergence vs Window Size for different RTTs (with 1% loss)
    rtt_subset = [2, 10, 50, 100]  # Select representative RTTs
    for rtt in rtt_subset:
        divergences = []
        ws = []
        for window_size in window_sizes:
            if window_size in results_with_loss:
                for r in results_with_loss[window_size]:
                    if r['rtt'] == rtt:
                        div = abs(r['throughput'] - r['predicted']) / r['predicted'] * 100
                        divergences.append(div)
                        ws.append(window_size)
                        break
        if divergences and ws:
            ax2.plot(ws, divergences, 'o-', label=f'RTT={rtt}', 
                    markersize=8, linewidth=2)
    
    ax2.set_xlabel('Window Size', fontsize=12)
    ax2.set_ylabel('Divergence from Predicted (%)', fontsize=12)
    ax2.set_title('Divergence vs Window Size (1% Loss)', fontsize=14, fontweight='bold')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('sliding_window_divergence.png', dpi=300, bbox_inches='tight')
    print("Divergence plot saved as: sliding_window_divergence.png")
    print("=" * 80)
    
    # Detailed Analysis
    print("\n" + "=" * 80)
    print("DETAILED ANALYSIS")
    print("=" * 80)
    
    for window_size in window_sizes:
        print(f"\n{'='*60}")
        print(f"Window Size = {window_size}")
        print(f"{'='*60}")
        
        print("\n1. Throughput vs W/RTT Relationship (No Loss):")
        if window_size in results_no_loss:
            for r in results_no_loss[window_size]:
                ratio = r['throughput'] / r['predicted'] if r['predicted'] > 0 else 0
                print(f"   RTT={r['rtt']:3d}: Actual/Predicted = {ratio:.4f} "
                      f"({r['throughput']:.6f}/{r['predicted']:.6f})")
        
        print("\n2. Effect of 1% Loss:")
        if window_size in results_no_loss and window_size in results_with_loss:
            for no_loss, with_loss in zip(results_no_loss[window_size], 
                                         results_with_loss[window_size]):
                degradation = ((no_loss['throughput'] - with_loss['throughput']) / 
                              no_loss['throughput'] * 100)
                divergence_with_loss = (abs(with_loss['throughput'] - with_loss['predicted']) / 
                                       with_loss['predicted'] * 100)
                
                print(f"   RTT={no_loss['rtt']:3d}: "
                      f"Degradation={degradation:.2f}%, "
                      f"Divergence={divergence_with_loss:.2f}%")
    
    print("\n" + "=" * 80)
    print("CROSS-PARAMETER ANALYSIS")
    print("=" * 80)
    
    print("\n1. How does divergence change with RTT (for each window size)?")
    for window_size in window_sizes:
        if window_size in results_with_loss and len(results_with_loss[window_size]) > 1:
            first = results_with_loss[window_size][0]
            last = results_with_loss[window_size][-1]
            div_first = abs(first['throughput'] - first['predicted']) / first['predicted'] * 100
            div_last = abs(last['throughput'] - last['predicted']) / last['predicted'] * 100
            trend = "DECREASING" if div_last < div_first else "INCREASING"
            print(f"   Window={window_size:3d}: RTT {first['rtt']} to {last['rtt']}, "
                  f"divergence {div_first:.2f}% to {div_last:.2f}% ({trend})")
    
    print("\n2. How does divergence change with window size (for each RTT)?")
    for rtt in [2, 10, 50, 100]:
        divs = []
        for window_size in window_sizes:
            if window_size in results_with_loss:
                for r in results_with_loss[window_size]:
                    if r['rtt'] == rtt:
                        div = abs(r['throughput'] - r['predicted']) / r['predicted'] * 100
                        divs.append((window_size, div))
                        break
        if len(divs) > 1:
            trend = "DECREASING" if divs[-1][1] < divs[0][1] else "INCREASING"
            print(f"   RTT={rtt:3d}: Window {divs[0][0]} to {divs[-1][0]}, "
                  f"divergence {divs[0][1]:.2f}% to {divs[-1][1]:.2f}% ({trend})")

if __name__ == "__main__":
    main()
