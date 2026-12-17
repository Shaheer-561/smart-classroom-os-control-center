"""Console demo: four class threads compete for the resources."""
from backend.simulation import Simulation


def main():
    sim = Simulation(on_log=lambda line: print(line, flush=True), lecture_seconds=1.0)
    sim.start()
    try:
        for thread in sim.threads:
            thread.join()
    except KeyboardInterrupt:
        sim.stop()
    print("Completed:", sum(t.completed for t in sim.threads), "of", len(sim.threads))
    print(sim.manager.status_line())


if __name__ == "__main__":
    main()
