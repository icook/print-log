"""Material values for the studies. Every number here is ASSUMED until a break test replaces it."""

from fea import Material

# Typical published figures for printed PETG, not measurements of any spool.
PETG = Material("PETG (assumed)", modulus=2000.0, poisson=0.38)
