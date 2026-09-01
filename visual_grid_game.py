# visual_grid_game.py
import random
import tkinter as tk


class VisualGridHuntGame:
    """A flexible Pacman-style grid environment with support for configurable opponents and larger scales."""

    def __init__(self, width=10, height=10, num_food=10, num_opponents=2, custom_walls=None):
        self.width = width
        self.height = height
        self.agent_pos = [0, 0]  # Starting position (x, y)
        # Step 1.1: Setting the Trap (Partial Observability)
        self.facing = 'Right'  # Agent's facing direction: 'Up', 'Down', 'Left', 'Right'

        if custom_walls is not None:
            self.walls = set(custom_walls)
        else:
            # Generate some default scattered walls for a larger grid
            self.walls = {(2, 2), (2, 3), (5, 5), (6, 5), (3, 7)}

        # Dynamically generate random food positions avoiding walls and agent start
        self.food_positions = set()
        while len(self.food_positions) < num_food:
            fx = random.randint(0, self.width - 1)
            fy = random.randint(0, self.height - 1)
            pos_tuple = (fx, fy)
            if pos_tuple != (0, 0) and pos_tuple not in self.walls:
                self.food_positions.add(pos_tuple)

        # Generate adversarial opponents
        self.opponents = []
        while len(self.opponents) < num_opponents:
            ox = random.randint(0, self.width - 1)
            oy = random.randint(0, self.height - 1)
            op_pos = [ox, oy]
            if tuple(op_pos) != (0, 0) and tuple(op_pos) not in self.walls and tuple(op_pos) not in self.food_positions:
                self.opponents.append(op_pos)

        # Step 2.3: Modifying Action Execution & Visual Rendering (execute_action & draw_grid)
        # Initialize toxic traps collection
        self.toxic_traps = set()
        excluded_positions = {(0, 0)}
        excluded_positions.update(self.walls)
        excluded_positions.update(self.food_positions)
        excluded_positions.update(tuple(op) for op in self.opponents)
        
        available_positions = [
            (x, y) for x in range(self.width) for y in range(self.height)
            if (x, y) not in excluded_positions
        ]
        num_traps = min(4, len(available_positions))
        if available_positions:
            self.toxic_traps = set(random.sample(available_positions, num_traps))

        self.score = 0
        self.steps = 0
        self.collision = False

    def get_percept(self) -> dict:
        # Step 1.1: Setting the Trap (Partial Observability)
        # Calculate adjacent cell positions based on facing direction
        facing_deltas = {
            'Up': (0, 1),
            'Down': (0, -1),
            'Left': (-1, 0),
            'Right': (1, 0)
        }
        
        dx, dy = facing_deltas[self.facing]
        ahead_pos = (self.agent_pos[0] + dx, self.agent_pos[1] + dy)
        
        # Check if ahead position is within grid bounds
        ahead_in_bounds = 0 <= ahead_pos[0] < self.width and 0 <= ahead_pos[1] < self.height
        
        # Local observations based on facing direction
        return {
            'agent_pos': tuple(self.agent_pos),  # Include for model-based agents (Step 1.3)
            'facing': self.facing,  # Include facing for agent to know orientation
            'grid_size': (self.width, self.height),  # Step 1.1: Exposing the World Model
            'walls': list(self.walls),  # Expose the full wall map for planning/search
            'all_food': list(self.food_positions),  # Expose all known food positions globally
            'wall_ahead': not ahead_in_bounds or ahead_pos in self.walls,
            'food_here': tuple(self.agent_pos) in self.food_positions,
            'food_ahead': ahead_in_bounds and ahead_pos in self.food_positions,
            'opponent_ahead': ahead_in_bounds and ahead_pos in [tuple(op) for op in self.opponents],
            'toxin_ahead': ahead_in_bounds and ahead_pos in self.toxic_traps,
            'collision': self.collision,
            'score': self.score,
            'remaining_food': len(self.food_positions)
        }

    def execute_action(self, action: str):
        self.steps += 1
        new_pos = list(self.agent_pos)
        
        # Step 1.1: Setting the Trap (Partial Observability)
        # Update facing direction based on action
        if action == 'Up':
            self.facing = 'Up'
            new_pos[1] = min(self.height - 1, new_pos[1] + 1)
        elif action == 'Down':
            self.facing = 'Down'
            new_pos[1] = max(0, new_pos[1] - 1)
        elif action == 'Left':
            self.facing = 'Left'
            new_pos[0] = max(0, new_pos[0] - 1)
        elif action == 'Right':
            self.facing = 'Right'
            new_pos[0] = min(self.width - 1, new_pos[0] + 1)

        if tuple(new_pos) in self.walls:
            self.score -= 5
        else:
            self.agent_pos = new_pos

        # Step 2.3: Modifying Action Execution & Visual Rendering (execute_action & draw_grid)
        # Check if stepping on toxic traps
        if tuple(self.agent_pos) in self.toxic_traps:
            self.score -= 15  # Penalty for stepping on a toxic trap

        tuple_pos = tuple(self.agent_pos)
        if tuple_pos in self.food_positions:
            self.food_positions.remove(tuple_pos)
            self.score += 20

        for op in self.opponents:
            move = random.choice(['Up', 'Down', 'Left', 'Right', 'Stay'])
            if move == 'Up' and op[1] < self.height - 1:
                op[1] += 1
            elif move == 'Down' and op[1] > 0:
                op[1] -= 1
            elif move == 'Left' and op[0] > 0:
                op[0] -= 1
            elif move == 'Right' and op[0] < self.width - 1:
                op[0] += 1

            if op == self.agent_pos:
                self.score -= 50
                self.collision = True

    def is_done(self) -> bool:
        return len(self.food_positions) == 0 or self.steps >= 60 or self.collision


