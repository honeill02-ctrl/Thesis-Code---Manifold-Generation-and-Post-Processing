"""
Fusion 360 Script: Manifold Parameter Variation Generator
Generates 500-600 variations of a manifold design using Latin Hypercube Sampling
and exports RGB PNG images with custom coloring.

BEFORE RUNNING:
1. Open your manifold design in Fusion 360 (any format - doesn't need to be saved as .f3d)
2. Update the OUTPUT_FOLDER and CSV_OUTPUT_PATH in the USER CONFIGURATION section below
3. Set the min/max ranges for your parameters
4. Ensure the sketches "Inlet2prong" and "Outlet2prong" exist in your design
5. Run this script from Scripts and Add-Ins menu (Tools → Scripts and Add-Ins)

The script works on whatever file is currently open - no need to specify a file path!

Author: Generated for InfoGAN training dataset
"""

import adsk.core
import adsk.fusion
import traceback
import os
import csv
import math
from datetime import datetime

# ============================================================================
# USER CONFIGURATION - MODIFY THESE PATHS
# ============================================================================

# NOTE: No need to specify a Fusion file path!
# Just open your manifold design in Fusion 360 before running this script.

# Folder where PNG images will be saved
OUTPUT_FOLDER = r"C:\Users\honei\OneDrive\Documents\0. Final Year Subjects\Thesis Work\0. Harry's Work\5. Harry Training Data Generation\Generated Manifold Data\RGB images"  # User's actual path

# CSV file to store parameter values for each image (OPTIONAL)
# Set to None if you don't want a CSV file, or provide a full path like:
# CSV_OUTPUT_PATH = r"C:\Users\honei\OneDrive\Documents\0. Final Year Subjects\Thesis Work\0. Harry's Work\5. Harry Training Data Generation\Generated Manifold Data\parameters.csv"
CSV_OUTPUT_PATH = None  # No CSV file

# ============================================================================
# PARAMETER CONFIGURATION
# ============================================================================

INLET1_PARAMETERS = {
    'Inlet1_Prong_Width': {'min': 1.0, 'max': 5.0},
    'Inlet1_Prong_Gap':   {'min': 2.0, 'max': 14.0},   # Must be >= Inlet1_Prong_Width + 1
    'Inlet1_Stem_Length': {'min': 1.0, 'max': 10.0},
    'Inlet1_Base_Width':  {'min': 1.0, 'max': 5.0},
    'Inlet1_Base_Length': {'min': 1.0, 'max': 10.0},
}

INLET2_PARAMETERS = {
    'Inlet2_Prong_Width': {'min': 1.5, 'max': 5.0},
    'Inlet2_Prong_Gap':   {'min': 2.0, 'max': 14.0},   # Must be >= Inlet2_Prong_Width + 1
    'Inlet2_Stem_Length': {'min': 1.5, 'max': 10.0},
    'Inlet2_Base_Width':  {'min': 1.5, 'max': 5.0},
    'Inlet2_Base_Length': {'min': 1.5, 'max': 10.0},
}

INLET3_PARAMETERS = {
    'Inlet3_Prong_Width': {'min': 1.5, 'max': 5.0},
    'Inlet3_Prong_Gap':   {'min': 3.0, 'max': 9.0},
    'Inlet3_Stem_Length': {'min': 1.0, 'max': 10.0},
    'Inlet3_Base_Length': {'min': 1.0, 'max': 10.0},
}

# Inlet4 (Inletteardrop) parameters
INLET4_PARAMETERS = {
    'Inlet4_Circle_Diam': {'min': 3, 'max': 7.0},
    'Inlet4_Tail_Length': {'min': 1.0, 'max': 7.0},
    'Inlet4_2nd_Row_Gap': {'min': 3, 'max': 11.0},
    'Inlet4_1st_Row_Spacing': {'min': 3, 'max': 8.0},
    'Inlet4_2nd_Row_Spacing': {'min': 2, 'max': 11.0},
}

# Inlet5 (Inletpillars) parameters
INLET5_PARAMETERS = {
    'Inlet5_1st_Row_Gaps': {'min': 0.6, 'max': 2.2},   # a
    'Inlet5_2nd_Row_Gaps': {'min': 0.6, 'max': 2.2},   # b
    'Inlet5_3rd_Row_Gaps': {'min': 0.6, 'max': 2.2},   # c
    'Inlet5_4th_Row_Gaps': {'min': 0.6, 'max': 2.3},   # d
    'Inlet5_1st_Row_Diam': {'min': 0.4, 'max': 1.2},   # e
    'Inlet5_Row_Spacing': {'min': 2.6, 'max': 4.225},  # f
}

# Inlet6 (Inletbrush) parameters
INLET6_PARAMETERS = {
    'Inlet6_Header_Width': {'min': 3.0, 'max': 4.0},      # a
    'Inlet6_1st_Prong_Gap': {'min': 0.5, 'max': 4.0},     # b
    'Inlet6_1st_Prong_Width': {'min': 1.5, 'max': 4.0},   # c
    'Inlet6_2nd_Prong_Gap': {'min': 0.5, 'max': 4.0},     # d
    'Inlet6_2nd_Prong_Width': {'min': 1.5, 'max': 4.0},   # e
    'Inlet6_3rd_Prong_Gap': {'min': 0.5, 'max': 4.0},     # f
    'Inlet6_3rd_Prong_Width': {'min': 1.5, 'max': 4.0},   # g
}

# Inlet7 (Inletpillarsmk2) parameters - separated from Inlet5 so constraints can diverge independently
INLET7_PARAMETERS = {
    'Inlet7_2nd_Row_Gaps': {'min': 3.10, 'max': 7.45},   # b
    'Inlet7_3rd_Row_Gaps': {'min': 5.31, 'max': 12.11},   # c
    'Inlet7_1st_Row_Diam': {'min': 2.04, 'max': 3.91},   # e
    'Inlet7_Row_Spacing': {'min': 4.17, 'max': 4.97},  # f
}

