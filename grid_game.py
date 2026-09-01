# grid_game.py
import random


class GridHuntGame:
    """A small Pacman-style grid environment (4x4) where an agent collects food."""

    def __init__(self, width=4, height=4):
        self.width = width
        self.height = height
        self.agent_pos = [0, 0]  # Starting position (x, y)

        # Place a few random food pellets and obstacles (walls)
        self.food_positions = {[1, 2], [2, 3], [3, 0], [2, 1]}
        self.walls = {[1, 1], [2, 2]}

        # Step 2.1: Extending the Environment Initialization (__init__)
        # Declare and populate toxic traps collection, avoiding (0, 0), walls, and food
        self.toxic_traps = set()
        excluded_positions = {(0, 0)}  # Starting position
        excluded_positions.update(tuple(wall) for wall in self.walls)  # Exclude walls
        excluded_positions.update(tuple(food) for food in self.food_positions)  # Exclude food
        
        # Populate toxic traps with random positions
        available_positions = [
            (x, y) for x in range(self.width) for y in range(self.height)
            if (x, y) not in excluded_positions
        ]
        num_traps = min(3, len(available_positions))  # Create up to 3 traps
        self.toxic_traps = set(random.sample(available_positions, num_traps))

        self.score = 0
        self.steps = 0

    def get_percept(self, agent) -> dict:
        return {
            'agent_pos': list(self.agent_pos),
            'smells_food': tuple(self.agent_pos) in self.food_positions,
            'hit_wall': tuple(self.agent_pos) in self.walls,
            # Step 2.2: Updating the Perception Subsystem (get_percept)
            'smells_toxin': tuple(self.agent_pos) in self.toxic_traps,
            'score': self.score,
            'remaining_food': len(self.food_positions)
        }

    def execute_action(self, agent, action: str):
        self.steps += 1
        new_pos = list(self.agent_pos)

        if action == 'Up':
            new_pos[1] = min(self.height - 1, new_pos[1] + 1)
        elif action == 'Down':
            new_pos[1] = max(0, new_pos[1] - 1)
        elif action == 'Left':
            new_pos[0] = max(0, new_pos[0] - 1)
        elif action == 'Right':
            new_pos[0] = min(self.width - 1, new_pos[0] + 1)

        # Check collision with walls
        if tuple(new_pos) in self.walls:
            self.score -= 5  # Penalty for hitting a wall
        else:
            self.agent_pos = new_pos

        # Step 2.3: Modifying Action Execution & Visual Rendering (execute_action & draw_grid)
        # Check if stepping on toxic traps
        if tuple(self.agent_pos) in self.toxic_traps:
            self.score -= 15  # Penalty for stepping on a toxic trap

        # Check if eating food
        tuple_pos = tuple(self.agent_pos)
        if tuple_pos in self.food_positions:
            self.food_positions.remove(tuple_pos)
            self.score += 20  # Reward for eating food pellet

    def is_done(self) -> bool:
        return len(self.food_positions) == 0 or self.steps >= 20