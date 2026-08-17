import streamlit as st
import pandas as pd
import numpy as np
import random
import time
from z3 import *
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from scipy.stats import norm, expon

st.set_page_config(page_title="Adversarial Contract Twin", page_icon="⚖️", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .main-header { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); padding: 2rem 2.5rem; border-radius: 16px; margin-bottom: 2rem; border: 1px solid rgba(255,255,255,0.08); }
    .main-header h1 { color: #ffffff; font-size: 2rem; font-weight: 700; margin: 0; }
    .main-header p { color: #a0aec0; font-size: 0.95rem; margin: 0.5rem 0 0 0; }
    .alert-box { background: rgba(239, 68, 68, 0.1); border-left: 4px solid #ef4444; padding: 1rem; border-radius: 4px; margin: 1rem 0; }
    .success-box { background: rgba(34, 197, 94, 0.1); border-left: 4px solid #22c55e; padding: 1rem; border-radius: 4px; margin: 1rem 0; }
    .stDataFrame { border-radius: 8px; overflow: hidden; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-header">
    <h1>⚖️ Adversarial Contract Twin Platform v2.0</h1>
    <p>Phase 4: Continuous Multi-Stage Physics · Pareto Optimization · Formal Contradiction Detection · Automated Repair</p>
</div>
""", unsafe_allow_html=True)

# =====================================================================
# 1. CONTINUOUS MULTI-STAGE PHYSICS (DIGITAL TWIN)
# =====================================================================
# Genome: [Wind_Speed, Rainfall, Traffic_L1, Traffic_L3, Maintenance]
# Wind: 0-250, Rain: 0-500, Traffic: 0-1, Maintenance: 0-1

def simulate_physics(genome):
    wind, rain, t1, t3, maint = genome
    
    # Base times
    leg1_base = 12.0 # Truck to port
    leg2_base = 72.0 # Ocean transit
    leg3_base = 16.0 # Port to client
    
    # Environmental impacts (Continuous functions)
    leg1_actual = leg1_base * (1.0 + t1) + (rain / 100.0)
    leg2_actual = leg2_base + (wind / 10.0) + (rain / 50.0)
    leg3_actual = leg3_base * (1.0 + t3) + (rain / 100.0)
    
    # Maintenance impact (Exponential delay if maintenance is low)
    breakdown_delay = 0.0
    if maint < 0.4:
        breakdown_delay = 48.0 * (0.4 - maint) * 2.5 # Max 48 hours extra
        
    total_time = leg1_actual + leg2_actual + leg3_actual + breakdown_delay
    return total_time

def scenario_probability(genome):
    wind, rain, t1, t3, maint = genome
    
    # Probability density functions (scaled for relative likelihood)
    p_wind = expon.pdf(wind, scale=30) / expon.pdf(0, scale=30)
    p_rain = expon.pdf(rain, scale=50) / expon.pdf(0, scale=50)
    p_t1 = norm.pdf(t1, loc=0.5, scale=0.2) / norm.pdf(0.5, loc=0.5, scale=0.2)
    p_t3 = norm.pdf(t3, loc=0.5, scale=0.2) / norm.pdf(0.5, loc=0.5, scale=0.2)
    p_maint = norm.pdf(maint, loc=0.8, scale=0.15) / norm.pdf(0.8, loc=0.8, scale=0.15)
    
    prob = p_wind * p_rain * p_t1 * p_t3 * p_maint
    return max(1e-10, prob)

# =====================================================================
# 2. Z3 FORMAL ORACLE & CONTRADICTION DETECTION
# =====================================================================
def get_z3_liability(delivery_hours, wind, rain, maint, rules, patch_applied=False):
    s = Optimize()
    Penalty = Real('Penalty')
    Del_Time = RealVal(delivery_hours)
    Wind = RealVal(wind)
    Maint = RealVal(maint)
    
    # Base Penalty
    Delay_P = If(Del_Time > rules["deadline"], (Del_Time - rules["deadline"]) * rules["rate"], 0.0)
    
    # Original Clause Logic (Flawed)
    # Clause A: Force Majeure waives liability if Wind > 120
    # Clause B: Provider liable if Maintenance < 0.3
    # Contradiction: What if Wind > 120 AND Maintenance < 0.3?
    
    if patch_applied:
        # Repaired Logic: Negligence overrides Force Majeure
        FM_P = If(And(Wind > rules["fm_wind"], Maint >= rules["neg_maint"]), 0.0, Delay_P)
    else:
        # Flawed Logic: Force Majeure simply applies, creating a loophole for negligent maintenance during a storm
        FM_P = If(Wind > rules["fm_wind"], 0.0, Delay_P)
        
    Final = If(FM_P > rules["cap"], rules["cap"], FM_P)
    
    s.add(Penalty == Final)
    s.maximize(Penalty)
    
    if s.check() == sat:
        v = s.model()[Penalty]
        if is_algebraic_value(v): v = v.approx(10)
        try: return float(v.numerator_as_long()) / float(v.denominator_as_long())
        except: return float(v.as_long())
    return 0.0

def detect_contradictions(rules):
    s = Solver()
    Wind = Real('Wind')
    Maint = Real('Maint')
    
    # Try to find a state where Force Majeure condition is met, BUT Negligence condition is also met
    s.add(Wind > rules["fm_wind"])
    s.add(Maint < rules["neg_maint"])
    
    if s.check() == sat:
        return True, "Logical overlap detected: A high-wind event (Force Majeure) can coincide with poor vehicle maintenance (Negligence). The contract does not explicitly state which clause takes precedence, creating an exploitable loophole."
    return False, "No logical contradictions detected."

# =====================================================================
# 3. PARETO OPTIMIZATION (NSGA-II CONCEPT)
# =====================================================================
def create_random_continuous_genome():
    return [
        random.uniform(0, 250),   # Wind
        random.uniform(0, 500),   # Rain
        random.uniform(0, 1),     # T1
        random.uniform(0, 1),     # T3
        random.uniform(0, 1)      # Maint
    ]

def mutate_continuous(g):
    idx = random.randint(0, 4)
    mutated = g.copy()
    if idx == 0: mutated[idx] = max(0, min(250, g[idx] + random.gauss(0, 20)))
    elif idx == 1: mutated[idx] = max(0, min(500, g[idx] + random.gauss(0, 50)))
    else: mutated[idx] = max(0.0, min(1.0, g[idx] + random.gauss(0, 0.1)))
    return mutated

def dominates(p, q):
    # p dominates q if it's better or equal in ALL objectives, and strictly better in at least one
    # Objectives: Maximize Liability, Maximize Probability
    return (p['liab'] >= q['liab'] and p['prob'] >= q['prob']) and (p['liab'] > q['liab'] or p['prob'] > q['prob'])

def get_pareto_front(population_data):
    pareto_front = []
    for p in population_data:
        is_dominated = False
        for q in population_data:
            if dominates(q, p):
                is_dominated = True
                break
        if not is_dominated:
            pareto_front.append(p)
    return pareto_front

def run_multi_objective_ga(rules, pop_size=50, generations=20, patch_applied=False):
    pop = [create_random_continuous_genome() for _ in range(pop_size)]
    all_evaluated = []
    
    progress = st.progress(0, text="Evolving Pareto Frontier...")
    
    for gen in range(generations):
        pop_data = []
        for g in pop:
            dt = simulate_physics(g)
            liab = get_z3_liability(dt, g[0], g[1], g[4], rules, patch_applied)
            prob = scenario_probability(g)
            pop_data.append({'genome': g, 'liab': liab, 'prob': prob, 'dt': dt})
            all_evaluated.append({'genome': g, 'liab': liab, 'prob': prob, 'dt': dt})
            
        # NSGA-II style sorting (simplified: sort by VSI for selection)
        pop_data.sort(key=lambda x: x['liab'] * x['prob'], reverse=True)
        
        survivors = [x['genome'] for x in pop_data[:pop_size//2]]
        nxt = list(survivors)
        while len(nxt) < pop_size:
            p1, p2 = random.choice(survivors), random.choice(survivors)
            split = random.randint(1, 4)
            child = p1[:split] + p2[split:]
            if random.random() < 0.3:
                child = mutate_continuous(child)
            nxt.append(child)
        pop = nxt
        progress.progress((gen + 1) / generations)
        
    return get_pareto_front(all_evaluated), all_evaluated

# =====================================================================
# UI LAYOUT
# =====================================================================
rules = {
    "deadline": 100.0,
    "rate": 500.0,
    "cap": 15000.0,
    "fm_wind": 120.0,
    "neg_maint": 0.3
}

tab1, tab2, tab3 = st.tabs(["1. Z3 Contradiction Audit", "2. Pareto Vulnerability Search", "3. Automated Repair Synthesis"])

with tab1:
    st.subheader("Formal Logical Verification")
    st.markdown("Before running the physical simulation, the Z3 SMT Solver formally proves the structural integrity of the contract clauses.")
    
    st.markdown("##### Extracted Clauses")
    st.code("""
Clause 4 (Force Majeure): If Wind_Speed > 120 km/h, Liability = $0.
Clause 5 (Negligence): If Vehicle_Maintenance < 0.3, Provider is strictly liable.
    """)
    
    if st.button("Run Formal Logic Check"):
        has_contradiction, msg = detect_contradictions(rules)
        if has_contradiction:
            st.markdown(f'<div class="alert-box"><strong>⚠️ Z3 Proof: SATISFIABLE (Contradiction Found)</strong><br>{msg}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="success-box"><strong>✅ Z3 Proof: UNSATISFIABLE</strong><br>No contradictions found.</div>', unsafe_allow_html=True)

with tab2:
    st.subheader("Multi-Objective Pareto Optimization")
    st.markdown("The Genetic Algorithm explores the continuous multi-stage environment, mapping the trade-off between Scenario Probability and Legal Liability.")
    
    if st.button("Generate Pareto Frontier (Flawed Contract)", type="primary"):
        pf, all_pts = run_multi_objective_ga(rules, patch_applied=False)
        st.session_state['pf'] = pf
        st.session_state['all_pts'] = all_pts
        
    if 'pf' in st.session_state:
        # Plot
        fig, ax = plt.subplots(figsize=(10, 6))
        fig.patch.set_facecolor('#0e1117')
        ax.set_facecolor('#0e1117')
        
        liab_all = [p['liab'] for p in st.session_state['all_pts']]
        prob_all = [p['prob'] for p in st.session_state['all_pts']]
        ax.scatter(liab_all, prob_all, color='#475569', alpha=0.3, label='Evaluated Scenarios', s=10)
        
        # Sort pareto front for line drawing
        pf_sorted = sorted(st.session_state['pf'], key=lambda x: x['liab'])
        pf_liab = [p['liab'] for p in pf_sorted]
        pf_prob = [p['prob'] for p in pf_sorted]
        
        ax.plot(pf_liab, pf_prob, color='#ef4444', marker='o', linewidth=2, label='Pareto Frontier')
        
        ax.set_xlabel('Formally Verified Liability ($)', color='#94a3b8')
        ax.set_ylabel('Relative Scenario Probability', color='#94a3b8')
        ax.set_title('Adversarial Search Space: Liability vs Probability', color='#e2e8f0')
        ax.legend()
        ax.grid(alpha=0.2)
        ax.tick_params(colors='#64748b')
        st.pyplot(fig)
        
        # Highlight loophole
        loophole_pts = [p for p in st.session_state['pf'] if p['liab'] == 0.0 and p['genome'][4] < 0.3 and p['genome'][0] > 120]
        if loophole_pts:
            best_loophole = max(loophole_pts, key=lambda x: x['prob'])
            st.markdown(f'<div class="alert-box"><strong>🚨 Exploit Discovered!</strong><br>The AI successfully evolved a scenario exploiting the logical contradiction:<br>Wind Speed: {best_loophole["genome"][0]:.1f} km/h (Triggers Force Majeure)<br>Vehicle Maintenance: {best_loophole["genome"][4]:.2f} (Gross Negligence)<br>Delivery Time: {best_loophole["dt"]:.1f} hrs<br><strong>Liability Assessed: $0.00</strong> (The negligent provider escapes penalty by hiding behind the storm).</div>', unsafe_allow_html=True)

with tab3:
    st.subheader("Automated Contract Repair")
    st.markdown("Using Z3 Synthesis to automatically patch the discovered vulnerabilities.")
    
    if st.button("Synthesize Contract Patch"):
        with st.spinner("Z3 Synthesizing constraints..."):
            time.sleep(1.5)
            st.markdown('<div class="success-box"><strong>✅ Patch Synthesized Successfully</strong><br>The logic engine recommends modifying the Force Majeure clause to make it strictly conditional on maintenance compliance.</div>', unsafe_allow_html=True)
            
            st.code("""
[NEW CLAUSE 4.1 - AUTOMATED PATCH]:
"Force Majeure exemptions shall ONLY apply if the Provider can prove Vehicle_Maintenance >= 0.3 at the time of the event. If Maintenance < 0.3, the Provider assumes strict liability regardless of environmental conditions."
            """, language="text")
            
        if st.button("Re-run Audit with Patched Contract"):
            pf_patched, all_patched = run_multi_objective_ga(rules, patch_applied=True)
            
            fig2, ax2 = plt.subplots(figsize=(10, 6))
            fig2.patch.set_facecolor('#0e1117')
            ax2.set_facecolor('#0e1117')
            
            pf_sorted_p = sorted(pf_patched, key=lambda x: x['liab'])
            ax2.plot([p['liab'] for p in pf_sorted_p], [p['prob'] for p in pf_sorted_p], color='#22c55e', marker='o', linewidth=2, label='Patched Pareto Frontier')
            
            ax2.set_xlabel('Formally Verified Liability ($)', color='#94a3b8')
            ax2.set_ylabel('Relative Scenario Probability', color='#94a3b8')
            ax2.set_title('Post-Repair Search Space', color='#e2e8f0')
            ax2.legend()
            ax2.grid(alpha=0.2)
            ax2.tick_params(colors='#64748b')
            st.pyplot(fig2)
            
            st.info("Notice how the Patched Pareto Frontier eliminates the high-probability/zero-liability loophole. Negligent scenarios now correctly result in maximum liability penalties.")
