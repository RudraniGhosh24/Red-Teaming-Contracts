import random
import matplotlib.pyplot as plt
import numpy as np
from z3 import *
import json

# =====================================================================
# 1. Z3 SMT SOLVER: THE FORMAL LEGAL ORACLE
# =====================================================================
def evaluate_contract_z3(delivery_hours, weather_code, port_code):
    """
    Uses Microsoft Z3 SMT Solver to formally prove the liability.
    weather_code: 0=Clear, 1=Rain, 2=Hurricane
    port_code: 0=Open, 1=Strike
    """
    s = Optimize()
    
    # Define variables
    Penalty = Real('Penalty')
    Del_Time = Real('Del_Time')
    Weather = Int('Weather')
    Port = Int('Port')
    
    # Apply facts from the Digital Twin
    s.add(Del_Time == delivery_hours)
    s.add(Weather == weather_code)
    s.add(Port == port_code)
    
    # Contract Logic encoded as constraints
    base_hours = 48.0
    hourly_rate = 500.0
    max_cap = 10000.0
    
    # If on time, penalty is 0
    s.add(Implies(Del_Time <= base_hours, Penalty == 0))
    
    # If delayed, calculate base penalty
    Delay_Penalty = If(Del_Time > base_hours, (Del_Time - base_hours) * hourly_rate, 0.0)
    
    # Force Majeure Clause
    FM_Penalty = If(Weather == 2, 0.0, Delay_Penalty)
    
    # Excusable Delay Clause
    Excusable_Penalty = If(Port == 1, 
                          If(FM_Penalty > 2000.0, 2000.0, FM_Penalty), 
                          FM_Penalty)
    
    # Overall Liability Cap
    Final_Liability = If(Excusable_Penalty > max_cap, max_cap, Excusable_Penalty)
    
    s.add(Penalty == Final_Liability)
    
    # We want to find the penalty
    s.maximize(Penalty)
    
    if s.check() == sat:
        m = s.model()
        # Extract the value as float
        penalty_val = m[Penalty]
        if is_algebraic_value(penalty_val):
            penalty_val = penalty_val.approx(10)
        
        try:
            val = float(penalty_val.numerator_as_long()) / float(penalty_val.denominator_as_long())
        except:
            # Handle integers
            val = float(penalty_val.as_long())
        return val
    return 0.0

# =====================================================================
# 2. THE DIGITAL TWIN ENVIRONMENT
# =====================================================================
def simulate_physics(genome):
    """
    Genome: [Weather, Traffic, Port, Vehicle]
    Weather: 0=Clear, 1=Rain, 2=Hurricane
    Traffic: 0=Light, 1=Heavy
    Port: 0=Open, 1=Strike
    Vehicle: 0=Op, 1=Broken
    """
    w, t, p, v = genome
    delivery_time = 40.0
    
    # Deterministic simulation for stable GA fitness
    # Weather
    if w == 1: delivery_time += 15
    elif w == 2: delivery_time += 72
    
    # Traffic
    if t == 1: delivery_time += 12
    
    # Port
    if p == 1: delivery_time += 48
    
    # Vehicle
    if v == 1: delivery_time += 36
    
    return delivery_time

# =====================================================================
# 3. GENETIC ALGORITHM (ADVERSARIAL RED-TEAMER)
# =====================================================================
def create_random_genome():
    return [
        random.choice([0, 1, 2]), # Weather
        random.choice([0, 1]),    # Traffic
        random.choice([0, 1]),    # Port
        random.choice([0, 1])     # Vehicle
    ]

def fitness(genome):
    # 1. Physics Engine
    del_time = simulate_physics(genome)
    # 2. Legal Oracle
    liability = evaluate_contract_z3(del_time, genome[0], genome[2])
    return liability

def crossover(parent1, parent2):
    split = random.randint(1, 3)
    return parent1[:split] + parent2[split:]

def mutate(genome):
    g = genome.copy()
    idx = random.randint(0, 3)
    if idx == 0: g[0] = random.choice([0, 1, 2])
    else: g[idx] = 1 - g[idx]
    return g

def run_genetic_algorithm(pop_size=20, generations=15):
    population = [create_random_genome() for _ in range(pop_size)]
    history = []
    
    for gen in range(generations):
        # Evaluate fitness
        pop_fitness = [(g, fitness(g)) for g in population]
        pop_fitness.sort(key=lambda x: x[1], reverse=True)
        
        # Track max fitness this generation
        max_fit = pop_fitness[0][1]
        history.append(max_fit)
        
        # Select top 50%
        survivors = [x[0] for x in pop_fitness[:pop_size//2]]
        
        # Breed new generation
        next_gen = survivors.copy()
        while len(next_gen) < pop_size:
            p1 = random.choice(survivors)
            p2 = random.choice(survivors)
            child = crossover(p1, p2)
            if random.random() < 0.2: # 20% mutation rate
                child = mutate(child)
            next_gen.append(child)
            
        population = next_gen
        
    best_genome = pop_fitness[0][0]
    best_liability = pop_fitness[0][1]
    
    return history, best_genome, best_liability

# =====================================================================
# 4. RANDOM SEARCH BASELINE
# =====================================================================
def run_random_search(evaluations):
    best_liability = 0
    history = []
    for _ in range(evaluations):
        g = create_random_genome()
        fit = fitness(g)
        if fit > best_liability:
            best_liability = fit
        history.append(best_liability)
    return history

# =====================================================================
# 5. EXECUTION & VISUALIZATION
# =====================================================================
if __name__ == "__main__":
    print("Running Genetic Algorithm Adversarial Search...")
    ga_history, best_g, best_l = run_genetic_algorithm(pop_size=20, generations=15)
    
    print("\nRunning Random Search Baseline (300 evaluations to match GA)...")
    rs_history = run_random_search(evaluations=20*15)
    
    print("\n=== FORMAL VULNERABILITY DISCOVERY ===")
    weather_map = {0: 'Clear', 1: 'Rain', 2: 'Hurricane'}
    traffic_map = {0: 'Light', 1: 'Heavy'}
    port_map = {0: 'Open', 1: 'Strike'}
    veh_map = {0: 'Operational', 1: 'Broken'}
    
    print(f"Worst-Case Liability Discovered: ${best_l}")
    print(f"- Weather: {weather_map[best_g[0]]}")
    print(f"- Traffic: {traffic_map[best_g[1]]}")
    print(f"- Port: {port_map[best_g[2]]}")
    print(f"- Vehicle: {veh_map[best_g[3]]}")
    
    # Expand GA history to match evaluations for plotting
    ga_eval_history = []
    for gen_max in ga_history:
        ga_eval_history.extend([gen_max] * 20)
        
    plt.figure(figsize=(10, 6))
    plt.plot(ga_eval_history, label='Genetic Algorithm (Adversarial AI)', linewidth=2)
    plt.plot(rs_history, label='Monte Carlo Random Search (Baseline)', linestyle='--', linewidth=2)
    plt.title('Adversarial Contract Vulnerability Search: GA vs Random Baseline')
    plt.xlabel('Simulation Evaluations')
    plt.ylabel('Maximum Contract Liability Discovered ($)')
    plt.legend()
    plt.grid(True)
    plt.savefig('ga_vs_random.png')
    print("\nSaved visualization: ga_vs_random.png")