OUTLET1_PARAMETERS = {
    'Outlet1_Prong_Width': {'min': 1.0, 'max': 5.0},
    'Outlet1_Prong_Gap':   {'min': 2.0, 'max': 14.0},  # Must be >= Outlet1_Prong_Width + 1
    'Outlet1_Stem_Length': {'min': 1.0, 'max': 10.0},
    'Outlet1_Base_Width':  {'min': 1.0, 'max': 5.0},
    'Outlet1_Base_Length': {'min': 1.0, 'max': 10.0},
}

OUTLET2_PARAMETERS = {
    'Outlet2_Prong_Width': {'min': 1.5, 'max': 5.0},
    'Outlet2_Prong_Gap':   {'min': 2.0, 'max': 14.0},  # Must be >= Outlet2_Prong_Width + 1
    'Outlet2_Stem_Length': {'min': 1.5, 'max': 10.0},
    'Outlet2_Base_Width':  {'min': 1.5, 'max': 5.0},
    'Outlet2_Base_Length': {'min': 1.5, 'max': 10.0},
}

OUTLET3_PARAMETERS = {
    'Outlet3_Prong_Width': {'min': 1.5, 'max': 5.0},
    'Outlet3_Prong_Gap':   {'min': 3.0, 'max': 9.0},
    'Outlet3_Stem_Length': {'min': 1.0, 'max': 10.0},
    'Outlet3_Base_Length': {'min': 1.0, 'max': 10.0},
}

# Outlet4 (Outletteardrop) parameters
OUTLET4_PARAMETERS = {
    'Outlet4_Circle_Diam': {'min': 3, 'max': 7.0},
    'Outlet4_Tail_Length': {'min': 1.0, 'max': 7.0},
    'Outlet4_2nd_Row_Gap': {'min': 3, 'max': 11.0},
    'Outlet4_1st_Row_Spacing': {'min': 3, 'max': 8.0},
    'Outlet4_2nd_Row_Spacing': {'min': 2, 'max': 11.0},
}

# Outlet5 (Outletpillars) parameters
OUTLET5_PARAMETERS = {
    'Outlet5_1st_Row_Gaps': {'min': 0.6, 'max': 2.2},   # a
    'Outlet5_2nd_Row_Gaps': {'min': 0.6, 'max': 2.2},   # b
    'Outlet5_3rd_Row_Gaps': {'min': 0.6, 'max': 2.2},   # c
    'Outlet5_4th_Row_Gaps': {'min': 0.6, 'max': 2.3},   # d
    'Outlet5_1st_Row_Diam': {'min': 0.4, 'max': 1.2},   # e
    'Outlet5_Row_Spacing': {'min': 2.6, 'max': 4.225},  # f
}

# Outlet6 (Outletbrush) parameters
OUTLET6_PARAMETERS = {
    'Outlet6_Header_Width': {'min': 3.0, 'max': 4.0},      # a
    'Outlet6_1st_Prong_Gap': {'min': 0.5, 'max': 4.0},     # b
    'Outlet6_1st_Prong_Width': {'min': 1.5, 'max': 4.0},   # c
    'Outlet6_2nd_Prong_Gap': {'min': 0.5, 'max': 4.0},     # d
    'Outlet6_2nd_Prong_Width': {'min': 1.5, 'max': 4.0},   # e
    'Outlet6_3rd_Prong_Gap': {'min': 0.5, 'max': 4.0},     # f
    'Outlet6_3rd_Prong_Width': {'min': 1.5, 'max': 4.0},   # g
}

# Outlet7 (Outletpillarsmk2) parameters - same as Inlet7
OUTLET7_PARAMETERS = {
    'Outlet7_2nd_Row_Gaps': {'min': 3.10, 'max': 7.45},   # a
    'Outlet7_3rd_Row_Gaps': {'min': 5.31, 'max': 12.11},   # b
    'Outlet7_1st_Row_Diam': {'min': 2.04, 'max': 3.91},   # c
    'Outlet7_Row_Spacing': {'min': 4.17, 'max': 4.97},  # d
}
# Inlet options sampled by Latin hypercube (categorical latent).
INLET_OPTIONS = [
    {
        'prefix': 'Inlet1',
        'sketch_name': 'Inlet2prong',
        'parameters': INLET1_PARAMETERS,
    },
    {
        'prefix': 'Inlet2',
        'sketch_name': 'Inlet3prong',
        'parameters': INLET2_PARAMETERS,
    },
    {
        'prefix': 'Inlet3',
        'sketch_name': 'Inlet4prong',
        'parameters': INLET3_PARAMETERS,
    },
    {
        'prefix': 'Inlet4',
        'sketch_name': 'Inletteardrop',
        'parameters': INLET4_PARAMETERS,
    },
    {
        'prefix': 'Inlet5',
        'sketch_name': 'Inletpillars',
        'parameters': INLET5_PARAMETERS,
    },
    {
        'prefix': 'Inlet6',
        'sketch_name': 'Inletbrush',
        'parameters': INLET6_PARAMETERS,
    },
    {
        'prefix': 'Inlet7',
        'sketch_name': 'Inletpillarsmk2',
        'parameters': INLET7_PARAMETERS,
    },
]

# Outlet options sampled by Latin hypercube (categorical latent).
OUTLET_OPTIONS = [
    {
        'prefix': 'Outlet1',
        'sketch_name': 'Outlet2prong',
        'parameters': OUTLET1_PARAMETERS,
    },
    {
        'prefix': 'Outlet2',
        'sketch_name': 'Outlet3prong',
        'parameters': OUTLET2_PARAMETERS,
    },
    {
        'prefix': 'Outlet3',
        'sketch_name': 'Outlet4prong',
        'parameters': OUTLET3_PARAMETERS,
    },
    {
        'prefix': 'Outlet4',
        'sketch_name': 'Outletteardrop',
        'parameters': OUTLET4_PARAMETERS,
    },
    {
        'prefix': 'Outlet5',
        'sketch_name': 'Outletpillars',
        'parameters': OUTLET5_PARAMETERS,
    },
    {
        'prefix': 'Outlet6',
        'sketch_name': 'Outletbrush',
        'parameters': OUTLET6_PARAMETERS,
    },
    {
        'prefix': 'Outlet7',
        'sketch_name': 'Outletpillarsmk2',
        'parameters': OUTLET7_PARAMETERS,
    },
]