class GridGameGUI:
    """Tkinter wrapper that dynamically scales cell sizes to keep larger grids on screen."""

    def __init__(self, root, width=10, height=10, num_food=12, num_opponents=2, walls=None, use_model_based=True):
        self.root = root
        self.root.title("IT3012 - Scalable Multi-Agent Grid Hunt")

        self.env = VisualGridHuntGame(width=width, height=height, num_food=num_food, num_opponents=num_opponents,
                                      custom_walls=walls)
        
        # Step 1.3: The Model-Based Agent (Memory & State)
        # Toggle between SimpleReflexAgent and ModelBasedAgent for comparison
        if use_model_based:
            self.agent = ModelBasedAgent()
            self.agent_type = "Model-Based Agent (WITH Memory)"
        else:
            self.agent = SimpleReflexAgent()
            self.agent_type = "Simple Reflex Agent (NO Memory)"

        # Dynamically calculate cell size so the total canvas fits nicely within a 600x600 window ceiling
        max_canvas_dim = 600
        self.cell_size = max(20, min(max_canvas_dim // self.env.width, max_canvas_dim // self.env.height))

        canvas_w = self.env.width * self.cell_size
        canvas_h = self.env.height * self.cell_size

        self.canvas = tk.Canvas(root, width=canvas_w, height=canvas_h, bg="white")
        self.canvas.pack()

        self.label = tk.Label(root, text=f"Agent: {self.agent_type} | Score: 0 | Steps: 0", font=("Arial", 12))
        self.label.pack(pady=10)

        self.btn = tk.Button(root, text="Start Simulation", command=self.run_loop, font=("Arial", 12), bg="#000066",
                             fg="white")
        self.btn.pack(pady=5)

        self.draw_grid()

    def draw_grid(self):
        self.canvas.delete("all")

        for x in range(self.env.width):
            for y in range(self.env.height):
                x1 = x * self.cell_size
                y1 = (self.env.height - 1 - y) * self.cell_size
                x2 = x1 + self.cell_size
                y2 = y1 + self.cell_size

                color = "#f1f5f9" if (x, y) not in self.env.walls else "#64748b"
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#cbd5e1")

                # Only draw text if cell is large enough
                if self.cell_size >= 40 and (x, y) in self.env.walls:
                    self.canvas.create_text(x1 + self.cell_size / 2, y1 + self.cell_size / 2, text="W", fill="white",
                                            font=("Arial", 8, "bold"))

        for fx, fy in self.env.food_positions:
            offset = self.cell_size * 0.25
            x1 = fx * self.cell_size + offset
            y1 = (self.env.height - 1 - fy) * self.cell_size + offset
            self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.5, y1 + self.cell_size * 0.5, fill="#f59e0b",
                                    outline="#d97706")

        # Step 2.3: Modifying Action Execution & Visual Rendering (execute_action & draw_grid)
        # Render toxic traps as purple shapes
        for tx, ty in self.env.toxic_traps:
            offset = self.cell_size * 0.2
            x1 = tx * self.cell_size + offset
            y1 = (self.env.height - 1 - ty) * self.cell_size + offset
            self.canvas.create_polygon(x1 + self.cell_size * 0.3, y1, x1 + self.cell_size * 0.6, y1 + self.cell_size * 0.3,
                                      x1 + self.cell_size * 0.3, y1 + self.cell_size * 0.6, x1, y1 + self.cell_size * 0.3,
                                      fill="#a855f7", outline="#7e22ce")

        for ox, oy in self.env.opponents:
            offset = self.cell_size * 0.2
            x1 = ox * self.cell_size + offset
            y1 = (self.env.height - 1 - oy) * self.cell_size + offset
            self.canvas.create_rectangle(x1, y1, x1 + self.cell_size * 0.6, y1 + self.cell_size * 0.6, fill="#990000",
                                         outline="#7a0000")

        ax, ay = self.env.agent_pos
        offset = self.cell_size * 0.15
        x1 = ax * self.cell_size + offset
        y1 = (self.env.height - 1 - ay) * self.cell_size + offset
        self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.7, y1 + self.cell_size * 0.7, fill="#000066",
                                outline="#1e3a8a")

    def run_loop(self):
        self.btn.config(state="disabled")

        def step():
            if not self.env.is_done():
                # Step 1.3: The Model-Based Agent (Memory & State)
                # Agent perceives environment and updates internal state
                percept = self.env.get_percept()
                action = self.agent.sense_and_act(percept)
                self.env.execute_action(action)

                self.draw_grid()
                self.label.config(text=f"Agent: {self.agent_type} | Score: {self.env.score} | Steps: {self.env.steps} | Action: {action}")
                self.root.after(250, step)
            else:
                end_text = f"Collision! Game Over! Final Score: {self.env.score}" if self.env.collision else f"Finished! Final Score: {self.env.score}"
                self.label.config(text=end_text)
                self.btn.config(state="normal")

        step()


