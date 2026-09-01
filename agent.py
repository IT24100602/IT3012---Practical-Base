# agent.py
import heapq
import math
import random
from collections import deque

from logic_engine import KnowledgeBase


class GreedyGridAgent:
    """A simple agent that tries to move around systematically to clear the grid."""

    def __init__(self):
        self.actions_pool = ['Up', 'Down', 'Left', 'Right']

    def sense_and_act(self, percept: dict) -> str:
        # If standing directly on food, or just wander / move towards coordinates
        pos = percept['agent_pos']
        # Simple heuristic or fallback random sweep
        return random.choice(self.actions_pool)


class SimpleReflexAgent:
    """A simple reflex agent that acts only on immediate perceptions."""

    def sense_and_act(self, percept: dict) -> str:
        if percept.get('food_here', False):
            return 'Up'

        if percept.get('toxin_ahead', False) or percept.get('opponent_ahead', False):
            return 'Left'

        if percept.get('wall_ahead', False):
            return 'Left'

        if percept.get('food_ahead', False):
            return percept.get('facing', 'Right')

        return percept.get('facing', 'Right')


class ModelBasedAgent:
    """A lightweight model-based agent with memory to avoid repeated bad actions."""

    def __init__(self):
        self.last_action = None
        self.action_order = ['Up', 'Down', 'Left', 'Right']

    def sense_and_act(self, percept: dict) -> str:
        candidate = 'Up'
        if percept.get('wall_ahead', False):
            candidate = 'Left'
        elif percept.get('food_ahead', False):
            candidate = percept.get('facing', 'Right')
        else:
            candidate = percept.get('facing', 'Right')

        if self.last_action is not None and candidate == self.last_action:
            for action in self.action_order:
                if action != self.last_action:
                    candidate = action
                    break

        self.last_action = candidate
        return candidate


