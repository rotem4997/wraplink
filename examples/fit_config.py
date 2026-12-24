"""Print the settings of Villa's fit_spiral.py used in our tests, for FIT_SPIRAL_CONFIG_OVERRIDES."""

import json
import sys

z0, z1, seed = (
    int(v) for v in sys.argv[1:4]
)  # full-size voxels; the fit works at level 2
print(
    json.dumps(
        {
            "z_begin": z0 // 4,
            "z_end": z1 // 4,
            "fit_volume_level": 2,
            "optimizer_random_seed": seed,
            "optimizer_num_training_steps": 1200,
            "optimizer_learning_rate": 0.0003,
            # The last 200 steps pull the sheets onto whole windings. Points that do not lie on a
            # piece are left out of that: Villa pulls them one by one, which tore a test fit apart.
            "loss_start_patch_dt": 1000,
            "loss_weight_unattached_pcl_dt": 0.0,
            "input_use_winding_inference": False,
            "input_use_outer_shell": False,
            "input_use_fibers": False,
            "dense_spacing_mode": "grad_mag",
            "loss_weight_dense_spacing": 60.0,
            "loss_weight_dense_spacing_density": 0.0,
            "loss_weight_shell_outer": 0.0,
            "model_flow_bounds_radius": 1700,
            "model_initial_dr_per_winding": 16.0,
            "model_flow_voxel_resolution": 32,
            "output_first_winding": 10,
            "shell_outer_winding_idx": 100,
            "sample_count_points_per_patch": 300,
            "sample_count_dense_normal_points": 15000,
            "sample_count_relative_winding_pcls": 500,
        }
    )
)
