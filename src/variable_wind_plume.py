"""Synthetic variable-wind plume visualization.

This script creates a deterministic plume micro-demo using a
simple Lagrangian particle model, random-walk diffusion, and relative density
snapshots.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter


# Model settings
SEED = 20260519
DT_SECONDS = 5.0
TOTAL_TIME_SECONDS = 15 * 60
SNAPSHOT_MINUTES = [2, 5, 10, 15]
SNAPSHOT_SECONDS = [minute * 60 for minute in SNAPSHOT_MINUTES]
RELEASE_PARTICLES_PER_STEP = 150
TOTAL_RELEASED_PARTICLES = int(TOTAL_TIME_SECONDS / DT_SECONDS) * RELEASE_PARTICLES_PER_STEP
SOURCE_SPREAD_STD = 18.0
DIFFUSION_K = 24.0
VELOCITY_PERTURBATION_STD = 0.16
DENSITY_PERCENTILE = 99.2
DISPLAY_GAMMA = 0.48
DENSITY_NORMALIZATION = (
    "Global 99.2nd-percentile normalization across all panels, followed by "
    "power-law display scaling with gamma = 0.48"
)

VORTEX_CENTER = (1850.0, 330.0)
VORTEX_RADIUS = 560.0
VORTEX_ANGULAR_SPEED = 0.0027
VORTEX_U_SLOWDOWN = 0.42

X_LIMITS = (-500.0, 3500.0)
Y_LIMITS = (-1500.0, 1500.0)
SOURCE = (0.0, 0.0)

FIGURE_BASENAME = "synthetic_variable_wind_plume_four_frame"


# Synthetic wind field
def wind_field(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return prescribed synthetic wind components for coordinates x and y."""
    dx = x - VORTEX_CENTER[0]
    dy = y - VORTEX_CENTER[1]
    vortex_weight = np.exp(-(dx**2 + dy**2) / (2.0 * VORTEX_RADIUS**2))

    u = (
        2.85
        + 0.22 * np.sin(2.0 * np.pi * y / 2600.0)
        - VORTEX_U_SLOWDOWN * vortex_weight
    )
    v = 0.55 * np.sin(2.0 * np.pi * x / 2400.0) + 0.25 * np.cos(
        2.0 * np.pi * y / 1900.0
    )

    # Synthetic localized swirl region to create downrange plume deformation.
    u += -VORTEX_ANGULAR_SPEED * dy * vortex_weight
    v += VORTEX_ANGULAR_SPEED * dx * vortex_weight

    shear_weight = np.exp(-((y - 180.0) ** 2) / (2.0 * 900.0**2))
    v += 0.32 * np.tanh((x - 2450.0) / 520.0) * shear_weight
    return u, v


# Particle transport
def simulate_particles() -> dict[int, tuple[np.ndarray, np.ndarray]]:
    """Advect and diffuse synthetic particles, returning requested snapshots."""
    rng = np.random.default_rng(SEED)
    x = np.empty(0, dtype=float)
    y = np.empty(0, dtype=float)
    diffusion_step_std = np.sqrt(2.0 * DIFFUSION_K * DT_SECONDS)
    snapshots: dict[int, tuple[np.ndarray, np.ndarray]] = {}

    for step in range(1, int(TOTAL_TIME_SECONDS / DT_SECONDS) + 1):
        new_x = SOURCE[0] + rng.normal(0.0, SOURCE_SPREAD_STD, RELEASE_PARTICLES_PER_STEP)
        new_y = SOURCE[1] + rng.normal(0.0, SOURCE_SPREAD_STD, RELEASE_PARTICLES_PER_STEP)
        x = np.concatenate((x, new_x))
        y = np.concatenate((y, new_y))

        if x.size:
            u, v = wind_field(x, y)
            u += rng.normal(0.0, VELOCITY_PERTURBATION_STD, x.size)
            v += rng.normal(0.0, VELOCITY_PERTURBATION_STD, y.size)
            x += u * DT_SECONDS + rng.normal(0.0, diffusion_step_std, x.size)
            y += v * DT_SECONDS + rng.normal(0.0, diffusion_step_std, y.size)

        elapsed_seconds = int(round(step * DT_SECONDS))
        if elapsed_seconds in SNAPSHOT_SECONDS:
            snapshots[elapsed_seconds] = (x.copy(), y.copy())

    return snapshots


# Density conversion
def density_grid(
    x: np.ndarray,
    y: np.ndarray,
    x_edges: np.ndarray,
    y_edges: np.ndarray,
) -> np.ndarray:
    """Convert particle positions into smoothed relative tracer density."""
    hist, _, _ = np.histogram2d(y, x, bins=[y_edges, x_edges])
    return gaussian_filter(hist, sigma=1.85)