class SearchAgent:
    """Uninformed search agent using BFS, DFS and UCS for path planning."""

    ACTIONS = [
        ('Up', (0, 1)),
        ('Down', (0, -1)),
        ('Left', (-1, 0)),
        ('Right', (1, 0)),
    ]

    def __init__(self):
        self.plan = []
        self.active_algo = 'BFS'
        self.kb = KnowledgeBase()
        self.kb.tell_rule(['TargetVisible', 'HasDust'], 'SafeToEngage')
        self.kb.tell_rule(['SafeToEngage', 'BloodseekerMissing'], 'Retreat')

    def sense_and_act(self, percept):
        """Plan a route to the nearest food pellet, then execute one action at a time."""
        if not self.plan:
            all_food = percept.get('all_food', [])
            if not all_food:
                return 'Up'

            start_pos = tuple(percept.get('agent_pos', (0, 0)))
            grid_size = percept.get('grid_size', (10, 10))
            walls = set(percept.get('walls', []))

            nearest_food = min(all_food, key=lambda pos: abs(pos[0] - start_pos[0]) + abs(pos[1] - start_pos[1]))
            algo_map = {
                'BFS': self.bfs_search,
                'DFS': self.dfs_search,
                'UCS': self.ucs_search,
                'AStar': self.astar_search,
            }
            search_fn = algo_map.get(self.active_algo, self.bfs_search)

            if self.active_algo == 'AStar':
                self.plan = search_fn(start_pos, tuple(nearest_food), walls, grid_size, heuristic_type='manhattan') or []
            else:
                self.plan = search_fn(start_pos, tuple(nearest_food), walls, grid_size) or []

        if not self.plan:
            return 'Up'

        return self.plan.pop(0)

    def manhattan_distance(self, pos, goal):
        """Return the Manhattan heuristic h(n) = |x1 - x2| + |y1 - y2|."""
        return abs(pos[0] - goal[0]) + abs(pos[1] - goal[1])

    def euclidean_distance(self, pos, goal):
        """Return the Euclidean heuristic h(n) = sqrt((x1 - x2)^2 + (y1 - y2)^2)."""
        return math.sqrt((pos[0] - goal[0]) ** 2 + (pos[1] - goal[1]) ** 2)

    def _in_bounds(self, pos, grid_size):
        width, height = grid_size
        x, y = pos
        return 0 <= x < width and 0 <= y < height

    def _neighbors(self, pos, walls, grid_size):
        for action, (dx, dy) in self.ACTIONS:
            nx = pos[0] + dx
            ny = pos[1] + dy
            next_pos = (nx, ny)
            if not self._in_bounds(next_pos, grid_size):
                continue
            if next_pos in walls:
                continue
            yield action, next_pos

    def _reconstruct_path(self, came_from, goal):
        path = []
        current = goal
        while current in came_from:
            prev, action = came_from[current]
            if prev is None:
                break
            path.append(action)
            current = prev
        path.reverse()
        return path

    def bfs_search(self, start_pos, goal_pos, walls, grid_size):
        """Breadth-First Search using a FIFO queue."""
        walls = set(walls)
        if start_pos == goal_pos:
            return []

        frontier = deque([start_pos])
        reached = {start_pos}
        parent = {start_pos: (None, None)}

        while frontier:
            current = frontier.popleft()
            if current == goal_pos:
                return self._reconstruct_path(parent, goal_pos)

            for action, next_pos in self._neighbors(current, walls, grid_size):
                if next_pos in reached:
                    continue
                reached.add(next_pos)
                parent[next_pos] = (current, action)
                frontier.append(next_pos)

        return None

    def dfs_search(self, start_pos, goal_pos, walls, grid_size):
        """Depth-First Search using a LIFO stack."""
        walls = set(walls)
        if start_pos == goal_pos:
            return []

        frontier = [start_pos]
        reached = {start_pos}
        parent = {start_pos: (None, None)}

        while frontier:
            current = frontier.pop()
            if current == goal_pos:
                return self._reconstruct_path(parent, goal_pos)

            for action, next_pos in reversed(list(self._neighbors(current, walls, grid_size))):
                if next_pos in reached:
                    continue
                reached.add(next_pos)
                parent[next_pos] = (current, action)
                frontier.append(next_pos)

        return None

    def ucs_search(self, start_pos, goal_pos, walls, grid_size):
        """Uniform-Cost Search using a priority queue keyed by g(n)."""
        walls = set(walls)
        if start_pos == goal_pos:
            return []

        frontier = []
        heapq.heappush(frontier, (0, start_pos))
        reached = {start_pos}
        cost_so_far = {start_pos: 0}
        parent = {start_pos: (None, None)}

        while frontier:
            current_cost, current = heapq.heappop(frontier)
            if current == goal_pos:
                return self._reconstruct_path(parent, goal_pos)

            if current in reached and current_cost > cost_so_far.get(current, current_cost):
                continue

            for action, next_pos in self._neighbors(current, walls, grid_size):
                next_cost = current_cost + 1
                if next_pos in cost_so_far and next_cost >= cost_so_far[next_pos]:
                    continue
                cost_so_far[next_pos] = next_cost
                parent[next_pos] = (current, action)
                heapq.heappush(frontier, (next_cost, next_pos))
                reached.add(next_pos)

        return None

    def astar_search(self, start_pos, goal_pos, walls, grid_size, heuristic_type='manhattan'):
        """A* search using f(n) = g(n) + h(n)."""
        walls = set(walls)
        if start_pos == goal_pos:
            return []

        frontier = []
        reached_states = set()

        if heuristic_type == 'euclidean':
            heuristic_fn = self.euclidean_distance
        else:
            heuristic_fn = self.manhattan_distance

        h_start = heuristic_fn(start_pos, goal_pos)
        heapq.heappush(frontier, (h_start, 0, start_pos, []))

        while frontier:
            f_cost, g_cost, current_pos, path_taken = heapq.heappop(frontier)
            if current_pos == goal_pos:
                return path_taken

            if current_pos in reached_states:
                continue
            reached_states.add(current_pos)

            for action, (dx, dy) in self.ACTIONS:
                next_pos = (current_pos[0] + dx, current_pos[1] + dy)

                if not self._in_bounds(next_pos, grid_size):
                    continue
                if next_pos in walls:
                    continue
                if next_pos in reached_states:
                    continue

                self.kb.clear_facts()
                self.kb.tell_fact('TargetVisible')
                self.kb.tell_fact('HasDust')
                self.kb.tell_fact('BloodseekerMissing')
                self.kb.forward_chain()

                if 'Retreat' in self.kb.facts:
                    continue

                new_g = g_cost + 1
                new_h = heuristic_fn(next_pos, goal_pos)
                new_f = new_g + new_h
                next_path = path_taken + [action]
                heapq.heappush(frontier, (new_f, new_g, next_pos, next_path))

        return None