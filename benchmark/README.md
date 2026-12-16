# BBO-Rietveld / AutoFP benchmark inputs

## Sources
- Cui et al., AutoFP, J. Appl. Cryst. 48 (2015), 1581–1586. https://github.com/xpclove/autofp/tree/a81888f834ca62f1c71cb5763b7542864da8877d/example
- Ozaki et al., Automated crystal structure analysis based on blackbox optimisation, npj Computational Materials (2020). https://doi.org/10.1038/s41524-020-0330-9
- BBO data: https://github.com/quantumbeam/BBO-Rietveld/tree/master/data ; original AutoFP (Y2O3, DSMO), PowBase (LiCoO2).

## BBO export
Run 49733656732 completed successfully; artifact BBO-GSASII (16968224126). All three samples passed GSAS-II import and checks of angles, intensities, weights, unit cell, space group, atom count, site types/coordinates/occupancies and shared numeric instrument parameters.
| Sample | Points | Full range (deg) | BBO final fit range (deg) |
|---|---:|---|---|
| Y2O3 | 7351 | 3–150 | 15–150 |
| DSMO | 5501 | 10–120 | 15–100 |
| LiCoO2 | 4001 | 16–136 | 16–136 |

The BBO GPX initializations are from the authors' notebooks (isotropic ADP, K-alpha doublet ratio 0.5 where present). The instrument profile is the BBO initial profile, NOT a measured calibration. No refinement was performed during conversion. Exact original weights are in observed.npz.

## AutoFP source archive
The AutoFP workflow downloads hash-verified DAT/PCR inputs from the pinned revision above and preserves their original bytes. Y2O3 and DSMO are X-ray; PbSO4 and LaMnO3 are neutron datasets, archived separately and excluded from PXRD comparison. PbSO4 raw.pcr is a repository example file, not established to be the paper's pre-refinement model. Y2O3 DAT and CIF have exactly the same Git blob hashes as BBO. DSMO duplicate status is established by numerical comparison with the BBO exported XYE; see the report in the artifact.

The converted files under GSASII_BBO_initial use BBO initialization and should not be represented as an exact conversion of the AutoFP PCR. AutoFP PCR contains different wavelength values (1.540560/1.544390 angstrom) and its profile functions/occupancy convention differ from GSAS-II. Preserve PCR for a controlled cross-software comparison. Never interpret FullProf occupancy directly as CIF site occupancy or silently change source ADPs.

Artifacts expire after 14 days. Source data licensing and notices remain applicable. No upstream data are committed into this repository; the workflow is reproducible.
