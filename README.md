# Atmospheric Water Generator Design and Optimization

A mechanical engineering design project focused on modeling and sizing the cooling-coil subsystem of an Atmospheric Water Generator (AWG). The project combines psychrometric analysis, heat-transfer calculations, and Python-based design automation to estimate required coil surface area and coil-row count for cooling and dehumidification applications.

## Project Overview

Atmospheric Water Generators extract water from humid air by cooling air below its dew point and collecting condensed moisture. This repository documents and automates part of the AWG design workflow, with emphasis on:

- psychrometric analysis of humid-air cooling and dehumidification
- chilled-water cooling-coil sizing using the overall LMTD method
- direct-expansion coil sizing using an enthalpy-potential formulation and Simpson's rule
- water-side Reynolds number and heat-transfer coefficient estimation
- fin efficiency, air-side coefficient, overall U-value, surface-area, and row-count calculations

The work was developed as an academic design project at BITS Pilani, Hyderabad Campus.

## Repository Contents

```text
.
|-- docs/
|   `-- Dop_Endsem_report.pdf
|-- notebooks/
|   `-- Design_of_coils.ipynb
|-- src/
|   `-- coil_designer.py
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## Design Methods

### Chilled-Water Coil: Overall LMTD Method

The chilled-water workflow calculates required external coil surface area from:

```text
A = Q / (U * LMTD)
```

The implementation estimates:

- coil face area from air volume flow rate and face velocity
- water-side velocity, Reynolds number, and heat-transfer coefficient
- air-side coefficient and fin/surface efficiency
- overall heat-transfer coefficient from air-side, water-side, and fouling resistances
- total outside surface area and required number of coil rows

A representative worked case from the report produces:

| Parameter | Value |
| --- | ---: |
| Air volume flow rate | 351 CMM |
| Heat load | 98.67 kW |
| LMTD | 11.26 deg C |
| Overall heat-transfer coefficient | 47.4 W/m2K |
| Required surface area | 175.5 m2 |
| Coil rows | 5 |

### DX Coil: Simpson's Rule Method

For direct-expansion coil design, the calculator applies an enthalpy-based heat and mass transfer relation. The air-side enthalpy change is divided into intervals and integrated numerically using Simpson's rule to estimate total external surface area.

This path is useful when the air state changes significantly along the coil and a stepped calculation is preferred over a single overall-temperature-difference approximation.

## Notebook And Script

The project includes both the original notebook and an extracted Python script:

- [notebooks/Design_of_coils.ipynb](notebooks/Design_of_coils.ipynb): interactive notebook version
- [src/coil_designer.py](src/coil_designer.py): command-line Python implementation
- [docs/Dop_Endsem_report.pdf](docs/Dop_Endsem_report.pdf): project report and design background

The calculator supports two design modes:

1. DX coil coefficient given: Simpson's-rule based area and row-count calculation.
2. DX coil coefficient not given / chilled-water case: LMTD-based design with calculated water-side and air-side coefficients.

It uses `psychrolib` when available for psychrometric properties and includes a fallback internal calculation path.

## Getting Started

Clone the repository and install the dependency:

```bash
git clone https://github.com/Vishnutejach/Atmospheric-Water-Generator-Design-and-Optimization.git
cd Atmospheric-Water-Generator-Design-and-Optimization
pip install -r requirements.txt
```

Run the script:

```bash
python src/coil_designer.py
```

Or open the notebook:

```bash
jupyter notebook notebooks/Design_of_coils.ipynb
```

Then choose the required design mode and enter the operating conditions, coil geometry, and coefficient assumptions when prompted.

## Typical Inputs

- air flow rate
- inlet and outlet air temperatures
- relative humidity or outlet wet-bulb temperature
- refrigerant or chilled-water temperatures
- tube outside and inside diameters
- number of water circuits
- fin thickness and tube spacing
- area ratios such as `At/Ai` and `At/FA`
- fouling factor and face velocity

## Applications

This workflow can support early-stage design and comparison of AWG cooling-coil configurations, HVAC cooling/dehumidification calculations, and educational heat-transfer studies involving psychrometrics and coil design.

## Future Improvements

- add validation cases against textbook examples and manufacturer data
- include parametric sweeps for face velocity, fin spacing, and circuit count
- add plots for sensitivity analysis and psychrometric state changes
- convert the interactive prompts into reusable functions with unit tests

## Author

Vishnu Teja Ch

## License

No license has been specified yet. Add a license before using or distributing this work beyond its current academic or portfolio context.