# Active prefix filters.
# Default to all configured inlets/outlets so every prefix is active.
ACTIVE_INLET_PREFIXES = [
    'Inlet4'
]
ACTIVE_OUTLET_PREFIXES = [
    'Outlet3'
]

# Number of samples to generate
# 420 samples per active inlet/outlet combination.
NUM_SAMPLES = 420 * (len(ACTIVE_INLET_PREFIXES) * len(ACTIVE_OUTLET_PREFIXES))

# Pre-validation controls (candidate LHS points tested per inlet/outlet combo)
MAX_PREVALIDATION_CANDIDATES = 500000
PREVALIDATION_BATCH_SIZE = 400
SPECIAL_GEOMETRY_BATCH_SIZE = 2000

# DEBUG MODE: Set to True to inspect where Fusion parameters are found, then exit.
DEBUG_MODE = False

# Sketches to keep visible in every capture
ALWAYS_VISIBLE_SKETCHES = ["Cell"]

# Image dimensions (pixels) - 4x original for better clarity
IMAGE_WIDTH = 77*3   # Original is 77
IMAGE_HEIGHT = 40*3  # Original is 40

# Camera settings - SIMPLE
CAMERA_CENTER_X_MM = 38.5 # Center of view in X direction (shifted left)
CAMERA_CENTER_Y_MM = 20.0    # Center of view in Y direction
CAMERA_ZOOM_MM = 40.2   # Orthographic view extents (smaller = more zoomed in)

# ============================================================================
# LATIN HYPERCUBE SAMPLING IMPLEMENTATION
# ============================================================================

