# Urban Sustainability Optimizer

A municipal decision-support hackathon prototype for Oakville, Ontario. It allocates a limited budget across urban heat, stormwater, biodiversity, and energy efficiency, while incorporating social equity.

## Run locally

Requires Python 3.10–3.12. From this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Windows activation: `.venv\Scripts\activate`. Open the local URL printed by Streamlit (normally http://localhost:8501).

## Demo

1. Use the default $5 million budget and select Optimize investment.
2. Switch map layers and compare before/after risk.
3. Change the budget or prioritize stormwater; optimize again.
4. Open Investment plan to inspect quantities and costs, and export CSV.
5. Increase the equity spending floor to demonstrate a policy constraint.

## Model

Integer decision variables represent quantities of each intervention in each neighborhood. Continuous variables represent achievable risk reduction, capped by baseline need. The objective is a weighted sum of risk reductions with an equity uplift, minus a tiny spending penalty. Constraints include total budget, installation capacities, shared rooftop capacity, and a minimum share of actual expenditure in priority areas. SciPy/HiGHS solves the MILP with an eight-second limit and 1% relative gap target; feasible incumbents may be returned without certification.

## Data and limitations

The 12 neighborhood names and approximate map positions are illustrative. All risk, equity, cost, capacity, and benefit inputs are synthetic; no municipal dataset is integrated. Results are not real environmental predictions. The model assumes additive intervention effects with a saturation cap, static costs, and equal neighborhood weighting; it does not simulate hydrology, actual energy use, or causal effects. Equity is a synthetic index, not an official vulnerability classification. Basemap tiles require internet. No AI model or external API is required. Replace CSV inputs with verified geospatial and research-backed data for further development.

## Tests

`python -m unittest -v` checks budget, equity, capacities, rooftop constraints, accounting, and bounded risk reductions under four scenarios. `python -m py_compile app.py optimizer.py` checks syntax. Streamlit UI needs a local runtime check after installing dependencies.

## Deploy

Push this directory to a GitHub repository, then select app.py as the entry point in Streamlit Community Cloud. No secrets required. Do not commit the virtual environment.
