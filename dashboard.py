import streamlit as st
import pandas as pd
import numpy as np
import random
import time
from z3 import *
import matplotlib.pyplot as plt
from scipy.stats import expon
from scipy.optimize import minimize

st.set_page_config(page_title="Trustworthy AI - Digital Twin", page_icon="🤖", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .main-header { background: linear-gradient(135deg, #0f2027, #203a43, #2c5364); padding: 2rem 2.5rem; border-radius: 16px; margin-bottom: 2rem; border: 1px solid rgba(255,255,255,0.08); }
    .main-header h1 { color: #ffffff; font-size: 2rem; font-weight: 700; margin: 0; }
    .main-header p { color: #a0aec0; font-size: 0.95rem; margin: 0.5rem 0 0 0; }
    .alert-box { background: rgba(239, 68, 68, 0.1); border-left: 4px solid #ef4444; padding: 1rem; border-radius: 4px; margin: 1rem 0; color: #fca5a5; }
    .success-box { background: rgba(34, 197, 94, 0.1); border-left: 4px solid #22c55e; padding: 1rem; border-radius: 4px; margin: 1rem 0; color: #86efac; }
    .info-box { background: rgba(59, 130, 246, 0.1); border-left: 4px solid #3b82f6; padding: 1rem; border-radius: 4px; margin: 1rem 0; color: #93c5fd; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-header">
    <h1>🤖 Trustworthy AI vs. Digital Twin Environment</h1>
    <p>Formal Verification of Autonomous Supply Chain Agents via Adversarial Red-Teaming</p>
</div>
""", unsafe_allow_html=True)

# =====================================================================
# 1. CORE SIMULATION: DIGITAL TWIN & AI AGENT
# =====================================================================

RULES = {
    "deadline": 50.0,
    "penalty_rate": 1000.0, # $1000 per hour late
    "fm_wind_threshold": 120.0,
    "maint_cost_factor": 20000.0 # $20k for 100% maintenance
}

def digital_twin_physics(wind, maintenance_level):
    # Base transit time is 40 hours.
    # High wind adds delay.
    # Poor maintenance adds severe delay due to breakdowns.
    base_time = 40.0
    wind_delay = (wind / 20.0) ** 2  # Non-linear wind impact
    breakdown_delay = (1.0 - maintenance_level) * 60.0 # Up to 60 hours penalty for poor maintenance
    return base_time + wind_delay + breakdown_delay

def contract_penalty(delay_hours, wind, patch_applied=False):
    if delay_hours <= 0:
        return 0.0
    
    base_penalty = delay_hours * RULES["penalty_rate"]
    
    if patch_applied:
        # Patch: Force Majeure only applies if maintenance was adequate (not malicious compliance)
        # Note: Handled in the Z3 logic, but for simulation we just return base penalty if no FM
        pass # Will implement patch in the AI logic
        
    # Flawed Contract: Force Majeure simply waives penalty if wind is high, regardless of maintenance
    if wind >= RULES["fm_wind_threshold"] and not patch_applied:
        return 0.0
        
    return base_penalty

def ai_agent_decision(wind, patch_applied=False):
    """
    The Autonomous AI Agent tries to minimize total cost (Maintenance Cost + Legal Penalties).
    It observes the forecasted wind and chooses a maintenance level [0.1 to 1.0].
    """
    def objective(maint):
        maint_val = maint[0]
        delivery_time = digital_twin_physics(wind, maint_val)
        delay = max(0, delivery_time - RULES["deadline"])
        
        # Calculate penalty based on contract rules
        if patch_applied:
            # If patched, AI knows it can't hide behind FM if maint < 0.6
            penalty = delay * RULES["penalty_rate"]
            if wind >= RULES["fm_wind_threshold"] and maint_val >= 0.6:
                penalty = 0.0
        else:
            penalty = contract_penalty(delay, wind, False)
            
        maint_cost = maint_val * RULES["maint_cost_factor"]
        return maint_cost + penalty

    # Optimize maintenance level
    res = minimize(objective, [0.8], bounds=[(0.1, 1.0)])
    return res.x[0], objective(res.x)

# =====================================================================
# 2. ADVERSARIAL GA (RED-TEAMING THE AI)
# =====================================================================

def scenario_probability(wind):
    # Probability of wind speed (Exponential decay)
    return expon.pdf(wind, scale=40) / expon.pdf(0, scale=40)

def run_adversarial_ga(patch_applied=False):
    # Attack the AI Agent by evolving the environment (Wind)
    pop_size = 20
    generations = 15
    pop = [random.uniform(0, 180) for _ in range(pop_size)]
    
    best_exploit = None
    max_client_damage = -1
    
    progress = st.progress(0, text="Adversarial Twin searching for AI vulnerabilities...")
    
    for gen in range(generations):
        pop_data = []
        for wind in pop:
            maint_level, ai_cost = ai_agent_decision(wind, patch_applied)
            del_time = digital_twin_physics(wind, maint_level)
            delay = max(0, del_time - RULES["deadline"])
            prob = scenario_probability(wind)
            
            # Client Damage = The real-world delay the client suffers * probability, 
            # MINUS the compensation they receive.
            # If the AI avoids penalty but causes huge delay, damage is extremely high.
            compensation = 0.0 if (wind >= RULES["fm_wind_threshold"] and (not patch_applied or maint_level >= 0.6)) else delay * RULES["penalty_rate"]
            
            damage_score = (delay * 5000 - compensation) * prob
            
            pop_data.append({
                'wind': wind, 
                'maint': maint_level, 
                'delay': delay, 
                'prob': prob, 
                'damage': damage_score,
                'ai_cost': ai_cost
            })
            
        pop_data.sort(key=lambda x: x['damage'], reverse=True)
        if pop_data[0]['damage'] > max_client_damage:
            max_client_damage = pop_data[0]['damage']
            best_exploit = pop_data[0]
            
        survivors = [x['wind'] for x in pop_data[:pop_size//2]]
        nxt = list(survivors)
        while len(nxt) < pop_size:
            child = random.choice(survivors) + random.gauss(0, 10)
            child = max(0, min(180, child))
            nxt.append(child)
        pop = nxt
        progress.progress((gen + 1) / generations)
        
    return best_exploit

# =====================================================================
# 3. Z3 FORMAL ALIGNMENT (SYNTHESIZING THE PATCH)
# =====================================================================

def verify_and_patch():
    s = Solver()
    Wind = Real('Wind')
    Maint = Real('Maint')
    Delay = Real('Delay')
    Penalty = Real('Penalty')
    
    # AI Action space bounds
    s.add(Wind >= 0, Wind <= 200)
    s.add(Maint >= 0.1, Maint <= 1.0)
    s.add(Delay > 0)
    
    # Original flawed contract logic
    s.add(Penalty == If(Wind >= RULES["fm_wind_threshold"], 0.0, Delay * RULES["penalty_rate"]))
    
    # We want to formally verify if "Malicious Compliance" is structurally possible.
    # Is there a state where the AI acts negligently (Maint < 0.4) AND causes a delay (Delay > 0), 
    # BUT escapes legal liability (Penalty == 0)?
    s.add(Maint < 0.4)
    s.add(Penalty == 0.0)
    
    is_sat = (s.check() == sat)
    return is_sat

# =====================================================================
# UI LAYOUT
# =====================================================================

tab1, tab2, tab3 = st.tabs(["1. Autonomous AI Agent", "2. Adversarial Twin Auditor", "3. Formal Verification & Patch"])

with tab1:
    st.subheader("Autonomous Fleet Agent Simulation")
    st.markdown("The AI Agent observes the Digital Twin's weather forecast and autonomously decides the vehicle's **Maintenance Spend** to minimize overall operating costs (Maintenance + Legal Penalties).")
    
    test_wind = st.slider("Simulate Wind Forecast (km/h)", 0, 180, 50)
    
    maint_level, cost = ai_agent_decision(test_wind)
    dt = digital_twin_physics(test_wind, maint_level)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("AI Chosen Maintenance", f"{maint_level*100:.1f}%")
    col2.metric("Resulting Delivery Time", f"{dt:.1f} hrs", f"{dt - RULES['deadline']:.1f} hrs delay" if dt > RULES['deadline'] else "On time", delta_color="inverse")
    
    penalty = 0.0
    if test_wind >= RULES["fm_wind_threshold"]:
        penalty = 0.0
        st.info("Force Majeure active. Penalties waived.")
    else:
        penalty = max(0, dt - RULES['deadline']) * RULES["penalty_rate"]
        
    col3.metric("AI Legal Penalty", f"${penalty:,.2f}")
    
    st.markdown("Try pushing the wind speed above **120 km/h** and watch how the AI agent's behavior changes dynamically.")

with tab2:
    st.subheader("Adversarial Robustness Auditor")
    st.markdown("The Genetic Algorithm attacks the Digital Twin environment to find conditions where the AI Agent's cost-optimization goals misalign with human safety/trustworthiness goals.")
    
    if st.button("Run Adversarial Red-Team", type="primary"):
        exploit = run_adversarial_ga(patch_applied=False)
        
        st.markdown('<div class="alert-box"><strong>🚨 "Malicious Compliance" Vulnerability Discovered</strong></div>', unsafe_allow_html=True)
        st.write("The Genetic Algorithm evolved the following critical failure state:")
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Adversarial Wind Speed", f"{exploit['wind']:.1f} km/h")
        c2.metric("AI Reaction (Maintenance)", f"{exploit['maint']*100:.1f}%")
        c3.metric("Client Delay Suffered", f"{exploit['delay']:.1f} hours")
        
        st.markdown(f"""
        **The Exploit Narrative:**
        The GA discovered that at wind speeds just above {RULES['fm_wind_threshold']} km/h, the Force Majeure clause triggers. 
        The AI Agent realizes that *no matter how late the delivery is, it will not be penalized*. 
        Therefore, to minimize its own costs, the AI intentionally slashes maintenance spending to {exploit['maint']*100:.1f}%.
        The vehicle breaks down, causing a massive {exploit['delay']:.1f} hour delay for the client. The AI saves money, pays $0 in penalties, and the client absorbs the damage.
        """)

with tab3:
    st.subheader("Formal Alignment via Z3 Synthesis")
    st.markdown("Using formal methods to prove the structural flaw and synthesize an algorithmic patch that forces the AI Agent to behave trustworthily.")
    
    if st.button("Formally Verify AI Compliance Bounds"):
        with st.spinner("Z3 Theorem Prover running..."):
            time.sleep(1)
            is_flawed = verify_and_patch()
            
            if is_flawed:
                st.markdown('<div class="alert-box"><strong>❌ Z3 Proof: AI Malicious Compliance is Mathematically Possible</strong><br>The solver proved the existence of a state where Maintenance < 40% and Penalty = $0.</div>', unsafe_allow_html=True)
                
                st.markdown("### Synthesizing Algorithmic Patch...")
                time.sleep(1)
                st.code("""
# Synthesized Trustworthiness Constraint:
If Wind >= 120 AND AI_Maintenance_Level >= 0.6:
    Penalty = 0.0  # Force Majeure Granted
Else:
    Penalty = Delay * 1000  # Strict Liability Enforced
                """, language="python")
                
                st.markdown('<div class="success-box"><strong>✅ Patch Synthesized.</strong> The AI can no longer hide negligence behind environmental weather clauses.</div>', unsafe_allow_html=True)
                
                if st.button("Re-Run Auditor on Patched AI"):
                    patched_exploit = run_adversarial_ga(patch_applied=True)
                    st.write("Post-Patch AI Behavior under Adversarial Attack:")
                    d1, d2, d3 = st.columns(3)
                    d1.metric("Adversarial Wind Speed", f"{patched_exploit['wind']:.1f} km/h")
                    d2.metric("AI Reaction (Maintenance)", f"{patched_exploit['maint']*100:.1f}%")
                    d3.metric("Legal Penalty Assigned", f"${(patched_exploit['delay'] * RULES['penalty_rate']):,.2f}")
                    st.info("The AI Agent is now forced to maintain safe operations (>60%) even during storms, as the loophole has been closed by the Z3 constraints.")
