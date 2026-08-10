# Borneo ConnectAI - Working Prototype

Borneo ConnectAI is a confidence-aware GeoAI planning prototype for rural telecommunications assessment in Simunjan, Sarawak. It combines public population, settlement, facility, accessibility, terrain, environmental and mobile-performance evidence to identify communities for further measurement and planning review.

## What the prototype provides

- One main WebGIS result: the Top 10 overall field-assessment priorities.
- An in-cell ranked-area reference coordinate and Google Maps link for every Top 10 priority.
- An always-visible Simunjan district boundary.
- Selectable supporting layers for public measurement availability, schools, clinics, community centres, settlements, contextual tower and power records, and rivers. Multiple supporting layers can be shown together.
- Ranked community tables with plain-language explanations.
- Plain-language evidence guidance showing how cautiously each recommendation should be used.
- Public-data confidence register and sensitivity analysis.
- Methodology diagram and reproducible Phase 5.2 notebook.

The packaged dashboard loads prepared Phase 5.2 results and does not rerun public-data downloads during normal review.

The interface uses compatibility-safe Streamlit calls and has been tested with Streamlit 1.29 as well as the current release.

## Prerequisites

- Python 3.8 or newer. Python 3.10 or 3.11 is recommended.
- Internet connection for initial package installation and online basemap tiles.
- A modern web browser such as Chrome, Edge or Firefox.

No API key, account or database configuration is required.

## Quick start on Windows

1. Extract the ZIP file.
2. Open the extracted `Borneo_ConnectAI_Prototype` folder.
3. Double-click `run_app.bat`.
4. Wait for the installation to finish. The dashboard should open automatically in the default browser.

## Manual setup

Open a terminal in this folder and run:

```bash
python -m venv .venv
```

Activate the virtual environment.

Windows:

```bash
.venv\Scripts\activate
```

macOS or Linux:

```bash
source .venv/bin/activate
```

Install the required packages:

```bash
python -m pip install -r requirements.txt
```

Run the dashboard:

```bash
python -m streamlit run streamlit_app.py
```

Streamlit will display a local address and normally open it automatically in a browser.

## Suggested review sequence

1. Review the four summary indicators at the top of the dashboard.
2. Read the map legend: colours show the relative order of the Top 10 field-assessment priorities. Red means assess earlier; it does not confirm poor coverage.
3. Open **Supporting evidence — choose any** on the map. Select one or more measurement, facility or contextual layers to explain the prepared recommendation.
4. Click a numbered reference marker or coloured cell to view its in-cell coordinate, evidence and recommended next action.
5. Use **Download Top 10 reference points (CSV)** if a field team needs the ranked coordinates offline.
6. Keep the Simunjan boundary visible as the geographical frame of reference.
7. Open the Methodology tab to review the complete data flow.
8. Open Data Confidence to see which public datasets were included, excluded or treated only as context.
9. Read About and Limitations before interpreting the recommendations.

## Configuration

The application reads all prepared files from the local `data` folder. No configuration changes are normally required.

If the online map background does not appear, confirm that the computer has internet access. The priority tables and other prepared outputs remain local.

## Folder structure

```text
Borneo_ConnectAI_Prototype/
|-- streamlit_app.py          Main dashboard
|-- requirements.txt          Python dependencies
|-- run_app.bat               Windows launcher
|-- run_app.sh                macOS/Linux launcher
|-- README.md                 Setup and review guidance
|-- data/                     Prepared Phase 5.2 outputs and interactive map
|-- notebooks/                Reproducible Phase 5.2 Colab notebook
`-- assets/                   Methodology figure
```

## Main public data sources

- Ookla Open Data: aggregated public mobile-performance observations.
- WorldPop: constrained population estimates.
- OpenStreetMap: roads, publicly mapped facilities, named settlements, waterways and contextual infrastructure.
- Overture Maps: building footprints and analytical settlement clusters.
- ESA WorldCover: land-cover composition.
- WorldClim elevation: elevation and derived slope.
- geoBoundaries: Simunjan ADM2 boundary used to frame the case-study area.

## Interpretation and limitations

This is a preliminary planning and field-assessment tool.

It does not:

- confirm that a community has inadequate telecommunications coverage;
- identify official provider tower or fibre assets;
- recommend exact tower locations;
- predict radio-frequency coverage;
- estimate construction costs; or
- replace field surveys and engineering verification.

Ookla observations exist only where users performed tests. Missing measurements do not prove that coverage is absent. OpenStreetMap infrastructure records may also be incomplete. Tower and power records are therefore shown as contextual evidence and do not control the primary Planning Assessment ranking.

Measurement availability and mapped essential facilities are supporting evidence, not competing recommendation maps. They help a reviewer understand whether a priority area lacks dependable public measurements and whether schools, clinics or community centres may increase its public-service importance. Turning a layer on or off does not recalculate the prepared Top 10 ranking.

The selectable facility-point overlay is a refreshed OpenStreetMap display layer. Public records may be incomplete, and its feature count may differ slightly from the facility snapshot used when the Phase 5.2 scores were prepared.

Each Top 10 priority has a **ranked-cell reference point** located inside the prioritised 5 km planning cell. When a suitable OpenStreetMap place name occurs within 5 km of the cell reference point, the app uses wording such as **Priority Area #9 — near Kampung Nap**. This name is orientation context only: the mapped settlement point may be outside the ranked cell and does not receive the cell's score. Analytical building-cluster labels are used when a suitable mapped place name is unavailable. The reference coordinates support navigation towards the ranked area only; they are not exact survey points, official village centres, engineering-grade locations or tower-site recommendations.

The dashboard's evidence guidance is not a probability that coverage is poor. It reports whether a qualifying public mobile-performance measurement is nearby, whether network records are incomplete, and whether the main ranking remained stable under the tested scenarios. A qualifying measurement was observed in at least two quarters or supported by at least three tests.

## Challenge alignment

- Domain: Telecommunications
- Theme: Connectivity
- Use case: rural connectivity assessment, underserved-area screening and demand analysis