# Figure generation
def make_figure(snapshots: dict[int, tuple[np.ndarray, np.ndarray]], project_root: Path) -> None:
    """Create and save the four-frame plume figure."""
    plt.rcParams.update(
        {
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.labelsize": 11,
            "figure.titlesize": 18,
            "figure.dpi": 140,
        }
    )

    x_edges = np.linspace(*X_LIMITS, 170)
    y_edges = np.linspace(*Y_LIMITS, 130)
    extent = [X_LIMITS[0], X_LIMITS[1], Y_LIMITS[0], Y_LIMITS[1]]

    all_densities = [
        density_grid(*snapshots[seconds], x_edges=x_edges, y_edges=y_edges)
        for seconds in SNAPSHOT_SECONDS
    ]
    global_scale = np.percentile(
        np.concatenate([grid.ravel() for grid in all_densities]), DENSITY_PERCENTILE
    )
    if global_scale <= 0:
        global_scale = 1.0
    # Gamma scaling is used only for display so faint plume edges remain visible.
    all_densities = [
        np.clip(grid / global_scale, 0.0, 1.0) ** DISPLAY_GAMMA
        for grid in all_densities
    ]

    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.4), sharex=True, sharey=True)
    axes_flat = axes.ravel()

    quiver_x = np.linspace(-250.0, 3250.0, 10)
    quiver_y = np.linspace(-1250.0, 1250.0, 7)
    qx, qy = np.meshgrid(quiver_x, quiver_y)
    qu, qv = wind_field(qx, qy)

    image = None
    for ax, seconds, density in zip(axes_flat, SNAPSHOT_SECONDS, all_densities):
        image = ax.imshow(
            density,
            origin="lower",
            extent=extent,
            cmap="magma",
            vmin=0.0,
            vmax=1.0,
            interpolation="bilinear",
            aspect="auto",
        )
        ax.quiver(
            qx,
            qy,
            qu,
            qv,
            color="white",
            alpha=0.56,
            scale=45,
            width=0.0028,
            headwidth=3.4,
            headlength=4.6,
        )
        ax.scatter(
            [SOURCE[0]],
            [SOURCE[1]],
            marker="*",
            s=135,
            c="#28f7b2",
            edgecolor="black",
            linewidth=0.75,
            zorder=5,
            label="Synthetic source",
        )
        ax.set_title(f"t = {seconds // 60} min")
        ax.set_xlim(X_LIMITS)
        ax.set_ylim(Y_LIMITS)
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
        ax.grid(color="white", alpha=0.12, linewidth=0.6)
        ax.set_facecolor("#120a24")

    fig.suptitle("Synthetic Plume Transport in a Variable Wind Field", y=0.985)

    if image is None:
        raise RuntimeError("No density panels were generated.")

    colorbar = fig.colorbar(image, ax=axes_flat, shrink=0.88, pad=0.025)
    colorbar.set_label("Display-scaled relative tracer density")

    figures_dir = project_root / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    png_path = figures_dir / f"{FIGURE_BASENAME}.png"
    pdf_path = figures_dir / f"{FIGURE_BASENAME}.pdf"
    fig.savefig(png_path, bbox_inches="tight", dpi=220)
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)


# Run summary
def write_run_summary(project_root: Path) -> None:
    """Write reproducibility metadata for the run."""
    outputs_dir = project_root / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)
    summary_path = outputs_dir / "run_summary.txt"

    generated_paths = [
        f"figures/{FIGURE_BASENAME}.png",
        f"figures/{FIGURE_BASENAME}.pdf",
    ]

    summary = f"""Variable-Wind Plume Run Summary
Generated: {datetime.now().isoformat(timespec="seconds")}

Random seed: {SEED}
Domain: x = {X_LIMITS[0]:.0f} to {X_LIMITS[1]:.0f} m, y = {Y_LIMITS[0]:.0f} to {Y_LIMITS[1]:.0f} m
Source: ({SOURCE[0]:.0f}, {SOURCE[1]:.0f})
Release mode: continuous source release
Particle release rate: {RELEASE_PARTICLES_PER_STEP} particles every {DT_SECONDS:.1f} s
Total released particles: {TOTAL_RELEASED_PARTICLES}
Source injection spread: {SOURCE_SPREAD_STD:.1f} m standard deviation
Timestep: {DT_SECONDS:.1f} s
Total simulation time: {TOTAL_TIME_SECONDS / 60:.0f} min
Snapshot times: {", ".join(str(minute) for minute in SNAPSHOT_MINUTES)} min
Diffusion coefficient K: {DIFFUSION_K:.1f} m^2/s
Stochastic velocity perturbation: Gaussian perturbation with {VELOCITY_PERTURBATION_STD:.2f} m/s standard deviation each timestep
Density normalization method: {DENSITY_NORMALIZATION}

Prescribed wind field:
Base flow: eastward mean flow with broad sinusoidal crosswind variability.
Downrange vortex / eddy: center = ({VORTEX_CENTER[0]:.0f}, {VORTEX_CENTER[1]:.0f}) m, radius = {VORTEX_RADIUS:.0f} m, angular speed = {VORTEX_ANGULAR_SPEED:.4f} 1/s.
Additional shear zone: mild downrange tanh crosswind shear centered near x = 2450 m.
u(x, y) includes 2.85 m/s eastward flow, weak y-dependent sinusoidal variability, local vortex slowdown, and swirl u component.
v(x, y) includes broad x/y sinusoidal variability, the local swirl v component, and mild downrange shear.

Generated outputs:
{chr(10).join(f"- {path}" for path in generated_paths)}

"""
    summary_path.write_text(summary, encoding="utf-8")


# Entry point
def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    snapshots = simulate_particles()
    missing = sorted(set(SNAPSHOT_SECONDS) - set(snapshots))
    if missing:
        raise RuntimeError(f"Missing snapshots at seconds: {missing}")

    make_figure(snapshots, project_root)
    write_run_summary(project_root)
    print(f"Saved four-frame figure and summary under: {project_root}")


if __name__ == "__main__":
    main()
