import random

from scenarios import create_default_simulation
from world import World


def main() -> None:
    random_seed = random.randrange(0, 2**32)
    simulation = create_default_simulation(random_seed)
    world = World(simulation=simulation)
    world.run()


if __name__ == "__main__":
    main()
