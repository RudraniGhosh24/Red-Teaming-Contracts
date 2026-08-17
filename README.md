# Adversarial Contract Twin Platform

This repository contains the codebase for the Adversarial Contract Twin Platform, a neuro-symbolic system that uses formal verification (Z3 SMT Solver) and Evolutionary Machine Learning (Genetic Algorithms) to test Service Level Agreements (SLAs).

## Features
* **Z3 SMT Solver**: Encodes legal logic into formal mathematical constraints.
* **Genetic Algorithm**: Evolves simulated physical supply chain scenarios (weather, traffic, etc.) to discover edge-case liabilities.
* **Digital Twin Simulation**: Models physical transit times based on environmental factors.
* **Streamlit Dashboard**: Provides an interactive UI for evaluating contract vulnerabilities.

## Usage
1. Install dependencies:
```bash
pip install z3-solver streamlit pandas matplotlib
```
2. Run the dashboard:
```bash
streamlit run dashboard.py
```
