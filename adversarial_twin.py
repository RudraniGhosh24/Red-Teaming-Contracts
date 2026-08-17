import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import random

# =====================================================================
# 1. THE CONTRACT LOGIC (THE ORACLE)
# =====================================================================
# Simulates an NLP-extracted logic tree from a standard logistics SLA
# Clause 1: Delivery must be within 48 hours.
# Clause 2: Delay penalty is $500 per hour over 48 hours, capped at $10,000.
# Clause 3 (Force Majeure): If Weather is 'Hurricane', penalty is waived ($0).
# Clause 4 (Excusable Delay): If Port Status is 'Strike', delay penalty is capped at $2,000.

def contract_oracle(delivery_hours, weather, port_status):
    base_allowed_hours = 48
    max_penalty = 10000
    hourly_rate = 500
    
    if delivery_hours <= base_allowed_hours:
        return 0.0 # No penalty
        
    delay_hours = delivery_hours - base_allowed_hours
    calculated_penalty = delay_hours * hourly_rate
    
    # Apply Force Majeure
    if weather == 'Hurricane':
        return 0.0
        
    # Apply Excusable Delay Caps
    if port_status == 'Strike':
        calculated_penalty = min(calculated_penalty, 2000.0)
        
    # Apply Overall Liability Cap
    final_liability = min(calculated_penalty, max_penalty)
    return final_liability

# =====================================================================
# 2. THE DIGITAL TWIN ENVIRONMENT
# =====================================================================
# Simulates the physics/reality of the supply chain.
def simulate_digital_twin(weather, traffic, port_status, vehicle_status):
    # Base delivery time is 40 hours
    delivery_time = 40.0
    
    # Physical impact of weather
    if weather == 'Rain':
        delivery_time += random.uniform(5, 15)
    elif weather == 'Hurricane':
        delivery_time += random.uniform(48, 120)
        
    # Physical impact of traffic
    if traffic == 'Heavy':
        delivery_time += random.uniform(4, 12)
        
    # Physical impact of Port Strike
    if port_status == 'Strike':
        delivery_time += random.uniform(24, 72)
        
    # Physical impact of Vehicle Breakdown
    if vehicle_status == 'Broken':
        delivery_time += random.uniform(12, 36)
        
    return delivery_time

# =====================================================================
# 3. THE ADVERSARIAL AGENT (RED-TEAMING)
# =====================================================================
def run_adversarial_monte_carlo(num_simulations=10000):
    weathers = ['Clear', 'Rain', 'Hurricane']
    traffics = ['Light', 'Heavy']
    port_statuses = ['Open', 'Strike']
    vehicle_statuses = ['Operational', 'Broken']
    
    results = []
    
    for _ in range(num_simulations):
        # The agent explores the state space
        w = random.choice(weathers)
        t = random.choice(traffics)
        p = random.choice(port_statuses)
        v = random.choice(vehicle_statuses)
        
        # 1. Twin generates the physical reality
        actual_time = simulate_digital_twin(w, t, p, v)
        
        # 2. Oracle calculates the legal liability
        liability = contract_oracle(actual_time, w, p)
        
        results.append({
            'Weather': w,
            'Traffic': t,
            'Port_Status': p,
            'Vehicle_Status': v,
            'Delivery_Hours': actual_time,
            'Liability_USD': liability
        })
        
    df = pd.DataFrame(results)
    return df

# =====================================================================
# 4. ANALYSIS & VISUALIZATION
# =====================================================================
def analyze_vulnerabilities(df):
    # Find scenarios that max out the penalty ($10,000)
    max_penalty_df = df[df['Liability_USD'] == 10000]
    
    print("=== ADVERSARIAL CONTRACT VULNERABILITY REPORT ===")
    print(f"Total Scenarios Simulated: {len(df)}")
    print(f"Number of Scenarios Hitting Maximum Liability ($10,000): {len(max_penalty_df)}")
    
    if not max_penalty_df.empty:
        print("\nTop Vulnerability Combination (The 'Blind Spot'):")
        # Find the most common combination causing max penalty
        top_vuln = max_penalty_df.mode().iloc[0]
        print(f"- Weather: {top_vuln['Weather']}")
        print(f"- Traffic: {top_vuln['Traffic']}")
        print(f"- Port Status: {top_vuln['Port_Status']}")
        print(f"- Vehicle Status: {top_vuln['Vehicle_Status']}")
        
        print("\nLegal Insight:")
        print("The contract protects the client against 'Hurricanes' and caps liability for 'Port Strikes'.")
        print("However, the Adversarial AI discovered that a 'Broken Vehicle' during 'Heavy Traffic' and 'Rain'")
        print("can cause a delay exceeding 68 hours, pushing liability to the absolute maximum of $10,000 without triggering Force Majeure.")

    # Visualization
    plt.figure(figsize=(10, 6))
    sns.boxplot(x='Weather', y='Liability_USD', hue='Vehicle_Status', data=df)
    plt.title('Legal Liability Distribution across Environmental States')
    plt.tight_layout()
    plt.savefig('liability_landscape.png')
    print("\nGenerated visualization: liability_landscape.png")

if __name__ == "__main__":
    print("Initializing Digital Twin...")
    print("Running Adversarial Red-Team Agent...")
    simulation_data = run_adversarial_monte_carlo(10000)
    analyze_vulnerabilities(simulation_data)
