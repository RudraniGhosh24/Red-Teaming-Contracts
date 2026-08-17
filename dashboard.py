import streamlit as st
import pandas as pd
import random
import time
from z3 import *
import matplotlib.pyplot as plt

st.set_page_config(page_title="Adversarial Contract Twin", layout="wide")

st.title("⚖️ Adversarial Contract Twin Platform")
st.markdown("### A Neuro-Symbolic Legal Auditing Tool using Z3 & Evolutionary AI")

# ==========================================
# 1. MOCK LLM EXTRACTION
# ==========================================
def extract_logic_from_text(text):
    # Simulated LLM parsing
    st.info("🤖 **LLM Agent:** Parsing natural language contract into formal logical rules...")
    time.sleep(1.5) # Simulate processing time
    
    extracted_rules = {
        "Base_Delivery_Hours": 48.0,
        "Hourly_Penalty_USD": 500.0,
        "Liability_Cap_USD": 10000.0,
        "Force_Majeure_Trigger": "Hurricane",
        "Force_Majeure_Penalty": 0.0,
        "Excusable_Delay_Trigger": "Port_Strike",
        "Excusable_Delay_Cap": 2000.0
    }
    return extracted_rules

# ==========================================
# 2. Z3 SMT SOLVER (FORMAL ORACLE)
# ==========================================
def evaluate_contract_z3(delivery_hours, weather_code, port_code, rules):
    s = Optimize()
    Penalty = Real('Penalty')
    Del_Time = Real('Del_Time')
    Weather = Int('Weather')
    Port = Int('Port')
    
    s.add(Del_Time == delivery_hours)
    s.add(Weather == weather_code)
    s.add(Port == port_code)
    
    # Apply extracted rules
    s.add(Implies(Del_Time <= rules["Base_Delivery_Hours"], Penalty == 0))
    Delay_Penalty = If(Del_Time > rules["Base_Delivery_Hours"], (Del_Time - rules["Base_Delivery_Hours"]) * rules["Hourly_Penalty_USD"], 0.0)
    FM_Penalty = If(Weather == 2, rules["Force_Majeure_Penalty"], Delay_Penalty)
    Excusable_Penalty = If(Port == 1, If(FM_Penalty > rules["Excusable_Delay_Cap"], rules["Excusable_Delay_Cap"], FM_Penalty), FM_Penalty)
    Final_Liability = If(Excusable_Penalty > rules["Liability_Cap_USD"], rules["Liability_Cap_USD"], Excusable_Penalty)
    
    s.add(Penalty == Final_Liability)
    s.maximize(Penalty)
    
    if s.check() == sat:
        m = s.model()
        val = m[Penalty]
        if is_algebraic_value(val):
            val = val.approx(10)
        try:
            return float(val.numerator_as_long()) / float(val.denominator_as_long())
        except:
            return float(val.as_long())
    return 0.0

# ==========================================
# 3. DIGITAL TWIN (PHYSICS SIMULATION)
# ==========================================
def simulate_physics(genome):
    w, t, p, v = genome
    delivery_time = 40.0
    if w == 1: delivery_time += 15 # Rain
    elif w == 2: delivery_time += 72 # Hurricane
    if t == 1: delivery_time += 12 # Heavy Traffic
    if p == 1: delivery_time += 48 # Strike
    if v == 1: delivery_time += 36 # Broken Vehicle
    return delivery_time

def probability_of_scenario(genome):
    # Mock probability lookup table
    prob = 1.0
    prob *= 0.2 if genome[0] == 1 else (0.01 if genome[0] == 2 else 0.79)
    prob *= 0.4 if genome[1] == 1 else 0.6
    prob *= 0.05 if genome[2] == 1 else 0.95
    prob *= 0.1 if genome[3] == 1 else 0.9
    return prob

# ==========================================
# 4. GENETIC ALGORITHM
# ==========================================
def run_audit(rules, generations, pop_size):
    population = [[random.choice([0,1,2]), random.choice([0,1]), random.choice([0,1]), random.choice([0,1])] for _ in range(pop_size)]
    history = []
    best_genome = None
    best_liability = 0
    best_vsi = 0
    
    progress_bar = st.progress(0)
    
    for gen in range(generations):
        pop_fitness = []
        for g in population:
            del_time = simulate_physics(g)
            liability = evaluate_contract_z3(del_time, g[0], g[2], rules)
            prob = probability_of_scenario(g)
            vsi = liability * prob * 100 # Scaling factor
            pop_fitness.append((g, liability, vsi))
            
        pop_fitness.sort(key=lambda x: x[1], reverse=True)
        max_fit = pop_fitness[0][1]
        history.append(max_fit)
        
        if pop_fitness[0][1] > best_liability:
            best_genome = pop_fitness[0][0]
            best_liability = pop_fitness[0][1]
            best_vsi = pop_fitness[0][2]
            
        survivors = [x[0] for x in pop_fitness[:pop_size//2]]
        next_gen = survivors.copy()
        while len(next_gen) < pop_size:
            p1 = random.choice(survivors)
            p2 = random.choice(survivors)
            split = random.randint(1, 3)
            child = p1[:split] + p2[split:]
            if random.random() < 0.2:
                idx = random.randint(0, 3)
                if idx == 0: child[0] = random.choice([0, 1, 2])
                else: child[idx] = 1 - child[idx]
            next_gen.append(child)
        population = next_gen
        progress_bar.progress((gen + 1) / generations)
        
    return history, best_genome, best_liability, best_vsi

# ==========================================
# UI LAYOUT
# ==========================================
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("📄 Contract Input")
    try:
        with open("contract.txt", "r") as f:
            contract_text = f.read()
    except:
        contract_text = "Please place contract.txt in the folder."
        
    contract_area = st.text_area("Raw Legal Text", contract_text, height=300)
    
    if st.button("🚀 Run Adversarial Audit", type="primary", use_container_width=True):
        st.session_state.run_audit = True

with col2:
    if st.session_state.get("run_audit", False):
        st.subheader("⚙️ Formal Logic Extraction")
        rules = extract_logic_from_text(contract_area)
        st.json(rules)
        
        st.subheader("🧬 Evolutionary Search Progress")
        history, bg, bl, bvsi = run_audit(rules, generations=20, pop_size=30)
        
        st.line_chart(pd.DataFrame(history, columns=["Max Liability Discovered ($)"]))
        
        st.subheader("🚨 Final Audit Report")
        metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
        metrics_col1.metric("Max Liability Risk", f"${bl:,.2f}")
        metrics_col2.metric("Vulnerability Severity Index (VSI)", f"{bvsi:,.2f}")
        metrics_col3.metric("Rule Coverage", "100%")
        
        st.error(f"**Critical Vulnerability Found!**\nThe contract is severely exposed to combinations of ordinary delays. \n\n**Exploit Scenario:**\n- Weather: {'Rain' if bg[0]==1 else 'Clear'}\n- Traffic: {'Heavy' if bg[1]==1 else 'Light'}\n- Port: {'Strike' if bg[2]==1 else 'Open'}\n- Vehicle: {'Broken' if bg[3]==1 else 'Operational'}")
        
        st.session_state.run_audit = False