def validate_sample(sample, prefixes):
    """
    Check if a parameter sample meets all constraints.

    Constraint list used by this function:
    `STANDARD` :
     Mapping:
        a = Prong_Width
        b = Prong_Gap
        c = Base_Length
        d = Stem_Length
        e = Base_Width
     Constraints:
        1. b >= a + 1
        2. abs(a - e) <= 2
        3. a + b + c < 20.5
        4. If (a + b) <= 5 then a >= 3
        5. c + d <= 12
        6. If b < c then c >= 2 * a
        7. c > a / 2
    `SPECIAL_GEOMETRY` (applies when prefix is `Inlet3` or `Outlet3`):
      Mapping:
        a = Prong_Width
        b = Prong_Gap
        c = Base_Length
        d = Stem_Length
        Base_Width = a
      Constraints:
        1. Base_Width == a
        2. b >= a + 1
        3. a + 1.5b + c < 20.5
        4. c + d <= 12
        5. (3 * b) + a <= 31
        6. If (b / 2) < c then c >= 2 * a
        7. c > a / 2
        8. (a / 2) / cos(atan((1.5 * b) / (18.5 - c - d))) < d

    `INLET4_ONLY` (applies when prefix == `Inlet4`):
      Mapping:
        c = Inlet4_Circle_Diam
        d = Inlet4_Tail_Length
        e = Inlet4_2nd_Row_Gap
        a = Inlet4_1st_Row_Spacing
        b = Inlet4_2nd_Row_Spacing
      Constraints:
        1. a + b + d <= 17
        2. a > c/2 and b > c/2 and d >= (c/2) + 0.5 and e > c/2
        3. sqrt(b^2 + e^2) > c + 2
        4. a + b - e > (c * sqrt(2)) / 2
        5. a - 1.5 > c/2

    `OUTLET4_ONLY` (applies when prefix == `Outlet4`):
      Mapping:
        c = Outlet4_Circle_Diam
        d = Outlet4_Tail_Length
        e = Outlet4_2nd_Row_Gap
        a = Outlet4_1st_Row_Spacing
        b = Outlet4_2nd_Row_Spacing
      Constraints:
        1. a + b + c/2 <= 17
        2. a > (c/2 + d + 1.5) and b > c/2 and d >= (c/2) + 0.5 and e > c/2
        3. sqrt(b^2 + e^2) > c + 2
        4. a + b - e > (c * sqrt(2)) / 2
        5. a + b - e > d

    `INLET5_OUTLET5_ONLY` (applies when prefix is `Inlet5` or `Outlet5`):
      Mapping:
        a = <prefix>_1st_Row_Gaps
        b = <prefix>_2nd_Row_Gaps
        c = <prefix>_3rd_Row_Gaps
        d = <prefix>_4th_Row_Gaps
        e = <prefix>_1st_Row_Diam
        f = <prefix>_Row_Spacing
      Constraints:
        1. f > (a * 2.5) + e/2 - 1.6
        2. f * 2 > (b * 4.5) + e/2 - 1.6
        3. f * 3 > (c * 6.5) + e/2 - 1.6
        4. f * 4 > (d * 8.5) + e/2 - 1.6
        5. e + 0.1 <= a, b, c, d

    `INLET6_OUTLET6` (applies when prefix is `Inlet6` or `Outlet6`):
      Mapping:
        a = <prefix>_Header_Width
        b = <prefix>_1st_Prong_Gap
        c = <prefix>_1st_Prong_Width
        d = <prefix>_2nd_Prong_Gap
        e = <prefix>_2nd_Prong_Width
        f = <prefix>_3rd_Prong_Gap
        g = <prefix>_3rd_Prong_Width
      Constraints:
        1. a + b + c + d + e + f + g < 20

    `INLET7_ONLY` (applies when prefix is `Inlet7`):
      Mapping:
        a = Inlet7_2nd_Row_Gaps
        b = Inlet7_3rd_Row_Gaps
        c = Inlet7_1st_Row_Diam
        d = Inlet7_Row_Spacing
      Constraints:
        1. d * 2 - a > (c * sqrt(2) / 2)
        2. d * 3 - b > (c * sqrt(2) / 2)
        3. c/2 + 1 <= a
        4. sqrt((b - a - 1.5)^2 + (d - 1.5)^2) + 0.6 > c
        5. 2d + c/2 < 17

    `OUTLET7_ONLY` (applies when prefix is `Outlet7`):
      Mapping:
        a = Outlet7_2nd_Row_Gaps
        b = Outlet7_3rd_Row_Gaps
        c = Outlet7_1st_Row_Diam
        d = Outlet7_Row_Spacing
      Constraints:
        1. d * 2 - a > (c * sqrt(2) / 2)
        2. d * 3 - b > (c * sqrt(2) / 2)
        3. c/2 + 1 <= a
        4. sqrt((b - a - 1.5)^2 + (d - 1.5)^2) + 0.6 > c
        5. 2d + c/2 < 17
    
    Args:
        sample: Dictionary with parameter values
    
    Returns:
        True if valid, False if violates constraints
    """
    for prefix in prefixes:
        prong_width = sample.get(f'{prefix}_Prong_Width', 0)
        prong_gap   = sample.get(f'{prefix}_Prong_Gap', 0)
        stem_length = sample.get(f'{prefix}_Stem_Length', 0)
        base_width  = sample.get(f'{prefix}_Base_Width', 0)
        base_length = sample.get(f'{prefix}_Base_Length', 0)

        if prefix == 'Inlet4':
            # Inlet4 mapping:
            #   c = Circle_Diam, d = Tail_Length, e = 2nd_Row_Gap,
            #   a = 1st_Row_Spacing, b = 2nd_Row_Spacing
            c = sample.get(f'{prefix}_Circle_Diam', 0)
            d = sample.get(f'{prefix}_Tail_Length', 0)
            e = sample.get(f'{prefix}_2nd_Row_Gap', 0)
            a = sample.get(f'{prefix}_1st_Row_Spacing', 0)
            b = sample.get(f'{prefix}_2nd_Row_Spacing', 0)

            # Constraint 1: a + b + d <= 17
            if (a + b + d) > 17.0:
                return False

            # Constraint 2: a > c/2, b > c/2, d >= (c/2) + 0.5, e > c/2
            half_c = c / 2.0
            if not (a > half_c and b > half_c and d >= (half_c + 0.5) and e > half_c):
                return False

            # Constraint 3: sqrt(b^2 + e^2) > c + 2
            if math.sqrt((b * b) + (e * e)) <= (c + 2.0):
                return False

            # Constraint 4: a + b - e > (c * sqrt(2)) / 2
            if (a + b - e) <= ((c * math.sqrt(2.0)) / 2.0):
                return False

            # Constraint 5: a - 1.5 > c/2
            if (a - 1.5) <= (c / 2.0):
                return False
        elif prefix == 'Outlet4':
            # Outlet4 mapping:
            #   c = Circle_Diam, d = Tail_Length, e = 2nd_Row_Gap,
            #   a = 1st_Row_Spacing, b = 2nd_Row_Spacing
            c = sample.get(f'{prefix}_Circle_Diam', 0)
            d = sample.get(f'{prefix}_Tail_Length', 0)
            e = sample.get(f'{prefix}_2nd_Row_Gap', 0)
            a = sample.get(f'{prefix}_1st_Row_Spacing', 0)
            b = sample.get(f'{prefix}_2nd_Row_Spacing', 0)

            # Constraint 1: a + b + c/2 <= 17
            half_c = c / 2.0
            if (a + b + half_c) > 17.0:
                return False

            # Constraint 2: a > (c/2 + d + 1.5) and b > c/2 and d >= (c/2) + 0.5 and e > c/2
            if not (a > (half_c + d + 1.5) and b > half_c and d >= (half_c + 0.5) and e > half_c):
                return False

            # Constraint 3: sqrt(b^2 + e^2) > c + 2
            if math.sqrt((b * b) + (e * e)) <= (c + 2.0):
                return False

            # Constraint 4: a + b - e > (c * sqrt(2)) / 2
            if (a + b - e) <= ((c * math.sqrt(2.0)) / 2.0):
                return False

            # Constraint 5: a + b - e > d
            if (a + b - e) <= d:
                return False
        elif prefix in ('Inlet5', 'Outlet5'):
            # Inlet5/Outlet5 mapping:
            #   a = 1st_Row_Gaps, b = 2nd_Row_Gaps, c = 3rd_Row_Gaps, d = 4th_Row_Gaps,
            #   e = 1st_Row_Diam, f = Row_Spacing
            a = sample.get(f'{prefix}_1st_Row_Gaps', 0)
            b = sample.get(f'{prefix}_2nd_Row_Gaps', 0)
            c = sample.get(f'{prefix}_3rd_Row_Gaps', 0)
            d = sample.get(f'{prefix}_4th_Row_Gaps', 0)
            e = sample.get(f'{prefix}_1st_Row_Diam', 0)
            f = sample.get(f'{prefix}_Row_Spacing', 0)

            # Constraint 1: f > (a * 2.5) + e/2 - 1.6
            if f <= ((a * 2.5) + (e / 2.0) - 1.6):
                return False

            # Constraint 2: f * 2 > (b * 4.5) + e/2 - 1.6
            if (f * 2.0) <= ((b * 4.5) + (e / 2.0) - 1.6):
                return False

            # Constraint 3: f * 3 > (c * 6.5) + e/2 - 1.6
            if (f * 3.0) <= ((c * 6.5) + (e / 2.0) - 1.6):
                return False

            # Constraint 4: f * 4 > (d * 8.5) + e/2 - 1.6
            if (f * 4.0) <= ((d * 8.5) + (e / 2.0) - 1.6):
                return False

            # Constraint 5: e + 0.1 <= a, b, c, d
            if (e + 0.1) > a or (e + 0.1) > b or (e + 0.1) > c or (e + 0.1) > d:
                return False
        elif prefix in ('Inlet6', 'Outlet6'):
            # Inlet6/Outlet6 mapping:
            #   a = Header_Width, b = 1st_Prong_Gap, c = 1st_Prong_Width,
            #   d = 2nd_Prong_Gap, e = 2nd_Prong_Width,
            #   f = 3rd_Prong_Gap, g = 3rd_Prong_Width
            a = sample.get(f'{prefix}_Header_Width', 0)
            b = sample.get(f'{prefix}_1st_Prong_Gap', 0)
            c = sample.get(f'{prefix}_1st_Prong_Width', 0)
            d = sample.get(f'{prefix}_2nd_Prong_Gap', 0)
            e = sample.get(f'{prefix}_2nd_Prong_Width', 0)
            f = sample.get(f'{prefix}_3rd_Prong_Gap', 0)
            g = sample.get(f'{prefix}_3rd_Prong_Width', 0)

            # Constraint 1: a + b + c + d + e + f + g < 20
            if (a + b + c + d + e + f + g) >= 20.0:
                return False
        elif prefix == 'Inlet7':
            # Inlet7 mapping (intentionally separate from Inlet5/Outlet5 for independent tuning):
            #   a = 2nd_Row_Gaps, b = 3rd_Row_Gaps, c = 1st_Row_Diam, d = Row_Spacing
            a = sample.get(f'{prefix}_2nd_Row_Gaps', 0)
            b = sample.get(f'{prefix}_3rd_Row_Gaps', 0)
            c = sample.get(f'{prefix}_1st_Row_Diam', 0)
            d = sample.get(f'{prefix}_Row_Spacing', 0)

            # Constraint 1: d * 2 - a > (c * sqrt(2) / 2)
            if (d * 2.0) - a <= ((c * math.sqrt(2.0)) / 2.0):
                return False

            # Constraint 2: d * 3 - b > (c * sqrt(2) / 2)
            if (d * 3.0) - b <= ((c * math.sqrt(2.0)) / 2.0):
                return False

            # Constraint 3: c/2 + 1 <= a
            if (c / 2.0) + 1.0 > a:
                return False

            # Constraint 4: sqrt((b - a - 1.5)^2 + (d - 1.5)^2) + 0.6 > c
            if (math.sqrt(((b - a - 1.5) ** 2) + ((d - 1.5) ** 2)) + 0.6) <= c:
                return False
            
            # Constraint 5: 2d + c/2 < 17
            if (2.0 * d) + (c / 2.0) >= 17.0:
                return False
        elif prefix == 'Outlet7':
            # Outlet7 mapping (same as Inlet7):
            #   a = 2nd_Row_Gaps, b = 3rd_Row_Gaps, c = 1st_Row_Diam, d = Row_Spacing
            a = sample.get(f'{prefix}_2nd_Row_Gaps', 0)
            b = sample.get(f'{prefix}_3rd_Row_Gaps', 0)
            c = sample.get(f'{prefix}_1st_Row_Diam', 0)
            d = sample.get(f'{prefix}_Row_Spacing', 0)

            # Constraint 1: d * 2 - a > (c * sqrt(2) / 2)
            if (d * 2.0) - a <= ((c * math.sqrt(2.0)) / 2.0):
                return False

            # Constraint 2: d * 3 - b > (c * sqrt(2) / 2)
            if (d * 3.0) - b <= ((c * math.sqrt(2.0)) / 2.0):
                return False

            # Constraint 3: c/2 + 1 <= a
            if (c / 2.0) + 1.0 > a:
                return False

            # Constraint 4: sqrt((b - a - 1.5)^2 + (d - 1.5)^2) + 0.6 > c
            if (math.sqrt(((b - a - 1.5) ** 2) + ((d - 1.5) ** 2)) + 0.6) <= c:
                return False

            # Constraint 5: 2d + c/2 < 17
            if (2.0 * d) + (c / 2.0) >= 17.0:
                return False
        elif prefix in ('Inlet3', 'Outlet3'):
            # Special-geometry mapping:
            #   a = Prong_Width, b = Prong_Gap, c = Base_Length, d = Stem_Length
            #   Base_Width is derived from a for Inlet3/Outlet3.
            base_width = prong_width

            # Constraint 2: b >= a + 1
            if prong_gap < (prong_width + 1.0):
                return False

            # Constraint 3: a + 1.5b + c < 20.5
            if (base_width + (1.5 * prong_gap) + base_length) >= 20.5:
                return False

            # Constraint 4: c + d <= 12
            if (base_length + stem_length) > 12.0:
                return False

            # Constraint 5: (3 * b) + a <= 31
            if (3.0 * prong_gap) + base_width > 31.0:
                return False

            # Constraint 6: If (b / 2) < c then c >= 2 * a
            if (prong_gap / 2.0) < base_length and base_length < (2.0 * prong_width):
                return False

            # Constraint 7: c > a / 2
            if base_length <= (prong_width / 2.0):
                return False

            # Constraint 8: (a / 2) / cos(atan((1.5 * b) / (18.5 - c - d))) < d
            # Using equivalent form:
            #   (a / 2) * sqrt(1 + ((1.5 * b) / (18.5 - c - d))^2) < d
            remaining_span = 18.5 - base_length - stem_length
            if abs(remaining_span) < 1e-9:
                return False
            angled_term = (prong_width / 2.0) * math.sqrt(1.0 + (((1.5 * prong_gap) / remaining_span) ** 2))
            if angled_term >= stem_length:
                return False
        else:
            # Standard constraint 1: Prong_Gap >= Prong_Width + 1
            if prong_gap < (prong_width + 1.0):
                return False

            # Standard constraint 2: Prong width and base width can differ by at most 2 mm
            if abs(prong_width - base_width) > 2.0:
                return False

            # Standard constraint 3: Prong_Width + Prong_Gap + Base_Length < 20.5
            if (prong_width + prong_gap + base_length) >= 20.5:
                return False

            # Standard constraint 4: If (Prong_Gap + Prong_Width) <= 5 then Prong_Width >= 3
            if (prong_gap + prong_width) <= 5.0 and prong_width < 3.0:
                return False

            # Standard constraint 5: Base_Length + Stem_Length <= 12
            if (base_length + stem_length) > 12.0:
                return False

            # Standard constraint 6: If Prong_Gap < Base_Length then Base_Length >= 2 * Prong_Width
            if prong_gap < base_length and base_length < (2.0 * prong_width):
                return False

            # Standard constraint 7: Base_Length > Prong_Width / 2
            if base_length <= (prong_width / 2.0):
                return False

    return True

