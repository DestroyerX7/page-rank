# PageRank

An exploration of Google's **PageRank algorithm** and how link structures influence the importance of web pages.

## Overview

This project explores how PageRank works by modeling web pages as a network of interconnected nodes and experimenting with how page rankings are calculated.

It also includes a tool for retrieving historical Wikipedia links using the Internet Archive's Wayback Machine.

## Repository Structure

| File | Description |
|---|---|
| `PageRank.ipynb` | Main PageRank implementation and experiments |
| `ModelNetwork.ipynb` | Network modeling and exploration |
| `WayBackMachine.py` | Retrieves Wikipedia links from historical snapshots |

## Getting Started

Clone the repository:

```bash
git clone https://github.com/DestroyerX7/page-rank.git
cd page-rank
```

Install the dependencies for the Wayback Machine script:

```bash
pip install requests waybackpy
```

To explore the notebooks, launch Jupyter:

```bash
pip install notebook
jupyter notebook
```

## Wayback Machine Tool

`WayBackMachine.py` retrieves links from a Wikipedia article using a historical Wayback Machine snapshot.

Usage:

```bash
python WayBackMachine.py "Artificial intelligence" 2020
```

Supported timestamp formats:

- `YYYY` — Year
- `YYYYMM` — Month
- `YYYYMMDD` — Specific date
- `YYYYMMDDhhmmss` — Exact timestamp

## Goals

- Understand the PageRank algorithm.
- Explore how links influence page importance.
- Model interconnected web pages as networks.
- Experiment with historical Wikipedia link structures.
