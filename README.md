# Smart Classroom OS Control Center

A Python and PySide6 desktop app that demonstrates Operating Systems concepts
through a live classroom resource allocation simulation.

Four class threads request classrooms, a projector, a microphone, and attendance
devices. The app visualizes thread activity, FIFO dispatch, resource ownership,
host CPU and memory pressure, CPU scheduling, and deadlock prevention.

## Quick start (Windows)

Open PowerShell in the project directory and run:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe gui_main.py

If .venv already exists, launch directly:

    .\.venv\Scripts\python.exe gui_main.py

RUN_GUIDE.txt contains setup, testing, console demo, and navigation details.
PROJECT_OVERVIEW.txt explains the features and the OS theory behind them.

## Features and OS concepts

- Real Python worker threads, thread IDs, states, wait times, and activity log
- Counting semaphores and mutex-protected critical sections
- FIFO dispatcher to prevent overtaking and starvation
- Fixed resource ordering to prevent circular wait
- Live resource ownership and queue visualization
- Read-only Windows CPU and memory monitor with explainable admission advice
- Separate FCFS and Round Robin CPU scheduling demonstrations
- Controlled deadlock and recovery demo using isolated threads

The host monitor uses built-in Windows APIs and does not change OS settings.
CPU usage appears after the second sample. Its advisory is separate from the
classroom simulation.

## Run tests

    .\.venv\Scripts\python.exe -m unittest discover -v

## Console demonstration

    .\.venv\Scripts\python.exe main.py

## Requirements

- Windows 10 or later
- Python with a compatible PySide6 wheel (Python 3.12 recommended)
- Dependencies listed in requirements.txt

No additional host-monitor package is required.

## Project structure

    backend/       Threads, resources, host monitor, scheduling, deadlock
    gui/           PySide6 dashboard and monitoring pages
    tests/         Unit tests
    gui_main.py    Desktop application entry point
    main.py        Console simulation entry point