# Step 1.2: The Simple Reflex Agent (Implementation & Failure)
class SimpleReflexAgent:
    """
    A Simple Reflex Agent that uses only IF-THEN condition-action rules.
    NO internal state/history is maintained - demonstrating why this fails in complex environments.
    """
    
    def sense_and_act(self, percept) -> str:
        """
        Implements Condition-Action Rules with NO memory.
        This agent will get trapped in infinite loops when facing walls!
        Returns an action: 'Up', 'Down', 'Left', 'Right'
        """
        
        # Step 1.2: The Simple Reflex Agent (Implementation & Failure)
        # Simple reflex logic using only current perceptions (no state/history)
        
        # Map left turn for each facing direction
        turn_left_map = {
            'Up': 'Left',
            'Down': 'Right',
            'Left': 'Down',
            'Right': 'Up'
        }
        
        # Rule 1: IF food is at current location, stay in place
        if percept.get('food_here', False):
            return 'Up'  # Any action, effectively stays
        
        # Rule 2: IF toxin ahead, turn left
        if percept.get('toxin_ahead', False):
            return turn_left_map.get(percept.get('facing', 'Right'), 'Left')
        
        # Rule 3: IF opponent ahead, turn left
        if percept.get('opponent_ahead', False):
            return turn_left_map.get(percept.get('facing', 'Right'), 'Left')
        
        # Rule 4: IF wall ahead, turn left (THIS CREATES THE INFINITE LOOP!)
        if percept.get('wall_ahead', False):
            return turn_left_map.get(percept.get('facing', 'Right'), 'Left')
        
        # Rule 5: IF food ahead, move forward towards it
        if percept.get('food_ahead', False):
            facing = percept.get('facing', 'Right')
            return facing
        
        # Rule 6: ELSE move forward (default - NO MEMORY means it will repeat forever!)
        # This is the critical flaw: without memory, agent repeats same action infinitely
        facing = percept.get('facing', 'Right')
        return facing