def latin_hypercube_candidates(n_samples, param_ranges):
    """Generate exactly `n_samples` Latin Hypercube candidate samples."""
    import random

    candidates = []
    param_names = list(param_ranges.keys())

    # For each parameter, create a shuffled list of intervals
    lhs_matrix = []
    for _ in range(len(param_names)):
        intervals = list(range(n_samples))
        random.shuffle(intervals)
        lhs_matrix.append(intervals)

    for i in range(n_samples):
        sample = {}
        for j, param_name in enumerate(param_names):
            interval = lhs_matrix[j][i]
            lower_bound = interval / n_samples
            upper_bound = (interval + 1) / n_samples
            normalized_value = lower_bound + random.random() * (upper_bound - lower_bound)

            param_min = param_ranges[param_name]['min']
            param_max = param_ranges[param_name]['max']
            actual_value = param_min + normalized_value * (param_max - param_min)

            # Keep latent hypercube values to 3 decimal places.
            sample[param_name] = round(actual_value, 3)

        candidates.append(sample)

    return candidates


# ============================================================================
# FUSION 360 HELPER FUNCTIONS
# ============================================================================

def get_app_and_ui():
    """Get Fusion 360 application and UI objects."""
    app = adsk.core.Application.get()
    ui = app.userInterface
    return app, ui

