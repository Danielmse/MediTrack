# MediTrack

**Medication management and ordering tool for care units** — built as a technical assignment for Medovia.

## Overview

MediTrack is an internal tool designed to help vårdpersonal manage medication inventory and ordering workflows at a care unit (vårdenhet). The goal is to reduce manual processes and patient safety risks caused by outdated lists and email-based ordering.

This project is a fullstack application that demonstrates:

- Clean data modeling based on real Swedish medication data (NPL)
- A practical ordering workflow with status tracking
- Inventory logic with low-stock warnings
- A usable interface for stressed healthcare workers

## Status

This project is under active development as part of a technical interview process.

## Data Sources & Licenses

### Code
All original source code in this repository is licensed under the **Apache License 2.0**.  
See the [LICENSE](LICENSE) file for the full text.

### Data
MediTrack uses transformed data from **Läkemedelsverkets Nationella produktregister för läkemedel (NPL)**.

- **Source**: [Läkemedelsverket Open Data](https://www.lakemedelsverket.se/sv/om-webbplatsen/oppna-data)
- **License**: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.sv)
- **Attribution**: "Data from Läkemedelsverket. Original data available under CC BY 4.0."

**Important notes:**
- The raw NPL XML export is **not** committed to this repository.
- The data has been normalized and simplified for the needs of a care unit inventory system.

Full attribution and licensing details are also available in the [NOTICE](NOTICE) file.

## Getting Started (Coming soon)

Instructions for running the application locally will be added once the initial implementation is complete.

## License

- **Source code**: Apache 2.0  
- **Medication data**: CC BY 4.0 (Läkemedelsverket)

See [LICENSE](LICENSE) and [NOTICE](NOTICE) for details.
