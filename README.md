# NutriWise

**Budget-Based Nutritional Food Basket Optimization Using LP, Genetic Algorithm and Simulated Annealing**

NutriWise is a budget-based food basket optimization system designed for Bangladeshi households. It aims to help households meet daily nutritional requirements while staying within a specified food budget.

## Planned Optimization Algorithms

- Linear Programming / Integer Linear Programming / Mixed-Integer Linear Programming (LP / ILP / MILP)
- Genetic Algorithm (GA)
- Simulated Annealing (SA)

## Project Status

This project is currently at the **initial Python foundation stage**. Repository structure, team branches, virtual environment workflow, dependency configuration, and basic `pytest` setup are in place. Application code, datasets, backend endpoints, frontend, and algorithm implementations have not been added yet.

## Development Setup

### Prerequisites

- Python 3.11+ (tested with Python 3.14.7)

### 1. Create and Activate a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Run Tests

```powershell
pytest
```

## Frontend Setup

The frontend is located in `frontend/` and uses React, TypeScript, Vite, and Tailwind CSS.

### 1. Install Dependencies

```powershell
npm --prefix frontend install
```

### 2. Run the Development Server

```powershell
npm --prefix frontend run dev
```

### 3. Run the Production Build

```powershell
npm --prefix frontend run build
```
