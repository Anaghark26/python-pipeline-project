
# Python Pipeline Project

## Project Description
A basic Python pipeline project using Python 3.11 or higher.

## Requirements
- Python 3.11+
- Git
- Docker (optional)

## Setup Instructions

Create a virtual environment:

    py -3.11 -m venv .venv

Activate the environment:

    .venv\Scripts\activate

Install dependencies:

    pip install -r requirements.txt

## Run Pipeline

Execute:

    python pipeline.py

## Docker

Build the Docker image:

    docker build -t python-pipeline .

Run the Docker container:

    docker run --rm python-pipeline