def update_user_parameters(design, param_values):
    """
    Update user parameters in the Fusion 360 design.
    Searches both root-level and component-level parameters.
    
    Args:
        design: adsk.fusion.Design object
        param_values: Dictionary of parameter names and values
    """
    root_comp = design.rootComponent
    
    for param_name, value in param_values.items():
        param_found = False
        
        # First, try to find in root design user parameters
        param = design.userParameters.itemByName(param_name)
        if param:
            # Fusion accepts expressions best when passed in fixed decimal form.
            param.expression = f"{value:.3f}"
            param_found = True
        
        # If not found, try design.allParameters
        if not param_found:
            param = design.allParameters.itemByName(param_name)
            if param:
                param.expression = f"{value:.3f}"
                param_found = True
        
        # If still not found, search in component.parameters.userParameters
        if not param_found:
            for occurrence in root_comp.allOccurrences:
                component = occurrence.component
                
                # Try component.parameters.userParameters
                if hasattr(component, 'parameters'):
                    params_collection = component.parameters
                    if hasattr(params_collection, 'userParameters'):
                        param = params_collection.userParameters.itemByName(param_name)
                        if param:
                            param.expression = f"{value:.3f}"
                            param_found = True
                            break
                
                # Also try component model parameters as fallback
                if not param_found:
                    param = component.modelParameters.itemByName(param_name)
                    if param:
                        param.expression = f"{value:.3f}"
                        param_found = True
                        break
        
        # Also check all components directly (not just occurrences)
        if not param_found:
            all_components = design.allComponents
            for component in all_components:
                # Try component.parameters.userParameters
                if hasattr(component, 'parameters'):
                    params_collection = component.parameters
                    if hasattr(params_collection, 'userParameters'):
                        param = params_collection.userParameters.itemByName(param_name)
                        if param:
                            param.expression = f"{value:.3f}"
                            param_found = True
                            break
                
                # Try model parameters
                if not param_found:
                    param = component.modelParameters.itemByName(param_name)
                    if param:
                        param.expression = f"{value:.3f}"
                        param_found = True
                        break
        
        if not param_found:
            raise Exception(f"Parameter '{param_name}' not found in design or any components!")

def find_sketch_by_name(design, sketch_name):
    """Find a sketch by name in the design."""
    root_comp = design.rootComponent
    
    # Search in root component sketches
    for sketch in root_comp.sketches:
        if sketch.name == sketch_name:
            return sketch
    
    # Search in occurrences if not found in root
    for occurrence in root_comp.allOccurrences:
        for sketch in occurrence.component.sketches:
            if sketch.name == sketch_name:
                return sketch
    
    return None

def print_all_parameters_debug(design, ui):
    """
    Debug function to print all parameters found in the design.
    Helps identify where parameters are located.
    """
    root_comp = design.rootComponent
    param_locations = []
    
    # Check root USER parameters
    if design.userParameters.count > 0:
        param_locations.append("ROOT LEVEL USER PARAMETERS:")
        for i in range(design.userParameters.count):
            param = design.userParameters.item(i)
            param_locations.append(f"  - {param.name} = {param.expression}")
    else:
        param_locations.append("ROOT LEVEL USER PARAMETERS: (none)")
    
    # Check root ALL parameters
    if design.allParameters.count > 0:
        param_locations.append("\nROOT LEVEL ALL PARAMETERS:")
        param_locations.append(f"  Total: {design.allParameters.count}")
        for i in range(design.allParameters.count):
            param = design.allParameters.item(i)
            param_locations.append(f"  - {param.name} = {param.expression}")
    
    # Check component parameters collection
    for occurrence in root_comp.allOccurrences:
        component = occurrence.component
        
        # Check component.parameters (this is the Parameters collection)
        if hasattr(component, 'parameters'):
            params_collection = component.parameters
            
            # Check userParameters within the Parameters collection
            if hasattr(params_collection, 'userParameters'):
                user_params = params_collection.userParameters
                if user_params.count > 0:
                    param_locations.append(f"\nCOMPONENT USER PARAMETERS: {component.name}")
                    for i in range(user_params.count):
                        param = user_params.item(i)
                        param_locations.append(f"  - {param.name} = {param.expression}")
        
        # Show model parameters that reference named parameters
        if component.modelParameters.count > 0:
            param_locations.append(f"\nCOMPONENT MODEL PARAMETERS: {component.name}")
            param_locations.append(f"  Total: {component.modelParameters.count}")
            param_locations.append("  Sample parameters:")
            for i in range(min(10, component.modelParameters.count)):  # Show first 10
                param = component.modelParameters.item(i)
                param_locations.append(f"    {param.name} = {param.expression}")
    
    if param_locations:
        message = "\n".join(param_locations)
        ui.messageBox(f"PARAMETER LOCATIONS:\n\n{message}", "Debug Info")
    else:
        ui.messageBox("No parameters found anywhere in the design!", "Debug Info")