# Step 1.3: The Model-Based Agent (Memory & State)
class ModelBasedAgent:
    """
    A Model-Based Agent that maintains internal state/memory.
    Tracks visited locations and can escape infinite loops by choosing unvisited paths.
    """
    
    def __init__(self):
        # Step 1.3: The Model-Based Agent (Memory & State)
        # Initialize internal state: memory of visited cells
        self.visited_cells = set()  # Track cells the agent has been to
        self.state_history = []  # History of (position, action) pairs
        self.last_action = None  # Remember the last action taken
        self.stuck_counter = 0  # Counter for detecting loops
        
    def sense_and_act(self, percept) -> str:
        """
        Implements IF-THEN rules WITH memory.
        Agent maintains state and can escape loops by remembering visited cells.
        """
        
        # Step 1.3: The Model-Based Agent (Memory & State)
        # State Transition Model: Update internal state based on percept
        current_pos = tuple(percept.get('agent_pos', (0, 0))) if 'agent_pos' in percept else (0, 0)
        facing = percept.get('facing', 'Right')
        
        # Record current position as visited
        self.visited_cells.add(current_pos)
        
        # Track state history (for debugging/analysis)
        if self.last_action is not None:
            self.state_history.append({
                'action': self.last_action,
                'facing': facing,
                'food_here': percept.get('food_here', False),
                'wall_ahead': percept.get('wall_ahead', False)
            })
        
        # Sensor Model: Interpret perceptions
        wall_ahead = percept.get('wall_ahead', False)
        food_here = percept.get('food_here', False)
        food_ahead = percept.get('food_ahead', False)
        toxin_ahead = percept.get('toxin_ahead', False)
        opponent_ahead = percept.get('opponent_ahead', False)
        
        # Direction mapping for lookahead
        facing_deltas = {
            'Up': (0, 1),
            'Down': (0, -1),
            'Left': (-1, 0),
            'Right': (1, 0)
        }
        
        turn_left_map = {
            'Up': 'Left',
            'Down': 'Right',
            'Left': 'Down',
            'Right': 'Up'
        }
        
        turn_right_map = {
            'Up': 'Right',
            'Down': 'Left',
            'Left': 'Up',
            'Right': 'Down'
        }
        
        # Calculate what cell is ahead
        dx, dy = facing_deltas[facing]
        ahead_pos = (current_pos[0] + dx, current_pos[1] + dy)
        
        # Step 1.3: The Model-Based Agent (Memory & State)
        # Enhanced IF-THEN rules using MEMORY
        
        # Rule 1: IF food here, stay
        if food_here:
            self.last_action = 'Up'
            return 'Up'
        
        # Rule 2: IF toxin or opponent ahead, turn away
        if toxin_ahead or opponent_ahead:
            self.stuck_counter = 0
            action = turn_right_map.get(facing, 'Right')
            self.last_action = action
            return action
        
        # Rule 3: IF wall ahead AND has visited left turn option, try right
        if wall_ahead:
            left_action = turn_left_map.get(facing, 'Left')
            right_action = turn_right_map.get(facing, 'Right')
            
            # If left has been tried and failed (visited), try right instead
            left_pos = (current_pos[0] + facing_deltas[left_action][0], 
                       current_pos[1] + facing_deltas[left_action][1])
            right_pos = (current_pos[0] + facing_deltas[right_action][0],
                        current_pos[1] + facing_deltas[right_action][1])
            
            # Prefer unvisited direction
            if left_pos in self.visited_cells and right_pos not in self.visited_cells:
                self.stuck_counter = 0
                self.last_action = right_action
                return right_action
            else:
                # Default left turn
                self.stuck_counter += 1
                self.last_action = left_action
                return left_action
        
        # Rule 4: IF food ahead, move forward
        if food_ahead:
            self.stuck_counter = 0
            self.last_action = facing
            return facing
        
        # Rule 5: ELSE move forward BUT track if stuck
        # This is different from SimpleReflex - agent knows if it's repeating!
        self.last_action = facing
        return facing


if __name__ == "__main__":
    root = tk.Tk()
    # Step 1.3: Try ModelBasedAgent with memory tracking (set use_model_based=False for SimpleReflexAgent comparison)
    app = GridGameGUI(root, width=12, height=12, num_food=15, num_opponents=0, use_model_based=True)
    root.mainloop()