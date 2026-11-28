# Poverty Targeting in Malawi: PMT Calibration and the Relative Value of Prediction

This repository applies a poverty-targeting analysis, first done for Ethiopia, to Malawi's 2019/20 Fifth Integrated Household Survey (IHS5). The analysis is in one notebook, `malawi_analysis.ipynb`, which:

1. **Cleans the IHS5 survey modules** into one household-level table. This covers consumption, assets, housing, household head and demographics, and education. The result is written to `survey2019.csv`.
2. **Calibrates a proxy means test (PMT).** A LASSO model predicts household consumption from survey features over 100 random 75/25 train/test splits. Predictions are written to `pmt_predictions/`. The notebook reports R², targeting accuracy (rank correlation, inclusion and exclusion errors) and a calibration plot.
3. **Runs two allocation case studies** with the [`rvp`](https://github.com/unai-fa/relative-value-of-prediction) package: a step-function utility (CS1) and a CRRA utility (CS2). Each one includes welfare surfaces, the relative value of prediction, and expansion paths, which are also reported per household so they can be compared with Ethiopia.

### Repository contents

| Path | What it is |
|---|---|
| `malawi_analysis.ipynb` | The Malawi analysis (all results in the paper) |
| `run.py` | Build script that reproduces the results (see section 3) |
| `environment.yml` | Conda environment with pinned package versions (see section 2) |
| `ethiopia_analysis.ipynb` | Our replication of the original Ethiopia analysis, kept for reference and for the Ethiopia numbers we compare against (see section 4) |
| `paper/` | Figures (`figures/`), LaTeX tables (`tables/`) and LaTeX figure blocks (`figures.tex`) used in the paper |

---

## 1. Getting and storing the data

The raw survey data is **not** in this repository. It is too large for GitHub, and the World Bank terms of use don't allow redistributing it. Each user downloads their own copy.

### Download

1. Go to the World Bank Microdata Library entry for **Malawi – Fifth Integrated Household Survey 2019-2020** (study ID `MWI_2019_IHS-V_v06_M`): <https://microdata.worldbank.org/index.php/catalog/3818>.
2. Sign in or create a free account, open **Get Microdata**, and accept the terms of use.
3. Download the **CSV** version of the data. The file is named `MWI_2019_IHS-V_v06_M_CSV.zip`.
4. Unzip it. You should get a folder named `MWI_2019_IHS-V_v06_M_CSV/` containing files such as `HH_MOD_B.csv`, `HH_MOD_F.csv` and `ihs5_consumption_aggregate.csv`.

The notebook reads these files from that folder:

| File | Used for |
|---|---|
| `ihs5_consumption_aggregate.csv` | Household consumption (outcome), region, urban/rural, household size, poverty lines |
| `HH_MOD_B.csv` | Household roster: head's sex, age and marital status; children under 5 |
| `HH_MOD_C.csv` | Education: head's literacy and highest school level |
| `HH_MOD_F.csv` | Housing: walls, roof, floor, fuel, lighting, water, toilet, mobile phone, etc. |
| `HH_MOD_L.csv` | Durable assets owned |

### Where to store it

Keep the data folder **outside** the repository, or at least never commit it. By default the notebook and `run.py` look for:

```
~/Downloads/MWI_2019_IHS-V_v06_M_CSV/
```

If you put the folder somewhere else, set the `MWI_DATA_DIR` environment variable to its path before running anything:

```bash
export MWI_DATA_DIR="/path/to/MWI_2019_IHS-V_v06_M_CSV"
```

If the files can't be found, `run.py` stops before running anything and names the missing files. The notebook stops at its data-loading cell with `Data folder not found: ...`.

As a safeguard, `.gitignore` excludes `MWI_2019_IHS-V_v06_M_CSV/`, plus the files the notebook generates (`survey2019.csv` and `pmt_predictions/`), in case any of them ends up inside the repo folder.

---

## 2. Software dependencies

The code was tested with **Python 3.12** and these package versions, which `environment.yml` pins:

| Package | Version | Purpose |
|---|---|---|
| `numpy` | 2.1.1 | Numerical work |
| `pandas` | 2.2.3 | Data cleaning and merging |
| `scikit-learn` | 1.5.2 | `LassoCV`, `train_test_split`, `r2_score` |
| `matplotlib` | 3.9.2 | Figures |
| `scipy` | 1.15.2 | Rank correlation; dependency of `rvp` |
| `rvp` | 0.1.0 (commit `2935912`) | Allocation problems, welfare surfaces, budget frontiers |
| `nbclient` / `nbformat` | 0.10.2 / 5.10.4 | Running the notebook from `run.py` |
| `jupyter` | any recent | Running the notebook interactively |

`rvp` is not on PyPI. `environment.yml` installs it from GitHub, pinned to the commit the results were produced with.

### Environment setup

Install [conda](https://docs.conda.io/en/latest/miniconda.html) (Miniconda or Miniforge), then from the repository folder:

```bash
conda env create -f environment.yml
conda activate malawi
```

If you prefer a plain virtual environment, install the same pinned versions with pip:

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install numpy==2.1.1 pandas==2.2.3 scikit-learn==1.5.2 matplotlib==3.9.2 scipy==1.15.2 \
    nbclient==0.10.2 nbformat==5.10.4 ipykernel jupyter \
    "rvp @ git+https://github.com/unai-fa/relative-value-of-prediction.git@2935912589d2266895347df7bd9acd17728b80fa"
```

If you run the notebook in an IDE such as VS Code, select this environment as the kernel.

---

## 3. Reproducing the results

### With the build script (recommended)

```bash
git clone https://github.com/PrishaMaiti/dsc180a.git
cd dsc180a
conda env create -f environment.yml
conda activate malawi
export MWI_DATA_DIR="/path/to/MWI_2019_IHS-V_v06_M_CSV"   # only if not in ~/Downloads
python run.py
```

`python run.py` runs the `all` target. The available targets are:

| Command | What it does |
|---|---|
| `python run.py all` | `analysis`, then `figures` (the default) |
| `python run.py analysis` | Checks that the survey data is present, then executes `malawi_analysis.ipynb` from top to bottom and saves all outputs back into it |
| `python run.py figures` | Exports the paper's Figures 1–11 from the notebook outputs into `paper/figures/` |
| `python run.py clean` | Deletes the generated files (`survey2019.csv`, `pmt_predictions/`) |

The whole build takes one to two minutes on a laptop. The notebook has its own `%pip install` cell for `rvp`; `run.py` skips it because `environment.yml` already installs `rvp`.

### Interactively

```bash
conda activate malawi
jupyter notebook malawi_analysis.ipynb
```

Then choose **Kernel → Restart & Run All**. Run the cells in order: later sections read the files that earlier sections write.

### What gets produced

| Output | Created by | Description |
|---|---|---|
| `survey2019.csv` | Data-cleaning section | Cleaned household table: 11,434 households × 94 columns (consumption, `hhid`, encoded features) |
| `pmt_predictions/seed_000.csv` … `seed_099.csv` | PMT calibration cell | Test-set `ground_truth` and `predictions` (consumption, USD PPP) for each of the 100 splits |
| Figures and tables in the notebook | Visualization and analysis cells | Descriptive figures, PMT accuracy and calibration plot, CS1/CS2 welfare surfaces, RVP table, expansion paths (total and per household) |
| `paper/figures/*.png` | `python run.py figures` | The 11 figures used in the paper |

The LaTeX tables in `paper/tables/` were written by hand from the notebook outputs (the per-household expansion path tables and the targeting accuracy table).

### Expected key results

- **PMT R²:** 0.711 (std 0.021 over 100 splits) on consumption in levels; 0.637 on log consumption.
- **Spearman rank correlation:** 0.763. **Share of poor households reached** when serving the bottom 33% by prediction: 66.9%.
- **Relative value of prediction (dW/$ data ÷ dW/$ capacity)** at the status quo (5% capacity, 20% data): 0.57 for the step utility and 2.64 for the CRRA utility.

The splits use fixed seeds (0–99), so reruns should match these numbers up to small floating-point differences across library versions.

### Notes on rerunning

- Rerunning the calibration cell **overwrites** the files in `pmt_predictions/`. If you lower `N_SEEDS`, run `python run.py clean` first. Otherwise leftover files from the earlier run will be loaded by the later cells.
- Main parameters, set to match the Ethiopia analysis: targeting threshold = 33rd percentile of consumption, benefit b = $100 PPP, CRRA ρ = 3, data collection cost = $13 PPP per household. Consumption is converted from Malawi kwacha to USD PPP with a factor of 306.03 (the World Bank private consumption PPP conversion factor, indicator `PA.NUS.PRVT.PP`).

---

## 4. The Ethiopia reference notebook

`ethiopia_analysis.ipynb` is our replication of the original Ethiopia analysis. The paper's Ethiopia numbers (Table 3 and Figure 11a) come from its saved outputs, which `run.py figures` reads directly, so you don't need to rerun it to reproduce the paper.

It was run in Google Colab and is not part of the build script. To rerun it:

1. Download the **Ethiopia Socioeconomic Survey 2015-2016, Wave 3** (study ID `ETH_2015_ESS_v03_M`) in **Stata** format from <https://microdata.worldbank.org/index.php/catalog/2783>, and unzip it to a folder named `ETH_2015_ESS_v03_M_STATA/`.
2. Upload that folder to your Google Drive.
3. Open the notebook in Colab, change the `root = ...` line in the second code cell to that folder's path in your Drive, and run all cells.