def capture_sketch_image(app, ui, sketch, output_path, width_px, height_px, visible_sketch_names):
    view = app.activeViewport
    
    # 1. VISIBILITY & REFRESH
    sketch.isVisible = True
    visible_set = set(visible_sketch_names)
    for s in sketch.parentComponent.sketches:
        if s.name in visible_set:
            s.isVisible = True
        else:
            s.isVisible = False
    for b in sketch.parentComponent.bRepBodies:
        b.isVisible = False

    # 2. SETUP CAMERA
    cam = view.camera
    cam.isSmoothTransition = False
    cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
    
    # 3. CONVERT MM TO CM (Fusion API uses cm internally)
    center_x_cm = CAMERA_CENTER_X_MM / 10.0
    center_y_cm = CAMERA_CENTER_Y_MM / 10.0
    zoom_extent_cm = CAMERA_ZOOM_MM / 10.0
    
    # 4. SET CAMERA TARGET (directly at center point)
    new_target = adsk.core.Point3D.create(center_x_cm, center_y_cm, 0)
    
    # 5. SET CAMERA EYE (directly above target for top-down orthographic view)
    new_eye = adsk.core.Point3D.create(center_x_cm, center_y_cm, 1.0)
    
    # 6. SET UP VECTOR (Y-axis points up)
    up_vector = adsk.core.Vector3D.create(0, 1, 0)
    
    # 7. APPLY CAMERA SETTINGS
    cam.isFitView = False
    cam.target = new_target
    cam.eye = new_eye
    cam.upVector = up_vector
    cam.viewExtents = zoom_extent_cm  # Sets orthographic zoom extent
    
    # 8. PUSH TO VIEWPORT AND REFRESH
    view.camera = cam
    view.refresh()
    adsk.doEvents()
    
    # 9. SAVE IMAGE
    return view.saveAsImageFile(output_path, width_px, height_px)

# ============================================================================
# MAIN EXECUTION FUNCTION
# ============================================================================

