# Synthetic Variable-Wind Plume Micro-Demo

A compact Python demo that visualizes how a continuously released tracer plume changes shape in a prescribed variable wind field.

## What the Model Does

The script releases particles from a point source at `(0, 0)`, advances them through a two-dimensional velocity field, adds random-walk diffusion, and reconstructs the plume as four smoothed density snapshots.

The wind field combines:

- base eastward transport,
- crosswind variation,
- a localized downrange eddy,
- mild shear,
- and weak stochastic velocity perturbations.

The density map is built from particle positions with a 2D histogram, Gaussian smoothing, shared percentile normalization, and gamma display scaling. The display scaling helps show the faint outer plume structure alongside the brighter core.

## Main Output

Running the script creates:

- `figures/synthetic_variable_wind_plume_four_frame.png`
- `figures/synthetic_variable_wind_plume_four_frame.pdf`
- `outputs/run_summary.txt`

## How to Run

```bash
pip install -r requirements.txt
python src/variable_wind_plume.py
```

## Model Settings

Key settings are defined near the top of `src/variable_wind_plume.py`:

- domain: `x = -500 to 3500 m`, `y = -1500 to 1500 m`
- source: `(0, 0)`
- timestep: `5 s`
- total simulation time: `15 min`
- snapshots: `2, 5, 10, 15 min`
- release rate: `150 particles` per timestep
- diffusion coefficient: `K = 24 m^2/s`
- density display: global percentile normalization plus gamma scaling

## Repository Structure

```text
synthetic-plume-variable-wind/
|-- README.md
|-- requirements.txt
|-- .gitignore
|-- src/
|   `-- variable_wind_plume.py
|-- figures/
|   |-- synthetic_variable_wind_plume_four_frame.png
|   `-- synthetic_variable_wind_plume_four_frame.pdf
`-- outputs/
    `-- run_summary.txt
```