def run(context):
    ui = None
    try:
        app, ui = get_app_and_ui()
        
        # Get active document
        doc = app.activeDocument
        design = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
        
        if not design:
            ui.messageBox('No active Fusion 360 design found! Please open your file first.')
            return
        
        # DEBUG MODE: Show all parameter locations
        if DEBUG_MODE:
            print_all_parameters_debug(design, ui)
            return  # Exit after showing debug info
        
        # Verify output folder exists
        if not os.path.exists(OUTPUT_FOLDER):
            os.makedirs(OUTPUT_FOLDER)
            ui.messageBox(f'Created output folder: {OUTPUT_FOLDER}')

        if not INLET_OPTIONS or not OUTLET_OPTIONS:
            ui.messageBox('Configure at least one inlet option and one outlet option.')
            return

        import random
        random.seed(42)

        # Resolve inlet and outlet options (sketch + prefix + parameter limits)
        inlet_runtime = []
        for option in INLET_OPTIONS:
            if ACTIVE_INLET_PREFIXES is not None and option['prefix'] not in ACTIVE_INLET_PREFIXES:
                continue
            sketch = find_sketch_by_name(design, option['sketch_name'])
            if not sketch:
                ui.messageBox(f'Sketch "{option["sketch_name"]}" not found in the design!')
                return
            inlet_runtime.append({
                'prefix': option['prefix'],
                'sketch': sketch,
                'parameters': option['parameters'],
            })

        outlet_runtime = []
        for option in OUTLET_OPTIONS:
            if ACTIVE_OUTLET_PREFIXES is not None and option['prefix'] not in ACTIVE_OUTLET_PREFIXES:
                continue
            sketch = find_sketch_by_name(design, option['sketch_name'])
            if not sketch:
                ui.messageBox(f'Sketch "{option["sketch_name"]}" not found in the design!')
                return
            outlet_runtime.append({
                'prefix': option['prefix'],
                'sketch': sketch,
                'parameters': option['parameters'],
            })

        if not inlet_runtime:
            ui.messageBox('No inlet options are active after applying ACTIVE_INLET_PREFIXES filter.')
            return
        if not outlet_runtime:
            ui.messageBox('No outlet options are active after applying ACTIVE_OUTLET_PREFIXES filter.')
            return

        # Build all inlet/outlet combinations and split target count evenly.
        combinations = []
        for inlet_opt in inlet_runtime:
            for outlet_opt in outlet_runtime:
                combinations.append((inlet_opt, outlet_opt))

        combo_count = len(combinations)
        base_target = NUM_SAMPLES // combo_count
        remainder = NUM_SAMPLES % combo_count

        generation_plan = []
        combo_summaries = []
        max_trial_size = max(NUM_SAMPLES + 1000, NUM_SAMPLES * 10, MAX_PREVALIDATION_CANDIDATES)

        # Pre-validation per combination before any image capture:
        # for each combo, run LHS on dimensions only and increase trial size N, N+1, ...
        # until the combo reaches its target valid sample count.
        for combo_idx, (inlet_opt, outlet_opt) in enumerate(combinations):
            combo_target = base_target + (1 if combo_idx < remainder else 0)
            if combo_target == 0:
                continue

            pair_name = f'{inlet_opt["prefix"].lower()}_{outlet_opt["prefix"].lower()}'
            param_ranges = {**inlet_opt['parameters'], **outlet_opt['parameters']}
            prefixes = [inlet_opt['prefix'], outlet_opt['prefix']]

            # Incremental batching: keep valid samples across iterations instead of
            # restarting from scratch with larger and larger trial sizes.
            tested_candidates = 0
            combo_samples = []

            is_special_geometry_combo = (
                inlet_opt['prefix'] in ('Inlet3', 'Outlet3') or
                outlet_opt['prefix'] in ('Inlet3', 'Outlet3')
            )
            batch_size = SPECIAL_GEOMETRY_BATCH_SIZE if is_special_geometry_combo else PREVALIDATION_BATCH_SIZE

            while tested_candidates < max_trial_size and len(combo_samples) < combo_target:
                current_batch = min(batch_size, max_trial_size - tested_candidates)
                candidates = latin_hypercube_candidates(current_batch, param_ranges)
                tested_candidates += current_batch

                for sample in candidates:
                    if validate_sample(sample, prefixes):
                        combo_samples.append(sample)
                        if len(combo_samples) >= combo_target:
                            break

            if len(combo_samples) < combo_target:
                ui.messageBox(
                    f'Could not find enough valid designs for "{pair_name}".\n'
                    f'Required: {combo_target}\n'
                    f'Candidates tested: {tested_candidates}\n'
                    f'Valid found: {len(combo_samples)}'
                )
                return

            combo_summaries.append(
                f'{pair_name}: target={combo_target}, candidates_tested={tested_candidates}, valid={len(combo_samples)}'
            )

            for sample in combo_samples:
                applied_sample = dict(sample)
                # Enforce Base_Width == Prong_Width at write-time for Inlet3/Outlet3.
                if inlet_opt['prefix'] in ('Inlet3', 'Outlet3'):
                    key_pw = f'{inlet_opt["prefix"]}_Prong_Width'
                    applied_sample[f'{inlet_opt["prefix"]}_Base_Width'] = applied_sample.get(key_pw, 0.0)
                if outlet_opt['prefix'] in ('Inlet3', 'Outlet3'):
                    key_pw = f'{outlet_opt["prefix"]}_Prong_Width'
                    applied_sample[f'{outlet_opt["prefix"]}_Base_Width'] = applied_sample.get(key_pw, 0.0)

                generation_plan.append({
                    'pair_name': pair_name,
                    'inlet_prefix': inlet_opt['prefix'],
                    'outlet_prefix': outlet_opt['prefix'],
                    'inlet_sketch': inlet_opt['sketch'],
                    'outlet_sketch': outlet_opt['sketch'],
                    'sample': applied_sample,
                })

        total_samples = len(generation_plan)
        if total_samples != NUM_SAMPLES:
            ui.messageBox(
                f'Pre-validation mismatch.\nRequested: {NUM_SAMPLES}\nPrepared: {total_samples}'
            )
            return

        ui.messageBox(
            'Pre-validation complete.\n'
            f'Requested valid designs: {NUM_SAMPLES}\n'
            f'Inlet/outlet combinations: {combo_count}\n'
            'Per-combination summary:\n' + '\n'.join(combo_summaries) + '\n\n'
            'Image generation will now start.'
        )
        
        # Open CSV file for writing (if path provided)
        csv_file = None
        csv_writer = None
        if CSV_OUTPUT_PATH is not None:
            csv_file = open(CSV_OUTPUT_PATH, 'w', newline='')
            csv_writer = csv.writer(csv_file)
            
            # Write CSV header
            all_param_names = []
            seen = set()
            for option in inlet_runtime:
                for param_name in option['parameters'].keys():
                    if param_name not in seen:
                        seen.add(param_name)
                        all_param_names.append(param_name)
            for option in outlet_runtime:
                for param_name in option['parameters'].keys():
                    if param_name not in seen:
                        seen.add(param_name)
                        all_param_names.append(param_name)

            header = ['pair_name', 'inlet_prefix', 'outlet_prefix', 'image_filename'] + all_param_names
            csv_writer.writerow(header)
        
        # Progress tracking
        progress_dialog = ui.createProgressDialog()
        progress_dialog.cancelButtonText = 'Cancel'
        progress_dialog.isBackgroundTranslucent = False
        progress_dialog.isCancelButtonShown = True
        progress_dialog.show('Generating Manifold Variations', 'Processing sample %v of %m', 0, total_samples, 1)
        
        # Generate each sample
        for idx, plan_item in enumerate(generation_plan):
            sample = plan_item['sample']
            pair_name = plan_item['pair_name']
            inlet_prefix = plan_item['inlet_prefix']
            outlet_prefix = plan_item['outlet_prefix']
            inlet_sketch = plan_item['inlet_sketch']
            outlet_sketch = plan_item['outlet_sketch']

            # Check if user cancelled
            if progress_dialog.wasCancelled:
                break
            
            # Update progress
            progress_dialog.progressValue = idx
            progress_dialog.message = f'Generating sample {idx+1} of {total_samples} ({pair_name})'
            
            # Update parameters in Fusion
            update_user_parameters(design, sample)
            
            # Force regeneration
            design.rootComponent.features.itemByName
            adsk.doEvents()
            
            # Generate one filename with inlet/outlet type, picture number, and date
            date_stamp = datetime.now().strftime('%Y%m%d')
            image_filename = f'{inlet_prefix}_{outlet_prefix}_picture_{idx+1:04d}_{date_stamp}.png'
            image_path = os.path.join(OUTPUT_FOLDER, image_filename)

            visible_sketch_names = ALWAYS_VISIBLE_SKETCHES + [
                inlet_sketch.name,
                outlet_sketch.name
            ]
            
            # Capture one image with both inlet and outlet sketches visible
            capture_sketch_image(
                app, ui, inlet_sketch, image_path,
                IMAGE_WIDTH, IMAGE_HEIGHT, visible_sketch_names
            )
            
            # Write to CSV (if enabled) - one row covering both inlet and outlet params
            if csv_writer is not None:
                csv_row = [
                    pair_name,
                    inlet_prefix,
                    outlet_prefix,
                    image_filename
                ] + [sample.get(param, '') for param in all_param_names]
                csv_writer.writerow(csv_row)
            
            # Flush CSV to disk periodically (if enabled)
            if csv_file is not None and idx % 10 == 0:
                csv_file.flush()
        
        # Close CSV file (if opened)
        if csv_file is not None:
            csv_file.close()
        progress_dialog.hide()
        
        # Success message
        success_msg = f'Successfully generated {idx+1} samples!\n\nImages saved to: {OUTPUT_FOLDER}'
        if CSV_OUTPUT_PATH is not None:
            success_msg += f'\nParameters saved to: {CSV_OUTPUT_PATH}'
        ui.messageBox(success_msg)
        
    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))

# ============================================================================
# SCRIPT ENTRY POINT
# ============================================================================

# This is the entry point when running as a Fusion 360 script
def main():
    run(None)
